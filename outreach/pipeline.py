
"""End-to-end run: sources -> clean -> dedupe -> suppress -> score -> rank -> deliverable."""
from __future__ import annotations

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from . import callsheet, compliance, mls, report, score
from .aggregate import load_mls_exports
from .dedupe import resolve
from .ingest import LoadStats, load_contacts, read_rows
from .normalize import fmt_phone, phone_digits


def _p(base: Path, rel: str) -> Path:
    p = Path(rel)
    return p if p.is_absolute() else base / p


def run(config_path: str | Path, out_dir: str | Path) -> dict:
    config_path = Path(config_path)
    base = config_path.resolve().parent.parent  # paths in config are repo-relative
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    as_of = date.fromisoformat(cfg["as_of"])
    sc = score.ScoreConfig(as_of=as_of, price_band=tuple(cfg.get("price_band", (300_000, 400_000))))

    # 1. ingest every list version
    ls = LoadStats()
    records = []
    for src in cfg["contact_sources"]:
        records += load_contacts(_p(base, src["path"]), src["name"], src["priority"], ls)
    mls_records = load_mls_exports(*[_p(base, p) for p in cfg.get("mls_closing_exports", [])])
    records += mls_records

    # 2. resolve entities
    agents, ds = resolve(records)

    # 3. suppression is a data property: SMS opt-outs plus any CRM record whose
    # Lead Status says Do Not Contact
    stop = compliance.suppressed_phones(read_rows(_p(base, cfg["sms_replies"]))) if cfg.get("sms_replies") else set()
    dnc = set()
    for r in records:
        st = (r.status or "").strip().lower()
        if "do not contact" in st or st in ("dnc", "do-not-contact"):
            p = phone_digits(r.phone)
            if p:
                dnc.add(p)
    for a in agents:
        a.do_not_contact = a.phone in stop or a.phone in dnc
        avg_price = (a.volume / a.closings) if a.volume and a.closings else None
        a.score = score.score(a.closings, a.last_close, a.avg_miles, avg_price, sc)
    agents.sort(key=lambda a: (-a.score, -(a.closings or 0), a.last, a.first))

    def row(a, extra=None):
        r = {"First Name": a.first, "Last Name": a.last, "Email": a.email, "Phone": fmt_phone(a.phone),
             "Brokerage": a.brokerage, "License": a.license, "MLS ID": a.mls_id,
             "Buyer Closings": int(a.closings) if a.closings else 0,
             "Most Recent Closing": a.last_close or "", "Avg Miles": round(a.avg_miles, 1) if a.avg_miles is not None else "",
             "Score": a.score, "Do Not Contact / STOP": "STOP" if a.do_not_contact else ""}
        r.update(extra or {})
        return r

    master = [row(a) for a in agents]
    n = cfg.get("call_first", 25)
    call_first = [row(a) for a in agents if not a.do_not_contact and a.phone and a.score > 0][:n]
    needs_info = [row(a, {"What's Missing": ", ".join(a.missing)}) for a in agents if a.missing]
    analyst = []
    for a in agents:
        avg_price = (a.volume / a.closings) if a.volume and a.closings else None
        analyst.append(row(a, {
            "Avg Close Price": round(avg_price) if avg_price else "",
            "Recency Factor": round(score.recency_factor(a.last_close, sc), 3),
            "Distance Factor": round(score.distance_factor(a.avg_miles, sc), 3),
            "Price Fit Factor": round(score.price_fit_factor(avg_price, sc), 3),
            "Sources": "; ".join(a.sources), "Email Source": a.email_source, "Phone Source": a.phone_source}))

    # 4. reverse prospecting from closed sales
    prospects, ps = ([], None)
    sheet = []
    if cfg.get("closed_sales"):
        prospects, ps = mls.prospect(read_rows(_p(base, cfg["closed_sales"])), cfg.get("community", ""), cfg.get("warm_list"))
        prospects = [p for p in prospects if p.phone not in stop]
        sheet = callsheet.build(prospects, cfg["rep"], cfg["community"], cfg["offer"])

    stats = {
        "load": asdict(ls), "mls_agents_aggregated": len(mls_records), "dedupe": asdict(ds),
        "suppressed_stop": sum(a.do_not_contact for a in agents),
        "suppressed_dnc": sum(1 for a in agents if a.phone in dnc and a.phone not in stop),
        "call_first": len(call_first), "needs_info": len(needs_info),
        "reverse_prospecting": asdict(ps) if ps else None,
    }
    report.write_csv(out / "roster_master.csv", master)
    report.write_csv(out / "roster_call_first.csv", call_first)
    report.write_csv(out / "roster_needs_info.csv", needs_info)
    report.write_csv(out / "roster_analyst.csv", analyst)
    report.write_csv(out / "prospects_callsheet.csv", sheet)
    (out / "stats.json").write_text(json.dumps(stats, indent=1, default=str), encoding="utf-8")
    report.write_html(out / "report.html", cfg.get("title", "Realtor outreach"),
                      {"Call First": call_first, "Reverse-Prospecting Call Sheet": sheet,
                       "Master List": master, "Needs Info": needs_info}, stats)
    return {"stats": stats, "master": master, "call_first": call_first, "sheet": sheet, "agents": agents, "prospects": prospects}


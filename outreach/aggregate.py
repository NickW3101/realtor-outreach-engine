
"""Per-closing MLS exports -> one record per agent.

Two exports of the same MLS often overlap heavily. Summing them would double
count, so each export is aggregated on its own and the LARGER per-export count
is kept, never the sum.
"""
from __future__ import annotations

from .ingest import Record, _get, read_rows
from .normalize import clean, name_key, parse_date, parse_num, phone_digits, split_full_name


def aggregate_export(rows: list[dict]) -> dict:
    agg: dict = {}
    for r in rows:
        full = _get(r, "full") or (clean(r.get("BA First Name")) + " " + clean(r.get("BA Last Name"))).strip()
        first, last = split_full_name(full)
        phone = phone_digits(_get(r, "phone"))
        key = (name_key(first, last), phone)
        if not key[0] and not key[1]:
            continue
        a = agg.setdefault(key, dict(first=first, last=last, phone=phone, office=_get(r, "brokerage"),
                                     mls_id=_get(r, "mls_id"), count=0, volume=0.0, latest=None, dists=[]))
        a["count"] += 1
        price = parse_num(r.get("Close Price"))
        if price:
            a["volume"] += price
        d = parse_date(r.get("Close Date"))
        if d and (a["latest"] is None or d > a["latest"]):
            a["latest"] = d
        dist = parse_num(r.get("Distance") or r.get("Mi to Community"))
        if dist is not None:
            a["dists"].append(dist)
    return agg


def merge_exports(*aggs: dict, source: str = "MLS closings (aggregated)", priority: int = 50) -> list[Record]:
    out = []
    for key in set().union(*aggs):
        parts = [a[key] for a in aggs if key in a]
        base = parts[0]
        dists = next((p["dists"] for p in parts if p["dists"]), [])
        lasts = [p["latest"] for p in parts if p["latest"]]
        vol = max(p["volume"] for p in parts)
        out.append(Record(source=source, priority=priority, first=base["first"], last=base["last"],
                          phone=base["phone"], brokerage=base["office"], mls_id=base["mls_id"],
                          closings=float(max(p["count"] for p in parts)), volume=vol or None,
                          last_close=max(lasts) if lasts else None,
                          avg_miles=(sum(dists) / len(dists)) if dists else None))
    return sorted(out, key=lambda r: (r.last, r.first))


def load_mls_exports(*paths) -> list[Record]:
    return merge_exports(*[aggregate_export(read_rows(p)) for p in paths])


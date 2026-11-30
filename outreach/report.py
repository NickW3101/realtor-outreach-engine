
"""Write the deliverable: CSV tabs plus a static HTML report a salesperson can open with no training."""
from __future__ import annotations

import csv
import html
import json
from pathlib import Path


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        if not rows:
            fh.write("")
            return
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


START_HERE = [
    "Today's job: call down the Call First list, top to bottom. That is all.",
    "Each row says who, their number, why you are calling them, and the words to say or text.",
    "When you finish a call, mark Called and jot what happened. Pen on a printed copy is fine.",
    "The goal is a tour, not selling the house on the phone. If they say yes, offer two times.",
    "Anyone who replied STOP is marked Do Not Contact and is already off the Call First list.",
    "Need more? The Master List has everyone, ranked. You don't need it today.",
]


def _table(rows: list[dict], limit: int | None = None) -> str:
    if not rows:
        return "<p>No rows.</p>"
    cols = list(rows[0].keys())
    head = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
    body = "".join("<tr>" + "".join(f"<td>{html.escape(str(r[c]))}</td>" for c in cols) + "</tr>" for r in rows[:limit])
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def write_html(path: Path, title: str, tabs: dict, stats: dict) -> None:
    nav = "".join(f'<a href="#t{i}">{html.escape(k)}</a>' for i, k in enumerate(["Start Here", *tabs]))
    start = "".join(f"<li>{html.escape(s)}</li>" for s in START_HERE)
    sections = f'<section id="t0"><h2>Start Here</h2><ol>{start}</ol><pre>{html.escape(json.dumps(stats, indent=1, default=str))}</pre></section>'
    for i, (k, rows) in enumerate(tabs.items(), start=1):
        sections += f'<section id="t{i}"><h2>{html.escape(k)} ({len(rows)})</h2>{_table(rows, 300)}</section>'
    path.write_text(f"""<!doctype html><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>body{{font:14px system-ui,sans-serif;margin:24px;color:#18222c}}nav a{{margin-right:14px}}table{{border-collapse:collapse;margin:8px 0;font-size:12.5px}}
td,th{{border:1px solid #dde3e8;padding:4px 6px;vertical-align:top}}th{{background:#f1f4f7;position:sticky;top:0}}section{{margin:28px 0}}</style>
<h1>{html.escape(title)}</h1><p><b>Synthetic sample data.</b> Every name, phone and address is invented.</p><nav>{nav}</nav>{sections}""", encoding="utf-8")


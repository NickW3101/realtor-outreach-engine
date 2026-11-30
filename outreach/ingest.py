
"""Load contact lists exported from different systems into one record shape.

CRM exports arrive in more than one header dialect. HEADER_ALIASES maps every
dialect seen to one canonical field, so adding a new source is a one-line change.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

from .normalize import clean, norm_email, parse_date, parse_num, phone_digits, smart_case, split_full_name

HEADER_ALIASES = {
    "first": ["First Name", "Contact First", "Agent First Name", "BA First Name"],
    "last": ["Last Name", "Contact Last", "Agent Last Name", "BA Last Name"],
    "full": ["Full Name", "Agent Name", "Buyer Agent", "Buyer Agent Full Name", "BA Name"],
    "email": ["Email", "E-mail Address", "Agent Email", "Buyer Agent Email"],
    "phone": ["Mobile Phone Number", "Phone", "Cell", "Agent Cell Phone", "Buyer Agent Direct Phone", "BA Cell"],
    "brokerage": ["Company Name", "Brokerage", "Office", "Buyer Office", "Buyer Office Name"],
    "license": ["TREC License Number", "License Number", "License #"],
    "mls_id": ["MLS ID", "Buyer Agent Mls Id"],
    "closings": ["Buyer Closings", "Closings"],
    "last_close": ["Most Recent Closing", "Last Close Date"],
    "volume": ["Total Volume"],
    "avg_miles": ["Avg Miles to Community", "Avg Distance"],
    "status": ["Lead Status", "Status"],
}

TEST_ROW = re.compile(r"\b(test|sample|dummy|asdf|do not use)\b", re.IGNORECASE)


@dataclass
class Record:
    source: str
    priority: int
    first: str = ""
    last: str = ""
    email: str = ""
    phone: str = ""
    brokerage: str = ""
    license: str = ""
    mls_id: str = ""
    closings: float | None = None
    last_close: object = None
    volume: float | None = None
    avg_miles: float | None = None
    status: str = ""


@dataclass
class LoadStats:
    loaded: int = 0
    dropped_blank: int = 0
    dropped_test: int = 0
    dropped_junk: int = 0
    by_source: dict = field(default_factory=dict)


def _get(row: dict, canon: str) -> str:
    for h in HEADER_ALIASES[canon]:
        if h in row and clean(row[h]):
            return clean(row[h])
    return ""


def read_rows(path: str | Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def to_record(row: dict, source: str, priority: int) -> Record:
    first, last = smart_case(_get(row, "first")), smart_case(_get(row, "last"))
    if not first and not last and _get(row, "full"):
        first, last = split_full_name(_get(row, "full"))
    return Record(
        source=source, priority=priority, first=first, last=last,
        email=norm_email(_get(row, "email")), phone=phone_digits(_get(row, "phone")),
        brokerage=_get(row, "brokerage"), license=_get(row, "license"), mls_id=_get(row, "mls_id"),
        closings=parse_num(_get(row, "closings")), last_close=parse_date(_get(row, "last_close")),
        volume=parse_num(_get(row, "volume")), avg_miles=parse_num(_get(row, "avg_miles")),
        status=_get(row, "status"),
    )


def load_contacts(path: str | Path, source: str, priority: int, stats: LoadStats) -> list[Record]:
    """Load one contact list. Blank, test and junk rows are counted and dropped, never silently lost."""
    out = []
    for row in read_rows(path):
        stats.loaded += 1
        stats.by_source[source] = stats.by_source.get(source, 0) + 1
        values = []
        for v in row.values():  # overflow columns arrive as a list under the None key
            values.extend(v if isinstance(v, list) else [v])
        joined = " ".join(c for c in (clean(v) for v in values) if c)
        if not joined:
            stats.dropped_blank += 1
            continue
        if TEST_ROW.search(joined):
            stats.dropped_test += 1
            continue
        rec = to_record(row, source, priority)
        if not (rec.first or rec.last) and not rec.phone and not rec.email:
            stats.dropped_junk += 1
            continue
        out.append(rec)
    return out


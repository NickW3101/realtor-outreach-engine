
"""Compliance lives in the data, not in a policy memo.

* STOP replies and Do Not Contact flags are a column carried through every
  output, including the call-first list they keep people out of.
* An MLS query pack may request only approved fields. Confidential remarks,
  showing instructions, lockbox and alarm data, seller contact details and
  compensation fields are refused before the query is ever run.
"""
from __future__ import annotations

import re

from .normalize import clean, phone_digits

FORBIDDEN_FIELD_PATTERNS = [
    r"private\s*remarks", r"agent\s*remarks", r"confidential", r"showing\s*instructions",
    r"lock\s*box|lockbox", r"alarm", r"gate\s*code", r"owner\s*(name|phone|email)", r"seller\s*(name|phone|email|contact)",
    r"compensation", r"commission", r"bonus", r"co-?op\s*fee",
]

RESTRICTED_FIELD_LABELS = [
    "private / agent remarks", "confidential fields", "showing instructions", "lockbox, alarm and gate codes",
    "owner and seller contact details", "compensation, commission and bonus fields",
]

STOP_WORDS = re.compile(r"^\s*(stop|stopall|unsubscribe|cancel|end|quit|remove me)\b", re.IGNORECASE)


def suppressed_phones(reply_rows: list[dict]) -> set[str]:
    """Phones that replied STOP (or an equivalent opt-out keyword)."""
    out = set()
    for r in reply_rows:
        if STOP_WORDS.match(clean(r.get("Reply"))):
            p = phone_digits(r.get("Phone"))
            if p:
                out.add(p)
    return out


def validate_query_pack(pack: dict) -> list[str]:
    """Return problems with a query pack; an empty list means it may run."""
    problems = []
    fields = pack.get("fields", [])
    if not fields:
        problems.append("the field list is empty: export only named fields, never 'everything'")
    limit = pack.get("max_fields", 25)
    if len(fields) > limit:
        problems.append(f"{len(fields)} fields requested; the pack allows at most {limit}")
    for f in fields:
        for pat in FORBIDDEN_FIELD_PATTERNS:
            if re.search(pat, f, re.IGNORECASE):
                problems.append(f"field '{f}' is not allowed (matches forbidden pattern '{pat}')")
                break
    crit = pack.get("criteria", {})
    for required in ("status", "close_date_on_or_after", "postal_codes"):
        if required not in crit:
            problems.append(f"criteria.{required} is required so the pull stays narrow")
    return problems



"""Normalization helpers. Every comparison in the pipeline goes through these."""
from __future__ import annotations

import re
from datetime import date, datetime

_SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}
_BROKER_NOISE = re.compile(
    r"\b(llc|inc|co|corp|the|group|realty|realtors?|real estate|properties|associates|team|of|and|&)\b")


def clean(v) -> str:
    if v is None:
        return ""
    s = str(v).replace("\u00a0", " ").strip()
    return "" if s.lower() in {"nan", "none", "null", "n/a", "-"} else re.sub(r"\s+", " ", s)


def phone_digits(v) -> str:
    d = re.sub(r"\D", "", clean(v))
    if len(d) == 11 and d.startswith("1"):
        d = d[1:]
    return d if len(d) == 10 else ""


def fmt_phone(d: str) -> str:
    return f"({d[:3]}) {d[3:6]}-{d[6:]}" if len(d) == 10 else ""


def norm_email(v) -> str:
    e = clean(v).lower()
    return e if re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", e) else ""


def smart_case(name: str) -> str:
    name = clean(name)
    if not name:
        return ""
    if name.isupper() or name.islower():
        parts = re.split(r"([\s\-'])", name.lower())
        name = "".join(p[:1].upper() + p[1:] if p not in (" ", "-", "'") else p for p in parts)
        name = re.sub(r"\bMc([a-z])", lambda m: "Mc" + m.group(1).upper(), name)
    return name


def split_full_name(full: str) -> tuple[str, str]:
    full = clean(full)
    if "," in full:  # "Last, First"
        last, first = [p.strip() for p in full.split(",", 1)]
        return smart_case(first.split(" ")[0] if first else ""), smart_case(last)
    parts = [p for p in full.split(" ") if p]
    while len(parts) > 1 and parts[-1].lower().strip(".") in _SUFFIXES:
        parts.pop()
    if not parts:
        return "", ""
    if len(parts) == 1:
        return smart_case(parts[0]), ""
    return smart_case(parts[0]), smart_case(parts[-1])


def name_key(first: str, last: str) -> str:
    return re.sub(r"[^a-z]", "", (clean(first) + clean(last)).lower())


def brokerage_key(b: str) -> str:
    s = _BROKER_NOISE.sub(" ", clean(b).lower())
    return re.sub(r"[^a-z0-9]", "", s)


def parse_num(v):
    s = re.sub(r"[,$\s]", "", clean(v))
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def parse_date(v) -> date | None:
    s = clean(v)
    for f in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


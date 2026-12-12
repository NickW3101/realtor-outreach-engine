
"""Reverse prospecting: closed MLS sales -> the buyer's agents worth calling.

The agents who already closed buyers nearby, on comparable homes, at comparable
prices, are sitting in the MLS. This module finds them, ranks them honestly
and tiers them:

* closings are deduplicated on (street address, close date, buyer's agent)
* agents are tiered first, then ranked by closing count, then most recent close
* cash purchases come from the Buyer Financing field
* investor or landlord signals come from *public* remarks keywords
* Tier 1: 2+ closings. Tier 2: one-time cash buyers or investor signals.
  Tier 3: everyone else, kept for when the list runs dry
* agents on a prior warm list are cross-marked
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .normalize import clean, parse_date, parse_num, phone_digits, norm_email, smart_case

INVESTOR_KEYWORDS = ("tenant", "leased", "investor", "cash only", "bank owned", "foreclos", "probate",
                     "as-is", "as is", "rental")

_NEGATED = re.compile(r"\b(no|not|never)\b[^.;]{0,30}$")

# Export labels for rows with no individual agent ("Non-MLS", "Non Member",
# "Non-MLS Agent"). Matched as labels, never as a name prefix, so a real
# agent named e.g. "Nona" is kept.
_NON_AGENT_LABEL = re.compile(r"non[-\s](mls|member)\b")


def _signal_present(remarks: str, keyword: str) -> bool:
    """True when the keyword occurs at least once without a negation in front
    of it ("No rentals or investors allowed" is not an investor signal)."""
    start = 0
    while True:
        i = remarks.find(keyword, start)
        if i < 0:
            return False
        if not _NEGATED.search(remarks[max(0, i - 30):i]):
            return True
        start = i + len(keyword)


def address(r: dict) -> str:
    parts = [r.get(k, "") for k in ("Street Number", "Street Dir Prefix", "Street Name", "Street Suffix", "Street Dir Suffix")]
    return " ".join(clean(p) for p in parts if clean(p))


@dataclass
class BuyerAgent:
    name: str
    office: str
    phone: str
    email: str
    closings: list = field(default_factory=list)
    cash: int = 0
    community: int = 0
    investor_signals: list = field(default_factory=list)
    warm: bool = False
    tier: int = 3

    @property
    def count(self) -> int:
        return len(self.closings)

    @property
    def latest(self) -> dict:
        return max(self.closings, key=lambda r: parse_date(r.get("Close Date")) or parse_date("1900-01-01"))

    @property
    def latest_date(self):
        return parse_date(self.latest.get("Close Date"))


@dataclass
class ProspectStats:
    rows: int = 0
    unique_closings: int = 0
    non_mls_excluded: int = 0
    agents: int = 0
    financing: dict = field(default_factory=dict)
    tiers: dict = field(default_factory=dict)


def prospect(rows: list[dict], community: str = "", warm_list: list[str] | None = None) -> tuple[list[BuyerAgent], ProspectStats]:
    if rows and not any("Buyer Agent Full Name" in r for r in rows):
        raise ValueError("Missing required column: 'Buyer Agent Full Name'. "
                         "Export the closed-sales list with the same headers as the sample file.")
    st = ProspectStats(rows=len(rows))
    seen, uniq = set(), []
    for r in rows:
        k = (address(r).lower(), clean(r.get("Close Date")), clean(r.get("Buyer Agent Full Name")).lower())
        if k in seen:
            continue
        seen.add(k)
        uniq.append(r)
    st.unique_closings = len(uniq)
    st.financing = dict(Counter(clean(r.get("Buyer Financing")) or "Unknown" for r in uniq))

    warm = {w.lower() for w in (warm_list or [])}
    agents: dict[str, BuyerAgent] = {}
    for r in uniq:
        raw = clean(r.get("Buyer Agent Full Name"))
        if not raw or _NON_AGENT_LABEL.match(raw.lower()):
            st.non_mls_excluded += 1
            continue
        name = " ".join(smart_case(p) for p in raw.split())
        a = agents.setdefault(name.lower(), BuyerAgent(name, clean(r.get("Buyer Office Name")),
                                                       phone_digits(r.get("Buyer Agent Direct Phone")),
                                                       norm_email(r.get("Buyer Agent Email"))))
        a.closings.append(r)
        if "cash" in clean(r.get("Buyer Financing")).lower():
            a.cash += 1
        if community and community.lower() in clean(r.get("Subdivision Name")).lower():
            a.community += 1
        remarks = clean(r.get("Public Remarks")).lower()
        a.investor_signals.extend(k for k in INVESTOR_KEYWORDS
                                  if _signal_present(remarks, k) and k not in a.investor_signals)

    for a in agents.values():
        a.warm = a.name.lower() in warm
        latest = a.latest
        a.phone = phone_digits(latest.get("Buyer Agent Direct Phone")) or a.phone
        a.email = norm_email(latest.get("Buyer Agent Email")) or a.email
        a.office = clean(latest.get("Buyer Office Name")) or a.office
        if a.count >= 2:
            a.tier = 1
        elif a.cash or a.investor_signals:
            a.tier = 2
        else:
            a.tier = 3

    ranked = sorted(agents.values(), key=lambda a: (a.tier, -a.count, -(a.latest_date.toordinal() if a.latest_date else 0), a.name))
    st.agents = len(ranked)
    st.tiers = dict(Counter(f"tier_{a.tier}" for a in ranked))
    return ranked, st


def latest_price(a: BuyerAgent):
    return parse_num(a.latest.get("Close Price"))


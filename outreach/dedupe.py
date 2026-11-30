
"""Entity resolution with union-find.

The same agent shows up across every list version under slightly different
names, phones and emails. Records are joined when they share:

1. a phone number
2. an email address
3. a name plus the same brokerage
4. a name plus the same MLS ID
5. a name plus the same license number
6. a name alone, but only when that whole name group has at most one distinct
   phone and one distinct email (so two different people with the same name
   are never merged)

Each merged entity takes every field from the highest-priority source that
has it, and remembers which source each contact field came from.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .ingest import Record
from .normalize import brokerage_key, name_key


class UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


@dataclass
class Agent:
    first: str
    last: str
    email: str
    phone: str
    brokerage: str
    license: str
    mls_id: str
    closings: float | None
    last_close: object
    volume: float | None
    avg_miles: float | None
    sources: list = field(default_factory=list)
    email_source: str = ""
    phone_source: str = ""
    do_not_contact: bool = False
    score: float = 0.0

    @property
    def name(self) -> str:
        return f"{self.first} {self.last}".strip()

    @property
    def missing(self) -> list[str]:
        return [k for k, v in (("first name", self.first), ("last name", self.last),
                               ("email", self.email), ("phone", self.phone)) if not v]


@dataclass
class DedupeStats:
    records_in: int = 0
    entities_out: int = 0
    duplicates_removed: int = 0
    enriched_emails: int = 0
    cross_source_email_fills: int = 0
    multi_phone_groups: int = 0
    multi_email_groups: int = 0


def resolve(records: list[Record]) -> tuple[list[Agent], DedupeStats]:
    uf = UnionFind(len(records))

    def union_by(keyfn):
        groups = defaultdict(list)
        for i, r in enumerate(records):
            k = keyfn(r)
            if k:
                groups[k].append(i)
        for idxs in groups.values():
            for j in idxs[1:]:
                uf.union(idxs[0], j)

    nk = lambda r: name_key(r.first, r.last) if r.first else ""
    union_by(lambda r: r.phone or None)
    union_by(lambda r: r.email or None)
    union_by(lambda r: (nk(r), brokerage_key(r.brokerage)) if nk(r) and brokerage_key(r.brokerage) else None)
    union_by(lambda r: (nk(r), r.mls_id) if nk(r) and r.mls_id else None)
    union_by(lambda r: (nk(r), r.license) if nk(r) and r.license else None)

    by_name = defaultdict(list)
    for i, r in enumerate(records):
        if nk(r):
            by_name[nk(r)].append(i)
    for idxs in by_name.values():
        phones = {records[i].phone for i in idxs if records[i].phone}
        emails = {records[i].email for i in idxs if records[i].email}
        if len(phones) <= 1 and len(emails) <= 1:
            for j in idxs[1:]:
                uf.union(idxs[0], j)

    groups = defaultdict(list)
    for i in range(len(records)):
        groups[uf.find(i)].append(records[i])

    stats = DedupeStats(records_in=len(records))
    agents = []
    for recs in groups.values():
        recs = sorted(recs, key=lambda r: -r.priority)
        top = recs[0]

        def pick(attr):
            return next((getattr(r, attr) for r in recs if getattr(r, attr)), "")

        def best(attr):
            vals = [getattr(r, attr) for r in recs if getattr(r, attr) is not None]
            return max(vals) if vals else None

        email, phone = pick("email"), pick("phone")
        a = Agent(first=pick("first"), last=pick("last"), email=email, phone=phone,
                  brokerage=pick("brokerage"), license=pick("license"), mls_id=pick("mls_id"),
                  closings=best("closings"), last_close=best("last_close"), volume=best("volume"),
                  avg_miles=next((r.avg_miles for r in recs if r.avg_miles is not None), None),
                  sources=sorted({r.source for r in recs}),
                  email_source=next((r.source for r in recs if r.email), ""),
                  phone_source=next((r.source for r in recs if r.phone), ""))
        if not top.email and email:
            stats.enriched_emails += 1
        if email and phone and a.email_source != a.phone_source:
            stats.cross_source_email_fills += 1
        if len({r.phone for r in recs if r.phone}) > 1:
            stats.multi_phone_groups += 1
        if len({r.email for r in recs if r.email}) > 1:
            stats.multi_email_groups += 1
        agents.append(a)
    stats.entities_out = len(agents)
    stats.duplicates_removed = stats.records_in - stats.entities_out
    return agents, stats


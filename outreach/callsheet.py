
"""Call sheet rows whose first sentence is grounded in a real deal the agent already did."""
from __future__ import annotations

from .mls import BuyerAgent, address, latest_price
from .normalize import fmt_phone


def _money(v) -> str:
    return f"${v:,.0f}" if v else "an undisclosed price"


def why(a: BuyerAgent, community: str = "") -> str:
    d = a.latest_date
    bits = f"Closed {a.count} home{'s' if a.count != 1 else ''} in this pull"
    if a.community and community:
        bits += f", {a.community} in {community}"
    if a.cash:
        bits += f", {a.cash} for cash"
    if a.investor_signals:
        bits += f", investor signals: {', '.join(a.investor_signals)}"
    tail = f" at {_money(latest_price(a))}"
    if d:
        tail += f" in {d.strftime('%B %Y')}"
    return bits + f". Most recent: {address(a.latest)}{tail}."


def opener(a: BuyerAgent, rep: str, community: str, offer: str) -> str:
    first = a.name.split()[0]
    rep_first = rep.strip().split()[0] if rep.strip() else ""
    # Skip "Hi Taylor, this is Taylor Brooks" when the rep and the agent share a first name.
    hello = a.name if rep_first and first.lower() == rep_first.lower() else first
    when = a.latest_date.strftime("%B %Y") if a.latest_date else ""
    brought = f"You brought the buyer to {address(a.latest)}"
    if when:
        brought += f" in {when}"
    return (f"Hi {hello}, this is {rep} at {community}. {brought}, "
            f"so you know this area. {offer} Can I send you the short list?")


def build(agents: list[BuyerAgent], rep: str, community: str, offer: str, limit: int | None = None) -> list[dict]:
    rows = []
    for i, a in enumerate(agents[:limit] if limit else agents, start=1):
        rows.append({
            "#": i, "Tier": a.tier, "Name": a.name, "Office": a.office, "Phone": fmt_phone(a.phone),
            "Email": a.email, "Warm list": "yes" if a.warm else "", "Why you are calling": why(a, community),
            "Talk track / text opener": opener(a, rep, community, offer), "Called?": "", "What happened": "",
        })
    return rows


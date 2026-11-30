
"""Generate the synthetic sample data in data/sample/ (deterministic, seed 42).

Every person, brokerage, street and phone number here is invented. Phones use
the fictional 555-01XX range and emails use example.com. The mess is realistic
on purpose: case changes, "Last, First" names, phone formats, brokerage
suffixes, two different people who share a name, overlapping MLS exports with
different header dialects, blank rows, test rows and STOP replies.
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "sample"
R = random.Random(42)

FIRST = ["Avery", "Blake", "Casey", "Dana", "Elliot", "Frankie", "Gray", "Harper", "Indy", "Jordan", "Kai", "Logan",
         "Morgan", "Noel", "Oakley", "Parker", "Quinn", "Reese", "Sage", "Taylor", "Umi", "Val", "Wren", "Xen", "Yael", "Zion"]
LAST = ["Abbott", "Barlow", "Castillo", "Delgado", "Ellison", "Fairbanks", "Garrison", "Holloway", "Iverson", "Jansen",
        "Kowalski", "Lindqvist", "Marquez", "Nakamura", "Okafor", "Pemberton", "Quintero", "Rasmussen", "Sorensen", "Thibodeaux"]
BROKERAGES = ["Lakeside Realty", "Bluebonnet Partners Real Estate", "Prairie Lane Properties", "Cedar Ridge Realty Group",
              "Northstar Homes Realty", "Copperleaf Real Estate", "Mesa Verde Realtors", "Trinity Bend Realty"]
STREETS = ["Sample Creek", "Maple Hollow", "Quail Run", "Juniper Bend", "Red Oak", "Willow Glen", "Falcon Crest", "Pecan Grove"]
SUFFIX = ["Dr", "Ln", "Ct", "Trl", "Way"]
AREA = ["214", "469", "817", "972"]
AS_OF = date(2026, 11, 20)


def phone(i: int) -> str:
    return f"{AREA[i // 100 % 4]}555{i % 100 + 100:04d}"


def fmt(p: str, style: int) -> str:
    return [f"({p[:3]}) {p[3:6]}-{p[6:]}", f"{p[:3]}-{p[3:6]}-{p[6:]}", f"+1 {p[:3]}.{p[3:6]}.{p[6:]}", p][style % 4]


def make_agents(n=140):
    agents, used = [], set()
    for i in range(n):
        while True:
            f, l = R.choice(FIRST), R.choice(LAST)
            if (f, l) not in used:
                break
        used.add((f, l))
        agents.append(dict(first=f, last=l, phone=phone(i), email=f"{f.lower()}.{l.lower()}{i}@example.com",
                           brokerage=R.choice(BROKERAGES), license=f"{700000 + i * 7}", mls_id=f"M{50000 + i}",
                           closings=max(0, int(R.expovariate(0.45))),
                           last_close=AS_OF - timedelta(days=R.randint(5, 700)),
                           miles=round(R.uniform(1, 35), 1), avg_price=R.randint(250, 470) * 1000))
    # a different person who shares a name with agent 0 (must NOT be merged)
    twin = dict(agents[0], phone=phone(n + 1), email=f"{agents[0]['first'].lower()}.{agents[0]['last'].lower()}.other@example.com",
                brokerage=next(b for b in BROKERAGES if b != agents[0]["brokerage"]), license="799999", mls_id="M59999")
    return agents, twin


def write(name, header, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def main():
    agents, twin = make_agents()
    # CRM export, dialect A
    rows = []
    for i, a in enumerate(agents[:110]):
        first, last = (a["first"].upper(), a["last"].upper()) if i % 9 == 0 else (a["first"], a["last"])
        rows.append([first, last, a["email"] if i % 3 else "", fmt(a["phone"], i), a["brokerage"] + (" LLC" if i % 5 == 0 else ""),
                     a["license"] if i % 2 else "", "Open" if i % 4 else "Attempted to contact"])
    rows.append(["", "", "", "", "", "", ""])
    rows.append(["Test", "Record", "test@example.com", "", "Sample Brokerage", "", ""])
    rows.append([twin["first"], twin["last"], twin["email"], fmt(twin["phone"], 0), twin["brokerage"], twin["license"], "Open"])
    write("crm_export_a.csv", ["First Name", "Last Name", "Email", "Mobile Phone Number", "Company Name", "TREC License Number", "Lead Status"], rows)

    # CRM export, dialect B (overlaps A, adds emails, "Last, First" names)
    rows = []
    for i, a in enumerate(agents[60:140]):
        name = f"{a['last']}, {a['first']}" if i % 2 else f"{a['first']} {a['last']}"
        rows.append([name, a["email"] if i % 4 != 1 else "", fmt(a["phone"], i + 1) if i % 6 else "", a["brokerage"]])
    rows.append(["", "", "", ""])
    write("crm_export_b.csv", ["Full Name", "E-mail Address", "Phone", "Brokerage"], rows)

    # an old outreach list version (lower priority), partial overlap, name+brokerage only for some
    rows = []
    for i, a in enumerate(agents[::3]):
        rows.append([a["first"], a["last"], "" if i % 2 else fmt(a["phone"], 3), a["brokerage"] + " Group", a["mls_id"] if i % 3 == 0 else ""])
    rows.append(["DO NOT USE", "", "", "", ""])
    write("old_outreach_list.csv", ["Agent First Name", "Agent Last Name", "Cell", "Office", "MLS ID"], rows)

    # two overlapping per-closing MLS exports with different header dialects
    closings = []
    for a in agents:
        for k in range(a["closings"]):
            d = a["last_close"] - timedelta(days=60 * k)
            closings.append((a, d, int(a["avg_price"] * R.uniform(0.93, 1.07)), round(a["miles"] + R.uniform(-1, 1), 1)))
    e1 = [[f"{a['first']} {a['last']}", fmt(a["phone"], 0), a["brokerage"], d.isoformat(), p, m, a["mls_id"]]
          for a, d, p, m in closings if R.random() < 0.7]
    write("mls_closings_export_1.csv", ["Buyer Agent", "Buyer Agent Direct Phone", "Buyer Office", "Close Date", "Close Price", "Distance", "Buyer Agent Mls Id"], e1)
    e2 = [[a["first"], a["last"], fmt(a["phone"], 1), a["brokerage"], d.strftime("%m/%d/%Y"), p, m, a["mls_id"]]
          for a, d, p, m in closings if R.random() < 0.85]
    write("mls_closings_export_2.csv", ["BA First Name", "BA Last Name", "BA Cell", "Buyer Office", "Close Date", "Close Price", "Mi to Community", "Buyer Agent Mls Id"], e2)

    # a reply-STOP agent who is also a top producer, so suppression is visible in the call-first list
    stop_agent = max(agents, key=lambda a: a["closings"])
    # SMS replies: some agents opted out
    rows = [[fmt(a["phone"], 2), "STOP" if i % 2 == 0 else "Thanks, will share with my buyers"] for i, a in enumerate(R.sample(agents[:40], 6))]
    rows.append([fmt(stop_agent["phone"], 3), "Stop"])
    write("sms_replies.csv", ["Phone", "Reply"], rows)

    # closed sales for reverse prospecting
    rows = []
    fin = ["FHA"] * 9 + ["VA"] * 4 + ["Conventional"] * 6 + ["Cash"] * 2
    remarks = ["Lovely corner lot near the park.", "Tenant occupied, lease ends in March.", "Sold as-is, cash only.",
               "Move-in ready with upgraded kitchen.", "Bank owned property.", "Great school zone, open floor plan.", ""]
    buyer_agents = agents[:90]
    for i in range(170):
        a = R.choice(buyer_agents[:25]) if R.random() < 0.45 else R.choice(buyer_agents)
        d = AS_OF - timedelta(days=R.randint(3, 700))
        street, num = R.choice(STREETS), R.randint(1000, 9899)
        sub = "Sample Creek" if R.random() < 0.6 else R.choice(["Maple Hollow Estates", "Quail Run North"])
        name = "Non-MLS Agent" if i % 37 == 0 else f"{a['first']} {a['last']}"
        rows.append([str(num), "", street, R.choice(SUFFIX), "", d.strftime("%m/%d/%Y"), R.randint(300, 410) * 1000,
                     name, a["brokerage"], fmt(a["phone"], 0), a["email"], R.choice(fin), sub, R.choice(remarks), R.choice([2023, 2024, 2025])])
        if i % 20 == 0:  # duplicate row as MLS exports often carry
            rows.append(list(rows[-1]))
    write("mls_closed_sales.csv", ["Street Number", "Street Dir Prefix", "Street Name", "Street Suffix", "Street Dir Suffix",
                                   "Close Date", "Close Price", "Buyer Agent Full Name", "Buyer Office Name",
                                   "Buyer Agent Direct Phone", "Buyer Agent Email", "Buyer Financing", "Subdivision Name",
                                   "Public Remarks", "Year Built"], rows)
    print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.csv"))))


if __name__ == "__main__":
    main()


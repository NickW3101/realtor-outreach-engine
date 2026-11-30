
from outreach.aggregate import aggregate_export, merge_exports
from outreach.dedupe import resolve
from outreach.ingest import Record


def rec(src="A", pr=50, **kw):
    return Record(source=src, priority=pr, **kw)


def test_phone_and_email_links_chain_across_sources():
    rs = [rec(first="Kai", last="Barlow", phone="2145550101"),
          rec("B", 40, first="K.", last="Barlow", phone="2145550101", email="kai@example.com"),
          rec("C", 30, first="Kai", last="B", email="kai@example.com", brokerage="Lakeside Realty")]
    agents, st = resolve(rs)
    assert len(agents) == 1 and st.duplicates_removed == 2


def test_name_plus_brokerage_links_even_without_contact_fields():
    agents, _ = resolve([rec(first="Sage", last="Iverson", brokerage="Lakeside Realty LLC", phone="2145550102"),
                         rec(first="Sage", last="Iverson", brokerage="Lakeside Realty Group")])
    assert len(agents) == 1


def test_same_name_different_people_are_not_merged():
    agents, _ = resolve([rec(first="Avery", last="Abbott", phone="2145550101", brokerage="Lakeside Realty"),
                         rec(first="Avery", last="Abbott", phone="4695550141", brokerage="Copperleaf Real Estate")])
    assert len(agents) == 2


def test_name_only_union_when_unambiguous():
    agents, _ = resolve([rec(first="Wren", last="Holloway", phone="2145550103"), rec(first="Wren", last="Holloway")])
    assert len(agents) == 1


def test_highest_priority_source_wins_and_fill_is_counted():
    agents, st = resolve([rec("CRM", 90, first="Gray", last="Nakamura", phone="2145550104"),
                          rec("Old", 10, first="Grey", last="Nakamura", phone="2145550104", email="gray@example.com")])
    (a,) = agents
    assert a.first == "Gray" and a.email == "gray@example.com" and a.email_source == "Old"
    assert st.enriched_emails == 1 and st.cross_source_email_fills == 1


def test_overlapping_mls_exports_take_max_not_sum():
    e1 = aggregate_export([{"Buyer Agent": "Noel Jansen", "Buyer Agent Direct Phone": "214-555-0105",
                            "Close Date": d, "Close Price": "350000"} for d in ("2026-01-01", "2026-03-01")])
    e2 = aggregate_export([{"BA First Name": "Noel", "BA Last Name": "Jansen", "BA Cell": "(214) 555-0105",
                            "Close Date": d, "Close Price": "350000"} for d in ("01/01/2026", "03/01/2026", "05/01/2026")])
    (r,) = merge_exports(e1, e2)
    assert r.closings == 3 and str(r.last_close) == "2026-05-01"


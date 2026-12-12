
from outreach.callsheet import build, opener, why
from outreach.mls import prospect


def sale(agent, d, addr="1200", fin="FHA", sub="Sample Creek", remarks="", price="350000"):
    return {"Street Number": addr, "Street Name": "Sample Creek", "Street Suffix": "Dr", "Close Date": d,
            "Close Price": price, "Buyer Agent Full Name": agent, "Buyer Office Name": "Lakeside Realty",
            "Buyer Agent Direct Phone": "214-555-0110", "Buyer Agent Email": "a@example.com",
            "Buyer Financing": fin, "Subdivision Name": sub, "Public Remarks": remarks}


ROWS = [
    sale("KAI BARLOW", "05/01/2026", "1201"), sale("Kai Barlow", "07/01/2026", "1202"),
    sale("Kai Barlow", "07/01/2026", "1202"),                      # duplicate export row
    sale("Sage Iverson", "08/01/2026", "1300", fin="Cash"),
    sale("Wren Holloway", "09/01/2026", "1400", remarks="Tenant occupied through March"),
    sale("Logan Marquez", "10/01/2026", "1500", sub="Quail Run North"),
    sale("Non-MLS Agent", "10/02/2026", "1600"),
]


def test_dedupe_tiers_and_signals():
    agents, st = prospect(ROWS, community="Sample Creek", warm_list=["Logan Marquez"])
    assert st.rows == 7 and st.unique_closings == 6 and st.non_mls_excluded == 1 and st.agents == 4
    by = {a.name: a for a in agents}
    assert by["Kai Barlow"].count == 2 and by["Kai Barlow"].tier == 1 and by["Kai Barlow"].community == 2
    assert by["Sage Iverson"].tier == 2 and by["Sage Iverson"].cash == 1
    assert by["Wren Holloway"].tier == 2 and "tenant" in by["Wren Holloway"].investor_signals
    assert by["Logan Marquez"].tier == 3 and by["Logan Marquez"].warm
    assert [a.name for a in agents] == ["Kai Barlow", "Wren Holloway", "Sage Iverson", "Logan Marquez"]


def test_names_that_start_with_non_are_not_excluded():
    rows = [sale("Nona Delgado", "11/01/2026", "1700"),
            sale("Non Member", "11/02/2026", "1701"),
            sale("Non-MLS Agent", "11/03/2026", "1702")]
    agents, st = prospect(rows, community="Sample Creek")
    assert [a.name for a in agents] == ["Nona Delgado"]
    assert st.non_mls_excluded == 2


def test_opener_is_grounded_in_the_agents_latest_closing():
    agents, _ = prospect(ROWS, community="Sample Creek")
    kai = agents[0]
    line = opener(kai, "Taylor Brooks", "Sample Creek", "Homes are ready now.")
    assert line.startswith("Hi Kai,") and "1202 Sample Creek Dr" in line
    w = why(kai, "Sample Creek")
    assert "Closed 2 homes" in w and "2 in Sample Creek" in w and "July 2026" in w and "$350,000" in w


def test_missing_agent_column_fails_loudly():
    import pytest
    with pytest.raises(ValueError, match="Buyer Agent Full Name"):
        prospect([{"Agent": "Kai Barlow", "Close Date": "05/01/2026"}])


def test_negated_remarks_are_not_investor_signals():
    rows = [sale("Nia Pruitt", "11/01/2026", "1700", remarks="No rentals or investors allowed in this community")]
    agents, _ = prospect(rows)
    assert agents[0].investor_signals == [] and agents[0].tier == 3


def test_why_without_a_close_date_has_no_dangling_in_recently():
    rows = [sale("Nia Pruitt", "", "1700")]
    agents, _ = prospect(rows)
    w = why(agents[0], "Sample Creek")
    assert "recently" not in w and w.endswith(".")


def test_callsheet_rows_have_tracking_columns():
    agents, _ = prospect(ROWS)
    rows = build(agents, "Taylor Brooks", "Sample Creek", "Homes are ready now.", limit=2)
    assert len(rows) == 2 and rows[0]["Called?"] == "" and rows[0]["Phone"] == "(214) 555-0110"


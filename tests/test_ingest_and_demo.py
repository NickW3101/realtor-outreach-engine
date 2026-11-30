
import json
from pathlib import Path

from outreach.ingest import LoadStats, load_contacts, to_record

ROOT = Path(__file__).resolve().parent.parent


def test_both_crm_dialects_map_to_one_shape():
    a = to_record({"First Name": "QUINN", "Last Name": "OKAFOR", "Mobile Phone Number": "(214) 555-0120",
                   "Company Name": "Lakeside Realty"}, "A", 90)
    b = to_record({"Full Name": "Okafor, Quinn", "Phone": "214.555.0120", "Brokerage": "Lakeside Realty"}, "B", 80)
    assert (a.first, a.last, a.phone, a.brokerage) == (b.first, b.last, b.phone, b.brokerage) == ("Quinn", "Okafor", "2145550120", "Lakeside Realty")


def test_test_and_blank_rows_are_counted(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("First Name,Last Name,Email\n,,\nTest,Record,t@example.com\nDO NOT USE,,\nSage,Iverson,\n,,,\n")
    st = LoadStats()
    recs = load_contacts(p, "x", 1, st)
    assert [r.first for r in recs] == ["Sage"] and st.dropped_blank == 2 and st.dropped_test == 2


def test_demo_page_data_matches_the_sample():
    js = (ROOT / "docs" / "assets" / "sample-data.js").read_text()
    data = json.loads(js.split("window.SAMPLE = ", 1)[1].rstrip().rstrip(";"))
    assert data["closedSalesCsv"] == (ROOT / "data" / "sample" / "mls_closed_sales.csv").read_text()
    assert data["stats"]["dedupe"]["entities_out"] == 141



import json
from pathlib import Path

from outreach.compliance import suppressed_phones, validate_query_pack

ROOT = Path(__file__).resolve().parent.parent


def test_stop_variants_are_suppressed():
    rows = [{"Phone": "214-555-0101", "Reply": "STOP"}, {"Phone": "214-555-0102", "Reply": "unsubscribe please"},
            {"Phone": "214-555-0103", "Reply": "Thanks!"}, {"Phone": "214-555-0104", "Reply": "Stop texting me"}]
    assert suppressed_phones(rows) == {"2145550101", "2145550102", "2145550104"}


def test_example_pack_is_allowed():
    assert validate_query_pack(json.loads((ROOT / "config" / "query_pack.example.json").read_text())) == []


def test_restricted_fields_are_refused():
    pack = json.loads((ROOT / "config" / "query_pack.example.json").read_text())
    pack["fields"] += ["Private Remarks", "Showing Instructions", "Lockbox Type", "Seller Phone", "Buyer Agency Compensation"]
    problems = validate_query_pack(pack)
    assert len([p for p in problems if "not allowed" in p]) == 5
    assert any("at most 22" in p for p in problems)


def test_narrow_criteria_required_and_no_export_everything():
    problems = validate_query_pack({"fields": [], "criteria": {}})
    assert any("empty" in p for p in problems) and sum("criteria." in p for p in problems) == 3



from datetime import date

from outreach.normalize import brokerage_key, fmt_phone, norm_email, parse_date, phone_digits, smart_case, split_full_name


def test_phone_formats_collapse():
    assert {phone_digits(p) for p in ["(214) 555-0101", "214-555-0101", "+1 214.555.0101", "2145550101"]} == {"2145550101"}
    assert phone_digits("555-0101") == "" and fmt_phone("2145550101") == "(214) 555-0101"


def test_names():
    assert split_full_name("Okafor, Quinn") == ("Quinn", "Okafor")
    assert split_full_name("Reese Abbott Jr.") == ("Reese", "Abbott")
    assert smart_case("DANA MCALLISTER") == "Dana McAllister"
    assert smart_case("McKenna") == "McKenna"


def test_brokerage_variants_match():
    assert brokerage_key("Lakeside Realty LLC") == brokerage_key("Lakeside Realty Group") == brokerage_key("lakeside realty")
    assert brokerage_key("Lakeside Realty") != brokerage_key("Copperleaf Real Estate")


def test_email_and_dates():
    assert norm_email(" Kai.X@Example.com ") == "kai.x@example.com" and norm_email("not an email") == ""
    assert parse_date("07/20/2026") == parse_date("2026-07-20") == date(2026, 7, 20)


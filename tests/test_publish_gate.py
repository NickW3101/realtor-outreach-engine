
"""Publish gate: the repository itself must pass its own sanitizer before it ships.

Fails on any email outside example domains, any phone number outside the 555
range, or any secret-looking token in tracked text files.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = {".py", ".md", ".json", ".html", ".js", ".txt", ".yml", ".yaml", ".toml", ".csv"}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
PHONE = re.compile(r"\(?\b(\d{3})\)?[ .-](\d{3})[ .-]\d{4}\b")
SECRET = re.compile(r"\b(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[bp]-[A-Za-z0-9-]{10,})")


def files():
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix in TEXT and ".git" not in p.parts and "__pycache__" not in p.parts:
            yield p


def test_no_real_emails():
    bad = [(p.name, m.group(0)) for p in files() for m in EMAIL.finditer(p.read_text(encoding="utf-8"))
           if not m.group(1).lower().endswith(("example.com", "example.net"))]
    assert bad == []


def test_no_real_phone_numbers():
    bad = [(p.name, m.group(0)) for p in files() for m in PHONE.finditer(p.read_text(encoding="utf-8"))
           if m.group(2) != "555" and m.group(1) != "555"]
    assert bad == []


def test_no_secrets():
    assert [p.name for p in files() if SECRET.search(p.read_text(encoding="utf-8"))] == []



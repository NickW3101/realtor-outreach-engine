
import csv
import subprocess
import sys
from pathlib import Path

import pytest

from outreach import pipeline

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    out = tmp_path_factory.mktemp("results")
    return pipeline.run(ROOT / "config" / "example.json", out), out


def test_entity_resolution_recovers_the_true_roster(result):
    res, _ = result
    # the generator creates 140 agents plus one different person who shares agent 0's name
    assert res["stats"]["dedupe"]["entities_out"] == 141
    phones = [a.phone for a in res["agents"] if a.phone]
    assert len(phones) == len(set(phones))


def test_stop_is_carried_everywhere_and_held_out_of_call_first(result):
    res, _ = result
    stopped = {(r["First Name"], r["Last Name"]) for r in res["master"] if r["Do Not Contact / STOP"]}
    assert stopped
    assert not stopped & {(r["First Name"], r["Last Name"]) for r in res["call_first"]}


def test_blank_and_test_rows_are_counted_not_lost(result):
    load = result[0]["stats"]["load"]
    assert load["dropped_blank"] == 2 and load["dropped_test"] == 2


def test_call_first_is_ranked_and_capped(result):
    cf = result[0]["call_first"]
    assert len(cf) == 25 and [r["Score"] for r in cf] == sorted((r["Score"] for r in cf), reverse=True)


def test_deliverable_files(result):
    _, out = result
    for f in ("roster_master.csv", "roster_call_first.csv", "roster_needs_info.csv", "roster_analyst.csv",
              "prospects_callsheet.csv", "stats.json", "report.html"):
        assert (out / f).stat().st_size > 0
    with open(out / "roster_needs_info.csv") as fh:
        rows = list(csv.DictReader(fh))
    assert rows and all(r["What's Missing"] for r in rows)


def test_cli_run_and_validate(tmp_path):
    r = subprocess.run([sys.executable, "-m", "outreach", "run", "--out", str(tmp_path)], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0 and "CALL FIRST" in r.stdout and "OPENER #1" in r.stdout
    bad = tmp_path / "bad.json"
    bad.write_text('{"fields": ["Private Remarks"], "criteria": {}}')
    r = subprocess.run([sys.executable, "-m", "outreach", "validate-query", str(bad)], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 1 and "REFUSED" in r.stdout


def test_synthetic_data_is_reproducible(tmp_path):
    before = {p.name: p.read_bytes() for p in (ROOT / "data" / "sample").glob("*.csv")}
    subprocess.run([sys.executable, "scripts/make_synthetic_data.py"], cwd=ROOT, check=True, capture_output=True)
    after = {p.name: p.read_bytes() for p in (ROOT / "data" / "sample").glob("*.csv")}
    assert before == after


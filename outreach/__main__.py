
"""Command line: python -m outreach <command>

  run             --config FILE [--out DIR]   Full pipeline; writes CSV tabs, stats.json and report.html
  prospect        --closings FILE [--community NAME] [--top N]   Reverse prospecting only, printed
  validate-query  FILE                        Refuse a query pack that asks for restricted MLS fields
  synth                                       Regenerate data/sample/ (deterministic)
"""
from __future__ import annotations

import argparse
import json
import runpy
import sys
from pathlib import Path

from . import compliance, mls, pipeline
from .ingest import read_rows

ROOT = Path(__file__).resolve().parent.parent


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m outreach", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("--config", default=str(ROOT / "config" / "example.json")); r.add_argument("--out", default=str(ROOT / "results"))
    pr = sub.add_parser("prospect"); pr.add_argument("--closings", required=True); pr.add_argument("--community", default=""); pr.add_argument("--top", type=int, default=10)
    v = sub.add_parser("validate-query"); v.add_argument("file")
    sub.add_parser("synth")
    a = p.parse_args(argv)

    if a.cmd == "run":
        res = pipeline.run(a.config, a.out)
        s = res["stats"]
        print(f"loaded {s['load']['loaded']} rows (+{s['mls_agents_aggregated']} MLS agent aggregates); "
              f"dropped {s['load']['dropped_blank']} blank, {s['load']['dropped_test']} test, {s['load']['dropped_junk']} junk")
        print(f"dedupe: {s['dedupe']['records_in']} records -> {s['dedupe']['entities_out']} agents "
              f"({s['dedupe']['duplicates_removed']} duplicates removed, {s['dedupe']['enriched_emails']} emails filled from other lists)")
        print(f"compliance: {s['suppressed_stop']} STOP/Do Not Contact carried through every tab and held out of Call First")
        rp = s["reverse_prospecting"]
        if rp:
            print(f"reverse prospecting: {rp['rows']} rows -> {rp['unique_closings']} unique closings -> {rp['agents']} buyer's agents {rp['tiers']}")
        print("\nCALL FIRST (top 5):")
        for row in res["call_first"][:5]:
            name = f"{row['First Name']} {row['Last Name']}"
            n = row["Buyer Closings"]
            print(f"  {row['Score']:>6}  {name:<20} {row['Brokerage'][:36]:<36} {n} closing{'s' if n != 1 else ''}")
        if res["sheet"]:
            print("\nOPENER #1 (top of the reverse-prospecting call sheet):", res["sheet"][0]["Talk track / text opener"])
        print(f"\nwrote {a.out}/report.html and CSV tabs")
        return 0
    if a.cmd == "prospect":
        agents, st = mls.prospect(read_rows(a.closings), a.community)
        print(json.dumps({k: v for k, v in st.__dict__.items()}, default=str))
        for ag in agents[: a.top]:
            print(f"T{ag.tier} {ag.count}x {ag.name} | {ag.office} | cash={ag.cash} | latest {ag.latest_date}")
        return 0
    if a.cmd == "validate-query":
        problems = compliance.validate_query_pack(json.loads(Path(a.file).read_text()))
        if problems:
            print("REFUSED:\n  - " + "\n  - ".join(problems))
            return 1
        print("OK: query pack requests only approved fields")
        return 0
    if a.cmd == "synth":
        runpy.run_path(str(ROOT / "scripts" / "make_synthetic_data.py"), run_name="__main__")
        return 0
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (FileNotFoundError, ValueError, KeyError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(2)


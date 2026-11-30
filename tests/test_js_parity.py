
"""Browser demo and Python pipeline must produce the same ranked call sheet (skipped without Node)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from outreach.callsheet import opener, why
from outreach.ingest import read_rows
from outreach.mls import prospect

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
SAMPLE = ROOT / "data" / "sample" / "mls_closed_sales.csv"


@pytest.mark.skipif(NODE is None, reason="node not installed")
def test_prospect_parity():
    script = f"""
const E = require({json.dumps(str(ROOT / 'docs/assets/engine.js'))});
const rows = E.parseCSV(require('fs').readFileSync({json.dumps(str(SAMPLE))}, 'utf8'));
const r = E.prospect(rows, 'Sample Creek', ['Avery Abbott']);
process.stdout.write(JSON.stringify({{stats: r.stats, agents: r.agents.map(a => [a.name, a.tier, a.count, a.cash, a.community, a.warm,
  E.fmtPhone(a.phone), E.why(a, 'Sample Creek'), E.opener(a, 'Rep', 'Sample Creek', 'Offer.')])}}));"""
    js = json.loads(subprocess.run([NODE, "-e", script], capture_output=True, text=True, check=True).stdout)
    agents, st = prospect(read_rows(SAMPLE), "Sample Creek", ["Avery Abbott"])
    from outreach.normalize import fmt_phone
    py = [[a.name, a.tier, a.count, a.cash, a.community, a.warm, fmt_phone(a.phone), why(a, "Sample Creek"),
           opener(a, "Rep", "Sample Creek", "Offer.")] for a in agents]
    assert js["agents"] == py
    assert (js["stats"]["unique_closings"], js["stats"]["agents"], js["stats"]["tiers"]) == (st.unique_closings, st.agents, st.tiers)


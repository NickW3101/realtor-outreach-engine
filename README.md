
# Realtor Outreach Engine

**MLS reverse prospecting, as software. It turns scattered Realtor lists and raw MLS closings into one deduplicated, ranked, compliant call sheet, where every call opens with a real deal that agent already closed.**

[**▶ Live demo**](https://nickw3101.github.io/realtor-outreach-engine/) (runs in your browser; your CSV never leaves the page) · `python -m outreach run` (no install, standard library only) · 35 tests

---

## The problem

In new-home sales, Realtors bring most of the buyers. Over my career, 400+ of my 500+ home sales came through Realtor partners. Yet most builder outreach to agents is low-intent: paid social, a blast email, or a list that has been copied into five versions across shared drives, full of duplicates, junk rows, two CRM header formats and people who already replied STOP. Nobody can say which agents are worth calling, so every campaign starts by cleaning the same mess by hand.

Meanwhile, the agents who have already closed buyers nearby, on comparable homes at comparable prices, are sitting in the MLS.

## What I built, and the result

At a regional homebuilder, I moved Broker Open outreach from low-intent paid social to **targeted reverse-prospecting agent lists from the regional MLS system**, matched against quick-move-in homes. **Realtor RSVPs more than doubled over a single weekend, from 29 to 62.**

This repository is a public clean-room rebuild. It consolidates scattered Realtor lists into one roster and builds an agent-run MLS reverse-prospecting package that produces tiered call lists, talk tracks, and texts. All data in this repository is synthetic.

It ships with synthetic data, automated tests, and a browser demo. The original scripts and outputs are withheld because they contain real agents' personal data (see [EVIDENCE.md](EVIDENCE.md)).

## How this was built

I wrote the rules, specs, and acceptance tests, and directed Claude Code to implement them.

| Stage | What it does | Code |
|---|---|---|
| **Ingest** | Loads every list version across CRM header dialects. Blank, test and junk rows are counted and dropped, never silently lost. | `outreach/ingest.py` |
| **Aggregate** | Rolls per-closing MLS exports up to per-agent counts. Overlapping exports take the **max, never the sum**, so nothing is double counted. | `outreach/aggregate.py` |
| **Resolve** | Union-find entity resolution on phone, email, name + brokerage, name + MLS ID and name + license, plus a guarded name-only merge that never fuses two different people who share a name. | `outreach/dedupe.py` |
| **Suppress** | STOP replies and Do Not Contact become a column on every tab and keep people off Call First. | `outreach/compliance.py` |
| **Score** | Closings × recency × distance to the community × price fit, with every factor exposed in the analyst tab. | `outreach/score.py` |
| **Reverse prospect** | Closed sales → deduplicated closings → buyer's agents. Cash and investor signals come from public remarks, then agents are tiered and cross-marked against the warm list. | `outreach/mls.py` |
| **Call sheet** | Each row gives why you are calling and an opener built on the agent's own most recent closing. | `outreach/callsheet.py` |
| **Query guard** | Refuses an MLS query pack that asks for confidential remarks, showing or lockbox data, seller contacts or compensation fields. | `outreach/compliance.py` |

On the synthetic sample, the pipeline recovers the true roster exactly. It finds 140 generated agents plus one *different* person who shares a name with one of them, so it outputs 141 agents with no merged twins, and the tests check this.

## Architecture

```mermaid
flowchart LR
    subgraph Sources
      A[CRM export<br/>dialect A]
      B[CRM export<br/>dialect B]
      O[Old outreach lists]
      M1[MLS closings export 1]
      M2[MLS closings export 2]
      S[SMS replies]
      Q[MLS query pack]
    end
    Q -->|validate: no restricted fields| CS[(Closed sales pull)]
    A & B & O --> I[Ingest<br/>header aliases, drop blank/test/junk]
    M1 & M2 --> G[Aggregate per agent<br/>max, never sum]
    I --> U[Union-find<br/>entity resolution]
    G --> U
    S --> X[STOP / DNC suppression]
    U --> X --> R[Score<br/>closings × recency × distance × price fit]
    CS --> P[Reverse prospecting<br/>dedupe closings, tiers, cash + investor signals]
    X --> P
    R --> D[Deliverable]
    P --> D
    D --> D1[Start Here<br/>peer notes]
    D --> D2[Call First]
    D --> D3[Call sheet + openers]
    D --> D4[Master / Needs Info / Analyst]
```

## Quick start

No installs. Python 3.9+.

```bash
git clone https://github.com/NickW3101/realtor-outreach-engine && cd realtor-outreach-engine

python -m outreach run                                   # full pipeline on the synthetic sample -> results/
open results/report.html                                 # Start Here, Call First, call sheet, Master, Needs Info
python -m outreach prospect --closings data/sample/mls_closed_sales.csv --community "Sample Creek"
python -m outreach validate-query config/query_pack.example.json
python -m outreach synth                                 # regenerate the synthetic data (deterministic)

pip install pytest && pytest -q                          # 35 tests, including JS/Python parity and a publish gate
```

Open `docs/index.html` for the interactive demo, or drop in your own MLS CSV export with the same headers.

<details><summary>Sample output: <code>python -m outreach run</code></summary>

All figures in this sample output (242 rows loaded, 330 records deduplicated to 141 agents, 179 reverse-prospecting rows producing 68 buyer's agents) are output from a synthetic demonstration dataset, not production data.

```text
loaded 242 rows (+92 MLS agent aggregates); dropped 2 blank, 2 test, 0 junk
dedupe: 330 records -> 141 agents (189 duplicates removed, 13 emails filled from other lists)
compliance: 4 STOP/Do Not Contact carried through every tab and held out of Call First
reverse prospecting: 179 rows -> 170 unique closings -> 68 buyer's agents {'tier_1': 35, 'tier_2': 18, 'tier_3': 15}

CALL FIRST (top 5):
   45.46  Umi Pemberton        Trinity Bend Realty                  3 closings
   42.08  Reese Abbott         Bluebonnet Partners Real Estate LLC  5 closings
   41.28  Dana Rasmussen       Bluebonnet Partners Real Estate      1 closing
   39.59  Yael Jansen          Bluebonnet Partners Real Estate      3 closings
   38.77  Parker Garrison      Mesa Verde Realtors                  5 closings

REVERSE-PROSPECTING OPENER #1: Hi Wren, this is Casey Brooks at Sample Creek. You brought the buyer to 7887 Quail Run Trl in May 2026, so you know this area. I have move-in-ready homes there now and would love to get your buyers through this weekend. Can I send you the short list?

wrote results/report.html and CSV tabs
```
</details>

## Repository layout

```text
outreach/        Python package (standard library only), one module per stage
config/          example.json (pipeline run) and query_pack.example.json (MLS pull)
data/sample/     synthetic CSVs: two CRM dialects, an old list, two overlapping MLS exports, SMS replies, closed sales
scripts/         make_synthetic_data.py, build_demo.py
docs/            GitHub Pages demo (index.html + assets/engine.js) and METHOD.md
tests/           pytest suite: unit, end-to-end, CLI, JS parity, reproducibility, publish gate
```

## Design decisions worth stealing

- **The front tab is peer notes, not a tutorial.** "Call down this list, top to bottom. That is all." The analysis lives in its own tab, where it helps instead of lecturing.
- **The first sentence is earned.** "You brought the buyer to 7887 Quail Run Trl in May 2026, so you know this area" beats any pitch.
- **Compliance is a column, not a memo.** Suppression travels with the data, and the query guard runs before the pull.
- **Judgment calls go to a human.** Conflicting snapshots are flagged, not silently resolved.

## Honest status

The original outreach method more than doubled Broker Open RSVPs (29 to 62) over one weekend; [docs/METHOD.md](docs/METHOD.md) is the sanitized method. **This repository's code is a rebuild written November 27, 2026.** It is not the original scripts, which embed real agents' data. Scoring curve shapes are this implementation's documented, configurable choices. All data here is synthetic.


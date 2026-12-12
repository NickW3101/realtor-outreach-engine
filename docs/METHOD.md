
# The reverse-prospecting method

> **Evidence tier: METHOD, SANITIZED.** This is written from the production query pack and ranking scripts (November 2026). Community names, the real ZIP and school district, prices tied to a former employer's community, and every agent's data are removed. `config/query_pack.example.json` is a synthetic instance.

## 1. Pull narrowly, and only the fields you need
One query, closed sales only, for the last 24 months:

| Criterion | Why |
|---|---|
| One ZIP code, one school district | buyers shop the school zone, so agents who closed there know your buyer |
| Living area and bedroom band matching the community's plans | comparable homes, not the whole market |
| Close-price band matching current inventory | agents whose buyers can afford it |
| Year built recent (new construction) | focuses on agents already comfortable with new-home buyers |
| Single-family subtype | removes noise |

The production export names 22 explicit fields, not "everything" (the example pack in `config/` lists 20 of them). Confidential remarks, showing instructions, lockbox and alarm data, seller contact details and compensation fields are **excluded by design**, so the pull stays well inside normal MLS use. `outreach/compliance.py` refuses any pack that asks for them.

**Expansion levers, in order:** loosen the year-built floor first (more leads, less targeting), then add the adjacent ZIP, and touch the school district last.

**Field heuristic worth keeping:** rent and resale track the *assigned high school zone*, not just the district. Even within one district, the top-rated high school zone commands higher rent and resale. Apply it at the high-school-zone level in comps, rent and prospecting work.

## 2. Rank honestly
- Deduplicate closings on (street address, close date, buyer's agent). MLS exports repeat rows.
- Exclude non-MLS agents.
- Tier first, then rank by closing count, then most recent close.
- Count cash purchases from the financing field, and read investor and landlord signals (tenant, leased, cash only, bank owned, foreclosure, probate, as-is) from **public** remarks only.
- **Tier 1**: 2+ closings. **Tier 2**: one-time cash buyers or investor signals. **Tier 3**: the rest, kept for when the list runs dry.
- Cross-mark agents already on a warm list so nobody gets a cold call twice.

## 3. Make the first sentence count
Every call-sheet row has an opener that references **that agent's own most recent closing** (address and month), so the first sentence of the call is about a deal the agent already did, not a pitch.

## 4. Design for the person who has to use it
- The front tab is plain peer notes ("call down this list, top to bottom"), not a tutorial. The analytical depth lives in an analyst tab.
- Judgment calls are flagged for a human instead of being silently resolved. For example, nobody is dropped just for appearing in an old "exclude" tab when the same person shows up in newer outreach lists.
- Suppression is a data property: the STOP / Do Not Contact column travels with every tab, including the list it keeps people off.


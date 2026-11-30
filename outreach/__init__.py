
"""realtor-outreach-engine: turn messy Realtor lists and MLS closings into a ranked, compliant call sheet.

Modules
-------
normalize   names, phones, emails, brokerages
ingest      CSV loading across CRM header dialects; blank/test/junk row drops
aggregate   per-closing MLS exports -> per-agent counts (overlapping exports: max, never sum)
dedupe      union-find entity resolution across every source
score       closings x recency x distance x price-fit ranking
mls         reverse prospecting: closed sales -> buyer's agents, tiers, cash and investor signals
compliance  STOP / Do Not Contact suppression and query-pack field validation
callsheet   per-agent openers grounded in the agent's own latest closing
report      CSV tabs + a static HTML report
pipeline    end-to-end orchestration

Standard library only. Python 3.9+.
"""

__version__ = "1.0.0"


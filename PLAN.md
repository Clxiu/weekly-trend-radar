# Project plan

## Goal

Produce a repeatable weekly briefing that explains which AI and technology terms are rising, which stories belong together, and what evidence supports each result. Keep the default pipeline usable without API keys or paid inference.

## Milestone 1 · Initial release

- [x] Collect two equal windows from GDELT and Hacker News Search.
- [x] Record provider coverage, result caps, and partial failures.
- [x] Rank rising words and phrases and group related headlines.
- [x] Generate a browsable HTML report and a versioned JSON report.
- [x] Add a scheduled GitHub Actions refresh and downloadable artifact.
- [x] Expose read-only MCP tools for term, topic, and coverage queries.

## Milestone 2 · Measure quality

- [ ] Build a labelled set of headline pairs covering paraphrases, syndicated copies, and unrelated stories with similar wording.
- [ ] Report cluster precision and recall on the labelled set and inspect false merges and splits.
- [ ] Compare rankings across sources and manually review examples of noisy terms that slip through.
- [x] Save weekly snapshots with full term counts and query their history in MCP.
- [x] Expose topic ranking, shared keywords and source links through MCP.
- [ ] Add term history charts to the HTML dashboard.

## Milestone 3 · Broaden coverage

- [ ] Add source presets and a timezone setting after the default AI feed has a stable baseline.
- [x] Add four public publisher RSS feeds for news, research, and release coverage.
- [x] Publish a single weekly topic with an extractive briefing and source links.
- [ ] Evaluate local semantic embeddings against the lexical baseline before adding a model dependency.

Paid X API access, Facebook approval workflows, and a remote MCP deployment are outside the initial scope.

# Architecture and data

## Data flow

1. `radar/sources.py` requests two contiguous seven-day windows in UTC from each provider. GDELT searches English AI-related coverage. Hacker News Search returns AI-matching stories with at least three points and a word-boundary AI term in the title.
2. `radar/analysis.py` removes tracking parameters and collapses matching URLs or headlines. It records the earliest observed date and keeps related source links and publisher domains.
3. The analysis counts each term at most once per unique headline. Rising terms appear in at least two current-window headlines and have a higher headline share than in the previous window. Rank uses the share increase multiplied by `log(1 + current_count)`.
4. Current-window topics use inverse-document-frequency weighted unigrams and bigrams, L2 normalisation, and greedy cosine grouping. Groups need at least two headlines. The closest representative headline supplies the topic label. Publisher-domain count and group size determine topic order.
5. `radar/report.py` generates `out/index.html` and `out/report.json`. `mcp_server.py` reads the JSON file on each request.

## Report contract

| JSON field | Meaning |
| --- | --- |
| `schema_version` | Report format version |
| `generated_at`, `current_start`, `previous_start` | UTC timestamps defining both windows |
| `current_count`, `previous_count` | Unique headline counts used as denominators |
| `coverage` | Per-provider record counts, error status, and whether a result cap was reached |
| `trending_words` | Terms, counts, percentage-point change, ranking score, and linked examples |
| `topics` | Representative headline, member count, domains, shared terms, and linked evidence |

## Coverage and failure behaviour

The GDELT collector uses first-seen timestamps and requests at most 50 records per week. The Hacker News collector uses submission timestamps and requests up to 100 relevance-ranked records per week. The two providers cover different populations, so results should be interpreted as changes within this sample. Exact title deduplication can leave paraphrased copies separate. Lexical grouping can also miss paraphrases or group separate events with similar names.

If a provider fails in either window, it is excluded from both windows and the report marks it as unavailable. If all providers fail, the run exits without replacing existing reports. A successful response with no matches is treated as an empty window. Failed or capped coverage is visible in both the dashboard and MCP results.

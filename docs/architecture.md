# Architecture and data

## Data flow

1. `radar/sources.py` requests two contiguous seven-day windows in UTC from search APIs and fetches recent items from the publisher RSS feeds. GDELT searches English AI-related coverage. Hacker News Search returns AI-matching stories with at least three points and a word-boundary AI term in the title.
2. `radar/analysis.py` removes tracking parameters and collapses matching URLs or headlines. It records the earliest observed date and keeps related source links and publisher domains.
3. The analysis counts each term at most once per unique headline. Rising terms appear in at least two current-window headlines and have a higher headline share than in the previous window. Rank uses the share increase multiplied by `log(1 + current_count)`.
4. Current-window topics use inverse-document-frequency weighted unigrams and bigrams, L2 normalisation, and greedy cosine grouping. Groups need at least two headlines. The closest representative headline supplies the topic label. Publisher-domain count and group size determine topic order.
5. `radar/report.py` generates `out/index.html` and `out/report.json`. The collector also updates `out/history.json`. The MCP server reads the corresponding JSON file for each request.

## Report contract

| JSON field | Meaning |
| --- | --- |
| `schema_version` | Report format version |
| `generated_at`, `current_start`, `previous_start` | UTC timestamps defining both windows |
| `current_count`, `previous_count` | Unique headline counts used as denominators |
| `coverage` | Per-provider record counts, error status, and whether a result cap was reached |
| `trending_words` | Terms, counts, percentage-point change, ranking score, and linked examples |
| `topics` | Topic ID, representative headline, member count, dates, domains, shared terms, and linked evidence |
| `weekly_topic` | First-ranked topic, extractive briefing, and up to three linked headlines |
| `term_counts` | Full unigram and bigram headline counts for history queries, including terms outside the rising-words list |

## Coverage and failure behaviour

The GDELT collector uses first-seen timestamps and requests at most 50 records per week. The Hacker News collector uses submission timestamps and requests up to 100 relevance-ranked records per week. The two providers cover different populations, so results should be interpreted as changes within this sample. Exact title deduplication can leave paraphrased copies separate. Lexical grouping can also miss paraphrases or group separate events with similar names.

If a provider fails in either window, it is excluded from both windows and the report marks it as unavailable. If all providers fail, the run exits without replacing existing reports. A successful response with no matches is treated as an empty window. Failed or capped coverage is visible in both the dashboard and MCP results.

## Weekly archive

`history.json` uses archive schema version 1 and keys snapshots by UTC ISO week. Each snapshot stores the latest successful seven-day sample generated in that week, including its exact window dates, headline count, full term counts, and source coverage. Runs in the same week replace that week's snapshot. Up to 26 weeks are retained. A missing week, an empty sample, and an observed term with zero mentions are distinct.

GitHub Actions restores this file from the repository's `trend-history` branch and saves the refreshed file back to the branch. The branch contains the archive and the published snapshot. Downloading the latest report artifact gives a client the current report and its history. Historical points begin with the first run of this version, and the report retains the provider coverage of each snapshot.

## Publisher feeds and weekly briefing

The [Ars Technica AI](https://arstechnica.com/ai/feed/), [MIT News AI](https://news.mit.edu/topic/mitartificial-intelligence2-rss.xml), [Hugging Face](https://huggingface.co/blog/feed.xml), and [OpenAI News](https://openai.com/news/rss.xml) feeds contribute public headlines, dates, and URLs. A feed that does not reach the beginning of the earlier comparison window is used for current topic evidence only. Term counts and historical shares use providers with comparable samples in both windows.

The weekly briefing picks the top-ranked cluster and summarises its coverage dates, headline and publisher counts, and shared keywords. It shows up to three representative headlines, preferring different domains. It uses only the report data and can be empty when there is insufficient coverage to form a cluster.

## Portfolio publication

Each successful refresh exports the selected public report fields and weekly term archive as one `snapshot.json` file alongside `history.json` on this repository’s `trend-history` branch. The same commit updates both files. The portfolio reads `snapshot.json` from this public branch and displays its bundled backup if the remote snapshot is unavailable.

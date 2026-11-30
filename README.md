# Weekly Trend Radar

A small AI and technology trend tracker. It compares two seven-day windows, surfaces rising words and phrases, and groups related headlines into topics with links to the underlying news and discussions.

[Project plan](PLAN.md) · [Architecture and data](docs/architecture.md) · [MCP setup](docs/mcp.md)

## Run locally

Python 3.11 or newer is required. The collector and report generator use the standard library.

```sh
python -m radar
```

Open `out/index.html` in a browser. The same run writes `out/report.json` and updates the weekly archive at `out/history.json`. Use `python -m radar --output reports` to choose a different output directory.

## What the report shows

- **Weekly topic** ? the first-ranked cluster, with a brief evidence-based summary and selected headlines from distinct outlets where possible.
- **Rising terms** — words and two-word phrases appearing in at least two distinct headlines, ranked by gains in their share of headlines.
- **Topics** — clusters of related headlines, with representative titles, recurring terms, source domains, and evidence links.
- **Coverage** — how many records each provider contributed in each window, plus any failures or result caps.

The default sources are [GDELT DOC](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/), [Hacker News Search](https://hn.algolia.com/api), and the public RSS feeds from Ars Technica, MIT News, Hugging Face, and OpenAI. These requests require no API key. Analysis runs locally without a paid model. The dashboard describes a bounded sample of English-language coverage and discussion.

## Automatic refresh

The [GitHub Actions workflow](.github/workflows/radar.yml) runs daily at 03:17 UTC, on pushes to `main` that change the collector, tests, or workflow, and on manual dispatch. In the run summary, download the **trend-report** artifact and open its `index.html`. The artifact includes both JSON files for MCP. The workflow keeps up to 26 weekly snapshots on the `trend-history` branch so later runs can build on them.

The workflow also exports a public JSON snapshot to this repository’s `trend-history` branch for [MyWeb](https://github.com/Clxiu/MyWeb). The website reads that file directly, so a trend update needs no portfolio redeployment.

## MCP and development

Install the optional MCP SDK inside a Python environment, generate a report, and start the read-only stdio server.

```sh
python -m pip install -r requirements-mcp.txt
python -m radar
python mcp_server.py
```

The server waits for an MCP client on stdin. Its tools can query the current report, compare a term across saved weeks, or explain the ranking of a topic. See the [MCP setup guide](docs/mcp.md) for client configuration and tool examples. Run local checks with `python -m unittest discover -s tests`.

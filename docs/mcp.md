# MCP setup

The server uses stdio through the [MCP Python SDK](https://py.sdk.modelcontextprotocol.io/v1/). It reads the latest local JSON report or the weekly history archive on each call. MCP calls do not use source APIs or model APIs.

## Local client configuration

Create a Python environment, install `requirements-mcp.txt`, and generate the report with `python -m radar`. Adapt this example to your client's configuration format and use absolute paths.

```json
{
  "mcpServers": {
    "weekly-trend-radar": {
      "command": "/absolute/path/to/venv/bin/python",
      "args": ["/absolute/path/to/weekly-trend-radar/mcp_server.py"],
      "env": {
        "RADAR_REPORT": "/absolute/path/to/weekly-trend-radar/out/report.json"
      }
    }
  }
}
```

On Windows, the virtual environment interpreter is typically `.venv/Scripts/python.exe`. You can omit `RADAR_REPORT` if the JSON file is in the repository's default `out` directory. To use the scheduled run's output, download and extract its artifact and point `RADAR_REPORT` at the extracted `report.json`. The server looks for `history.json` in the same directory. Set `RADAR_HISTORY` to override that path.

## Tools

| Tool | Example | Returns |
| --- | --- | --- |
| `list_trending_words` | `{"limit": 5}` | Rising terms, both weekly counts, share changes, and linked examples |
| `list_topics` | `{"query": "agents", "limit": 3}` | Topic clusters matching the label or topic keywords |
| `get_term_history` | `{"term": "ai agents", "weeks": 8}` | Weekly headline counts and shares, exact window dates, and per-week source coverage |
| `get_topic_evidence` | `{"topic_id": "<id from list_topics>"}` | Current topic rank, ranking and grouping method, first/last seen dates, shared terms, and linked evidence |
| `get_weekly_topic` | `{}` | Extractive briefing for the first-ranked topic and up to three linked headlines |
| `get_coverage` | `{}` | Report time, both window sizes, and provider status |

Check the report date and coverage before drawing comparisons. Headlines and links are external evidence. The server passes them through as data and does not fetch or follow them.

Each history point reflects the latest seven-day sample saved in that UTC ISO week. Missing weeks return null counts. A sampled week can return a count of zero. For topic evidence, use the ID from the current `list_topics` response.

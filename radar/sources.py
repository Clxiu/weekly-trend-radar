"""Keyless adapters for bounded samples from GDELT and Hacker News."""
import json
import re
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

GDELT_QUERY = "artificial intelligence sourcelang:eng"
HN_QUERY = "AI"
HN_AI_TITLE = re.compile(
    r"\b(?:ai|llms?|artificial intelligence|machine learning|openai|chatgpt|llama|anthropic|claude|gemini)\b",
    re.IGNORECASE,
)
GDELT_LIMIT = 50


@dataclass(frozen=True)
class Story:
    title: str
    url: str
    date: datetime
    source: str
    discussion: str | None = None


def clean_url(value):
    if not isinstance(value, str):
        return None
    try:
        parts = urlsplit(value.strip())
        host = parts.hostname
        if parts.scheme not in {"http", "https"} or not host or parts.username:
            return None
    except ValueError:
        return None
    params = [(key, val) for key, val in parse_qsl(parts.query, keep_blank_values=True)
              if not key.lower().startswith("utm_") and key.lower() not in {"fbclid", "gclid"}]
    return urlunsplit((parts.scheme, host.lower(), parts.path.rstrip("/") or "/", urlencode(sorted(params)), ""))


def clean_title(value):
    return re.sub(r"\s+", " ", value).strip()[:350] if isinstance(value, str) else ""


def fetch_json(endpoint, params):
    request = Request(f"{endpoint}?{urlencode(params)}", headers={
        "User-Agent": "WeeklyTrendRadar/0.1",
        "Accept": "application/json",
    })
    for attempt in range(2):
        try:
            with urlopen(request, timeout=15) as response:
                return json.load(response)
        except HTTPError as error:
            if attempt or error.code not in {429, 500, 502, 503, 504}:
                raise RuntimeError(f"HTTP {error.code}") from error
        except (URLError, TimeoutError, ValueError) as error:
            if attempt:
                raise RuntimeError(type(error).__name__) from error
        time.sleep(5)


def gdelt(start, end):
    payload = fetch_json("https://api.gdeltproject.org/api/v2/doc/doc", {
        "query": GDELT_QUERY,
        "mode": "artlist",
        "format": "json",
        "sort": "DateDesc",
        "maxrecords": GDELT_LIMIT,
        "startdatetime": start.strftime("%Y%m%d%H%M%S"),
        "enddatetime": end.strftime("%Y%m%d%H%M%S"),
    })
    articles = payload.get("articles", []) if isinstance(payload, dict) else []
    stories = []
    for row in articles:
        title, url = clean_title(row.get("title")), clean_url(row.get("url"))
        try:
            date = datetime.strptime(row.get("seendate", ""), "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
        except (ValueError, TypeError):
            continue
        if title and url and start <= date < end:
            stories.append(Story(title, url, date, "GDELT"))
    return stories, len(articles) >= GDELT_LIMIT


def hacker_news(start, end):
    payload = fetch_json("https://hn.algolia.com/api/v1/search", {
        "query": HN_QUERY,
        "tags": "story",
        "numericFilters": f"created_at_i>={int(start.timestamp())},created_at_i<{int(end.timestamp())},points>=3",
        "hitsPerPage": 100,
    })
    hits = payload.get("hits", []) if isinstance(payload, dict) else []
    stories = []
    for row in hits:
        title = clean_title(row.get("title"))
        object_id = str(row.get("objectID", ""))
        if not object_id.isascii() or not object_id.isdecimal():
            continue
        discussion = f"https://news.ycombinator.com/item?id={object_id}"
        try:
            date = datetime.fromtimestamp(row["created_at_i"], UTC)
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            continue
        if HN_AI_TITLE.search(title) and start <= date < end:
            stories.append(Story(title, clean_url(row.get("url")) or discussion, date, "Hacker News", discussion))
    return stories, len(hits) >= 100


def collect(end):
    """Use only providers with data access for both periods, even if a period is empty."""
    boundaries = (end - timedelta(days=14), end - timedelta(days=7), end)
    stories, coverage = [], []
    for name, reader in (("Hacker News", hacker_news), ("GDELT", gdelt)):
        previous, current, errors = [], [], []
        previous_capped = current_capped = False
        for label, start, stop in zip(("previous", "current"), boundaries, boundaries[1:]):
            if name == "GDELT":
                time.sleep(5)
            try:
                records, capped = reader(start, stop)
                if label == "previous":
                    previous, previous_capped = records, capped
                else:
                    current, current_capped = records, capped
            except RuntimeError as error:
                errors.append(f"{label}: {error}")
        if not errors:
            stories.extend(previous + current)
        coverage.append({"source": name, "included": not errors, "previous": len(previous),
                         "current": len(current), "capped": previous_capped or current_capped, "errors": errors})
    return stories, coverage

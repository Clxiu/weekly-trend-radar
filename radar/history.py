"""Keep the latest rolling sample for each UTC ISO week."""
import json
import re
from datetime import datetime, timedelta

from .report import atomic_write

MAX_WEEKS = 26


def load_history(path):
    try:
        archive = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(archive, dict) or archive.get("schema_version") != 1 or not isinstance(archive.get("weeks"), dict):
        raise ValueError("Unsupported history archive.")
    return archive["weeks"]


def week_key(date):
    year, week, _ = date.isocalendar()
    return f"{year:04d}-W{week:02d}"


def add_snapshot(history, report):
    generated_at = report["generated_at"]
    key = week_key(datetime.fromisoformat(generated_at))
    stored = history.get(key)
    if not stored or datetime.fromisoformat(generated_at) >= datetime.fromisoformat(stored["generated_at"]):
        history[key] = {field: report[field] for field in
                        ("generated_at", "current_start", "current_count", "coverage", "term_counts")}
    latest_keys = sorted(history)[-MAX_WEEKS:]
    return {key: history[key] for key in latest_keys}


def save_history(path, history):
    data = {"schema_version": 1, "weeks": history}
    atomic_write(path, json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")


def term_history(history, term, weeks, end):
    normalised = " ".join(term.casefold().split())
    if not re.fullmatch(r"[a-z0-9-]{1,24}(?: [a-z0-9-]{1,24})?", normalised):
        raise ValueError("term must be an English word or a two-word phrase")
    if not 1 <= weeks <= MAX_WEEKS:
        raise ValueError(f"weeks must be between 1 and {MAX_WEEKS}")
    points = []
    for offset in reversed(range(weeks)):
        key = week_key(end - timedelta(weeks=offset))
        snapshot = history.get(key)
        if snapshot is None:
            points.append({"week": key, "status": "missing", "count": None, "share_percent": None})
            continue
        total = snapshot["current_count"]
        hits = snapshot["term_counts"].get(normalised, 0)
        points.append({"week": key, "status": "observed" if total else "empty",
                       "generated_at": snapshot["generated_at"], "window_start": snapshot["current_start"],
                       "sample_size": total, "count": hits if total else None,
                       "share_percent": round(100 * hits / total, 2) if total else None,
                       "coverage": snapshot["coverage"]})
    return {"term": normalised, "weeks": points}

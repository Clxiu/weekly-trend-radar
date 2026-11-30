"""Export the public portfolio payload from the latest generated report."""
import argparse
import json
from pathlib import Path

from .report import atomic_write

REPORT_FIELDS = (
    "schema_version", "generated_at", "current_start", "previous_start",
    "current_count", "previous_count", "coverage", "trending_words", "topics", "weekly_topic",
)


def export_snapshot(directory, destination):
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    history = json.loads((directory / "history.json").read_text(encoding="utf-8"))
    if report.get("schema_version") != 2 or not all(field in report for field in REPORT_FIELDS):
        raise ValueError("Expected a Weekly Trend Radar v2 report")
    if history.get("schema_version") != 1 or not isinstance(history.get("weeks"), dict):
        raise ValueError("Expected a Weekly Trend Radar v1 history archive")
    payload = {
        "schema_version": 1,
        "report": {field: report[field] for field in REPORT_FIELDS},
        "history": {"schema_version": 1, "weeks": history["weeks"]},
    }
    atomic_write(destination, json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    export_snapshot(args.directory, args.destination)


if __name__ == "__main__":
    main()

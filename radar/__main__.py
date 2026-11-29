"""Refresh the latest trend report from the configured sources."""
import argparse
from datetime import UTC, datetime
from pathlib import Path

from .analysis import analyse
from .history import add_snapshot, load_history, save_history
from .report import save
from .sources import collect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("out"), help="Report directory (default: out)")
    args = parser.parse_args()
    end = datetime.now(UTC).replace(microsecond=0)
    stories, coverage = collect(end)
    for provider in coverage:
        if provider["errors"]:
            print(f"{provider['source']}: {'; '.join(provider['errors'])}")
    if not any(provider["included"] for provider in coverage):
        parser.exit(1, "All sources failed. The previous report was kept.\n")
    report = analyse(stories, coverage, end)
    archive = args.output / "history.json"
    history = add_snapshot(load_history(archive), report)
    save(report, args.output)
    save_history(archive, history)
    print(f"Wrote {args.output / 'index.html'} {args.output / 'report.json'} and {archive}")


if __name__ == "__main__":
    main()

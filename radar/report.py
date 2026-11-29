"""Generate the JSON contract and a standalone, linked HTML dashboard."""
import json
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile

CSS = """
:root { color-scheme: light dark; font: 16px/1.6 system-ui, sans-serif; }
body { max-width: 68rem; margin: 0 auto; padding: clamp(1rem, 5vw, 4rem); }
h1, h2, h3 { line-height: 1.15; margin-block: .4em; }
h1 { font-size: clamp(2.5rem, 7vw, 4.5rem); letter-spacing: -.05em; }
header { border-bottom: 1px solid GrayText; margin-bottom: 2rem; padding-bottom: 1rem; }
section { margin-block: 2.25rem; }
a { text-underline-offset: .15em; }
.scroll { overflow: auto; }
table { border-collapse: collapse; width: 100%; text-align: left; }
th, td { border-bottom: 1px solid GrayText; padding: .55rem .75rem; }
td:first-child { font-weight: 650; }
article { border: 1px solid GrayText; border-radius: .65rem; padding: 1rem; margin: 1rem 0; }
summary { cursor: pointer; font-weight: 650; }
li + li { margin-top: .25rem; }
:focus-visible { outline: 2px solid LinkText; outline-offset: .2rem; }
"""


def tag(value):
    return escape(str(value), quote=True)


def link(url, label):
    return f'<a href="{tag(url)}" rel="noreferrer">{tag(label)}</a>'


def day(value):
    return value[:10]


def render(report):
    rows = "".join(
        f"<tr><td>{tag(word['term'])}</td><td>{word['current']}</td><td>{word['previous']}</td>"
        f"<td>+{word['rate_change_pp']:.2f}</td><td>"
        + "<br>".join(link(item["url"], item["title"]) for item in word["examples"][:2])
        + "</td></tr>"
        for word in report["trending_words"]
    )
    word_table = (
        "<div class='scroll' tabindex='0' role='region' aria-label='Trending terms table'>"
        "<table><thead><tr><th scope='col'>Term</th><th scope='col'>Latest</th><th scope='col'>Prior</th>"
        "<th scope='col'>Change (pp)</th><th scope='col'>Sources</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></div>"
    ) if rows else "<p>No rising terms met the threshold. Both periods need headline data.</p>"
    cards = []
    for topic in report["topics"]:
        evidence = "".join(
            f"<li>{tag(item['title'])} — {', '.join(link(entry['url'], entry['source']) for entry in item['links'])}</li>"
            for item in topic["evidence"]
        )
        cards.append(
            f"<article><h3>{tag(topic['label'])}</h3><p>{topic['size']} headlines · "
            f"{len(topic['sources'])} publisher domains</p>"
            f"<p>{tag(', '.join(topic['keywords']))}</p>"
            f"<details><summary>View evidence</summary><ul>{evidence}</ul></details></article>"
        )
    weekly = report.get("weekly_topic")
    if weekly:
        evidence = "".join(
            f"<li>{tag(item['title'])} ? {', '.join(link(entry['url'], entry['source']) for entry in item['links'])}</li>"
            for item in weekly["evidence"]
        )
        weekly_html = f"<article><h3>{tag(weekly['title'])}</h3><p>{tag(weekly['summary'])}</p><ul>{evidence}</ul></article>"
    else:
        weekly_html = "<p>No topic had enough related headlines for a weekly briefing.</p>"
    coverage = []
    for provider in report["coverage"]:
        note = (f"{provider['current']} latest, {provider['previous']} prior"
                if provider["included"] else "Excluded: " + "; ".join(provider["errors"]))
        if provider["included"] and not provider.get("comparison", True):
            note += " ? topic evidence only; limited feed history"
        elif provider["capped"]:
            note += " · result cap reached"
        coverage.append(f"<li><strong>{tag(provider['source'])}</strong> — {tag(note)}</li>")
    topics_html = "".join(cards) or "<p>No headline clusters met the threshold.</p>"
    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Weekly Trend Radar</title><style>{CSS}</style></head>
<body><header><h1>Weekly Trend Radar</h1>
<p>English-language AI headlines and technology community discussions.</p>
<p>Latest window starts {day(report['current_start'])}. Prior window starts {day(report['previous_start'])}.
Report generated {tag(report['generated_at'])} (UTC).</p></header>
<main><section aria-labelledby="weekly-topic"><h2 id="weekly-topic">Weekly topic</h2>{weekly_html}</section>
<section aria-labelledby="words"><h2 id="words">Rising terms</h2>
<p>Mentions per unique headline, compared across two seven-day windows. pp means percentage points.</p>
{word_table}</section>
<section aria-labelledby="topics"><h2 id="topics">Topics</h2>{topics_html}</section>
<section aria-labelledby="coverage"><h2 id="coverage">Source coverage</h2>
<p>{report['current_count']} unique headlines in the latest window · {report['previous_count']} in the prior window.</p>
<ul>{''.join(coverage)}</ul><p>These figures describe the collected sample.</p></section></main></body></html>
"""


def atomic_write(path, content):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as output:
        output.write(content)
        temporary_path = Path(output.name)
    temporary_path.replace(path)


def save(report, directory):
    directory.mkdir(parents=True, exist_ok=True)
    atomic_write(directory / "index.html", render(report))
    atomic_write(directory / "report.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n")

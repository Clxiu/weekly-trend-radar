"""Compare headline vocabulary across weeks and group related titles."""
import math
import re
from collections import Counter, defaultdict
from datetime import timedelta
from hashlib import sha256
from urllib.parse import urlsplit

STOP = frozenset("""
a an and are as at be been being but by can could did do does for from had has have how in into is it its
may more most new news of on one or our out over says said should than that the their them then there these
they this those to up us use using was we were what when where which who will with would you your
ai artificial intelligence model models large language generative technology tech latest
""".split())
TOKEN = re.compile(r"[a-z][a-z0-9-]{1,23}", re.IGNORECASE)


def features(title, excluded=STOP):
    words = [part.lower().strip("-") for part in TOKEN.findall(title)]
    return ({word for word in words if word and word not in excluded}
            | {f"{left} {right}" for left, right in zip(words, words[1:])
               if left not in excluded and right not in excluded and left and right})


def deduplicate(stories):
    """Collapse URL aliases and exact headline copies, preserving community links and publishers."""
    groups = []
    indexed = {}
    for story in sorted(stories, key=lambda item: item.date):
        keys = (("url", story.url), ("title", " ".join(TOKEN.findall(story.title.lower()))))
        matches = {indexed[key] for key in keys if key in indexed}
        if matches:
            destination = min(matches)
        else:
            destination = len(groups)
            groups.append({"story": story, "publishers": set(), "links": set(), "keys": set()})
        group = groups[destination]
        for match in matches - {destination}:
            other = groups[match]
            group["publishers"].update(other["publishers"])
            group["links"].update(other["links"])
            group["keys"].update(other["keys"])
            groups[match] = None
        group["keys"].update(keys)
        group["publishers"].add(urlsplit(story.url).hostname.removeprefix("www."))
        group["links"].add((story.url, story.source))
        if story.discussion:
            group["links"].add((story.discussion, "Hacker News discussion"))
        for key in group["keys"]:
            indexed[key] = destination
    return [group for group in groups if group is not None]


def counts(sets):
    count = Counter()
    for terms in sets:
        count.update(terms)
    return count


def trending_terms(current, previous):
    if not current or not previous:
        return []
    latest, prior = counts(current), counts(previous)
    words = []
    for term, hits in latest.items():
        previous_hits = prior[term]
        now_rate = hits / len(current)
        old_rate = previous_hits / len(previous)
        if hits >= 2 and now_rate > old_rate:
            words.append({"term": term, "current": hits, "previous": previous_hits,
                          "rate_change_pp": round(100 * (now_rate - old_rate), 2),
                          "score": round((now_rate - old_rate) * math.log1p(hits), 6)})
    return sorted(words, key=lambda row: (-row["score"], -row["current"], row["term"]))[:20]


def dot(left, right):
    return sum(weight * right.get(term, 0) for term, weight in left.items())


def topic_clusters(groups, sets):
    if not groups:
        return []
    frequency = counts(sets)
    vectors = []
    for terms in sets:
        weights = {term: (1 + math.log((len(groups) + 1) / (frequency[term] + 1)))
                   * (1.4 if " " in term else 1) for term in terms}
        norm = math.sqrt(sum(weight ** 2 for weight in weights.values())) or 1
        vectors.append({term: weight / norm for term, weight in weights.items()})
    clusters = []
    for index, vector in enumerate(vectors):
        best_score, best_cluster = 0.21, None
        for cluster in clusters:
            center, members = cluster
            center_norm = math.sqrt(sum(value ** 2 for value in center.values())) or 1
            score = dot(vector, center) / center_norm
            if score >= best_score:
                best_score, best_cluster = score, cluster
        if best_cluster is None:
            best_cluster = [defaultdict(float), []]
            clusters.append(best_cluster)
        center, members = best_cluster
        members.append(index)
        for term, weight in vector.items():
            center[term] += weight

    topics = []
    for center, members in clusters:
        if len(members) < 2:
            continue
        representative = max(members, key=lambda index: dot(vectors[index], center))
        common = counts(sets[index] for index in members)
        keywords = sorted((term for term in common if common[term] >= 2),
                          key=lambda term: (-common[term], -int(" " in term), -center[term], term))[:6]
        publishers = sorted(set().union(*(groups[index]["publishers"] for index in members)))
        evidence = sorted(members, key=lambda index: (-dot(vectors[index], center), index))[:6]
        items = []
        for index in evidence:
            group = groups[index]
            story = group["story"]
            items.append({"title": story.title, "date": story.date.isoformat(),
                          "links": [{"url": link, "source": provider} for link, provider in sorted(group["links"])[:6]]})
        anchor = groups[representative]["story"]
        dates = [groups[index]["story"].date for index in members]
        topic_id = sha256(anchor.url.encode("utf-8")).hexdigest()[:16]
        topics.append({"id": topic_id, "label": anchor.title, "size": len(members),
                       "first_seen": min(dates).isoformat(), "last_seen": max(dates).isoformat(),
                       "sources": publishers, "keywords": keywords, "evidence": items})
    return sorted(topics, key=lambda topic: (-len(topic["sources"]), -topic["size"], topic["label"]))[:10]


def weekly_brief(topics):
    if not topics:
        return None
    topic = topics[0]
    publishers = len(topic["sources"])
    keywords = ", ".join(topic["keywords"][:3])
    summary = (
        f"This topic ranked first in the seven-day sample, with {topic['size']} distinct headlines "
        f"across {publishers} publisher {'domain' if publishers == 1 else 'domains'}. "
        f"Coverage in the cluster ran from {topic['first_seen'][:10]} to {topic['last_seen'][:10]} UTC."
    )
    if keywords:
        summary += f" The headlines most often shared these terms: {keywords}."
    # Select evidence from distinct outlets before using another item from the same outlet.
    selected, deferred, domains = [], [], set()
    for item in topic["evidence"]:
        domain = urlsplit(item["links"][0]["url"]).hostname
        if domain in domains:
            deferred.append(item)
        else:
            domains.add(domain)
            selected.append(item)
    return {"topic_id": topic["id"], "title": topic["label"], "summary": summary,
            "headline_count": topic["size"], "publisher_count": publishers,
            "evidence": (selected + deferred)[:3]}


def analyse(stories, coverage, end):
    middle = end - timedelta(days=7)
    start = end - timedelta(days=14)
    samples = [story for story in stories if start <= story.date < end]
    context_only = {item["source"] for item in coverage if not item.get("comparison", True)}
    groups = deduplicate(story for story in samples if story.source not in context_only)
    current = [group for group in groups if group["story"].date >= middle]
    previous = [group for group in groups if group["story"].date < middle]
    current_terms = [features(group["story"].title) for group in current]
    previous_terms = [features(group["story"].title) for group in previous]
    words = trending_terms(current_terms, previous_terms)
    all_current_counts = counts(features(group["story"].title, frozenset()) for group in current)
    for word in words:
        word["examples"] = [{"title": group["story"].title, "url": group["story"].url}
                            for group, terms in zip(current, current_terms)
                            if word["term"] in terms][:4]
    topic_groups = deduplicate(story for story in samples if story.date >= middle)
    topics = topic_clusters(topic_groups, [features(group["story"].title) for group in topic_groups])
    return {"schema_version": 2, "generated_at": end.isoformat(), "current_start": middle.isoformat(),
            "previous_start": start.isoformat(), "current_count": len(current), "previous_count": len(previous),
            "coverage": coverage, "term_counts": all_current_counts, "trending_words": words, "topics": topics, "weekly_topic": weekly_brief(topics)}

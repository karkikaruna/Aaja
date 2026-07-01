import re
import time
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field

import feedparser

from config import FEEDS, LOOKBACK_HOURS


@dataclass
class Article:
    title: str
    link: str
    source: str
    category: str
    published: datetime
    summary: str = ""

    def normalized_title(self) -> str:
        # Strip punctuation/casing/source suffixes (e.g. "- BBC News") so
        # near-duplicate headlines from different outlets can be matched.
        t = re.sub(r"\s*-\s*[A-Za-z .]+$", "", self.title)
        t = re.sub(r"[^a-z0-9 ]", "", t.lower())
        return re.sub(r"\s+", " ", t).strip()


def _parse_entry_time(entry) -> datetime:
    for field_name in ("published_parsed", "updated_parsed"):
        val = getattr(entry, field_name, None)
        if val:
            return datetime.fromtimestamp(time.mktime(val), tz=timezone.utc)
    return datetime.now(timezone.utc)


def fetch_feed(source_name: str, url: str, category: str) -> list[Article]:
    articles = []
    try:
        parsed = feedparser.parse(url)
    except Exception as e:
        print(f"  [warn] failed to fetch {source_name}: {e}")
        return articles

    for entry in parsed.entries:
        title = getattr(entry, "title", "").strip()
        link = getattr(entry, "link", "").strip()
        if not title or not link:
            continue
        summary = getattr(entry, "summary", "") or ""
        summary = re.sub(r"<[^>]+>", "", summary).strip()  # strip HTML tags

        articles.append(
            Article(
                title=title,
                link=link,
                source=source_name,
                category=category,
                published=_parse_entry_time(entry),
                summary=summary[:400],
            )
        )
    return articles


def fetch_all() -> list[Article]:
    all_articles: list[Article] = []
    cutoff = datetime.now(timezone.utc) - timedelta(hours=LOOKBACK_HOURS)

    for category, sources in FEEDS.items():
        for source_name, url in sources:
            print(f"Fetching {source_name} ({category})...")
            fetched = fetch_feed(source_name, url, category)
            fresh = [a for a in fetched if a.published >= cutoff]
            all_articles.extend(fresh)

    return _dedupe(all_articles)


def _dedupe(articles: list[Article]) -> list[Article]:
    seen: dict[str, Article] = {}
    for a in articles:
        key = a.normalized_title()
        # Keep the first (or the one with a longer summary) per unique headline
        if key not in seen or len(a.summary) > len(seen[key].summary):
            seen[key] = a
    return list(seen.values())


if __name__ == "__main__":
    arts = fetch_all()
    print(f"\nFetched {len(arts)} unique articles in the last {LOOKBACK_HOURS}h")
    for a in arts[:10]:
        print(f"- [{a.category}] {a.title} ({a.source})")

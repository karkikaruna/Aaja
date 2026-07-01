import os
import json
import re

from fetcher import Article
from config import CLAUDE_MODEL, TOP_STORY_COUNT


def _build_prompt(articles: list[Article]) -> str:
   
    lines = []
    for i, a in enumerate(articles):
        lines.append(f"{i}. [{a.category}] {a.title} — {a.source}\n   {a.summary}")
    listing = "\n".join(lines)

    return f"""You are a news editor building a daily global highlights digest.

Below is a numbered list of headlines scraped from multiple outlets in the
last 24 hours. Many are duplicates of the same underlying story from
different sources.

Task:
1. Identify the {TOP_STORY_COUNT} most globally significant, distinct stories
   (merge duplicates covering the same event into one entry).
2. For each, write a neutral, factual 1-2 sentence highlight in your own
   words (do not copy headline text verbatim).
3. Order by global importance, most important first.
4. Assign a category from: world, business, technology, science, other.

Return ONLY valid JSON, no markdown fences, no preamble, in this exact shape:
[
  {{"title": "short original title", "highlight": "1-2 sentence summary", "category": "world", "source_indices": [0, 4]}},
  ...
]

Headlines:
{listing}
"""


def summarize_with_claude(articles: list[Article]) -> list[dict]:
    from anthropic import Anthropic

    client = Anthropic()  # reads ANTHROPIC_API_KEY from env
    prompt = _build_prompt(articles)

    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )

    text = "".join(block.text for block in response.content if block.type == "text")
    text = re.sub(r"^```json|```$", "", text.strip(), flags=re.MULTILINE).strip()

    stories = json.loads(text)

    for story in stories:
        links = []
        for idx in story.get("source_indices", []):
            if 0 <= idx < len(articles):
                links.append({"source": articles[idx].source, "link": articles[idx].link})
        story["sources"] = links
        story.pop("source_indices", None)

    return stories


def summarize_fallback(articles: list[Article]) -> list[dict]:
    """No-AI fallback: just the most recent articles, one per unique title."""
    ranked = sorted(articles, key=lambda a: a.published, reverse=True)[:TOP_STORY_COUNT]
    return [
        {
            "title": a.title,
            "highlight": a.summary or "(no summary available)",
            "category": a.category,
            "sources": [{"source": a.source, "link": a.link}],
        }
        for a in ranked
    ]


def summarize(articles: list[Article]) -> list[dict]:
    if not articles:
        return []
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            return summarize_with_claude(articles)
        except Exception as e:
            print(f"[warn] Claude summarization failed ({e}); falling back to plain listing.")
            return summarize_fallback(articles)
    else:
        print("[info] ANTHROPIC_API_KEY not set — using plain listing instead of AI ranking.")
        return summarize_fallback(articles)

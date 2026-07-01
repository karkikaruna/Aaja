import os
from datetime import date

from dotenv import load_dotenv

from fetcher import fetch_all
from summarizer import summarize
from config import OUTPUT_DIR
from db import save_digest
from notifier import send_email

load_dotenv()

CATEGORY_EMOJI = {
    "world": "🌍",
    "business": "💼",
    "technology": "💻",
    "science": "🔬",
    "other": "📰",
}


def render_markdown(stories: list[dict]) -> str:
    today = date.today().strftime("%B %d, %Y")
    lines = [f"# Daily Global News Digest — {today}\n"]

    if not stories:
        lines.append("_No stories found for this period._")
        return "\n".join(lines)

    for i, story in enumerate(stories, start=1):
        emoji = CATEGORY_EMOJI.get(story.get("category", "other"), "📰")
        lines.append(f"## {i}. {emoji} {story['title']}")
        lines.append(f"{story['highlight']}\n")
        if story.get("sources"):
            src_links = ", ".join(f"[{s['source']}]({s['link']})" for s in story["sources"])
            lines.append(f"*Sources: {src_links}*\n")

    return "\n".join(lines)


def main():
    print("=== Building daily news digest ===\n")

    articles = fetch_all()
    print(f"\nTotal unique articles collected: {len(articles)}")

    print("\nRanking and summarizing with Claude...")
    stories = summarize(articles)

    markdown = render_markdown(stories)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filename = f"{OUTPUT_DIR}/digest_{date.today().isoformat()}.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(markdown)

    print(f"\nDigest saved to {filename}\n")
    print(markdown)

    date_iso = date.today().isoformat()
    date_label = date.today().strftime("%B %d, %Y")

    print("\nSaving to MongoDB...")
    save_digest(date_iso, stories, article_count=len(articles))

    print("Sending email notification...")
    send_email(stories, date_label)


if __name__ == "__main__":
    main()

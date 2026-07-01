"""
db.py
Persists each day's digest to MongoDB so you keep a searchable history
instead of only having the local Markdown file.

Uses a free MongoDB Atlas cluster — same setup you already used for the
job board project. Connection string comes from MONGODB_URI in .env.

Each document looks like:
{
    "date": "2026-07-01",          # unique per day
    "generated_at": <datetime>,
    "stories": [ {title, highlight, category, sources}, ... ],
    "article_count": 42            # how many raw articles were fetched that day
}
"""

import os
from datetime import datetime, timezone

from pymongo import MongoClient
from pymongo.errors import PyMongoError

from config import DB_NAME, COLLECTION_NAME

_client = None


def _get_collection():
    global _client
    uri = os.environ.get("MONGODB_URI")
    if not uri:
        raise RuntimeError("MONGODB_URI is not set in your .env file")

    if _client is None:
        _client = MongoClient(uri)

    db = _client[DB_NAME]
    collection = db[COLLECTION_NAME]
    # Ensure one document per date — re-running on the same day overwrites it
    collection.create_index("date", unique=True)
    return collection


def save_digest(date_str: str, stories: list[dict], article_count: int) -> bool:
    """Upserts today's digest into MongoDB. Returns True on success."""
    try:
        collection = _get_collection()
        collection.update_one(
            {"date": date_str},
            {
                "$set": {
                    "date": date_str,
                    "generated_at": datetime.now(timezone.utc),
                    "stories": stories,
                    "article_count": article_count,
                }
            },
            upsert=True,
        )
        return True
    except (PyMongoError, RuntimeError) as e:
        print(f"[warn] Failed to save digest to MongoDB: {e}")
        return False


def get_digest(date_str: str) -> dict | None:
    """Fetch a single day's digest, e.g. get_digest('2026-07-01')."""
    collection = _get_collection()
    return collection.find_one({"date": date_str}, {"_id": 0})


def get_recent(limit: int = 7) -> list[dict]:
    """Fetch the most recent N digests, newest first."""
    collection = _get_collection()
    return list(
        collection.find({}, {"_id": 0}).sort("date", -1).limit(limit)
    )


if __name__ == "__main__":
    # Quick manual check: python db.py
    recent = get_recent(5)
    print(f"Found {len(recent)} stored digest(s):")
    for d in recent:
        print(f"- {d['date']}: {len(d['stories'])} stories, {d['article_count']} articles fetched")

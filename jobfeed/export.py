"""Build the static feed the web page reads: python -m jobfeed.export

The cleaning rules live only in feed.py; the page just filters this file.
"""
import json
import sys
from pathlib import Path

from jobfeed.feed import DATA_PATH, canonical_url, load, search

OUT_PATH = DATA_PATH.parent.parent / "web" / "feed.json"
FIELDS = ("id", "title", "company", "city", "experience", "posted_on", "url")


def build(jobs):
    """Fresher feed, newest first, with only the fields the page needs."""
    return [dict({k: j.get(k) for k in FIELDS}, url=canonical_url(j.get("url"))) for j in search(jobs)]


def main(out=OUT_PATH):
    feed = build(load())
    Path(out).write_text(json.dumps(feed, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(feed)} jobs to {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])

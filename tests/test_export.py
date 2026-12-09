import json

from jobfeed.export import OUT_PATH, build
from jobfeed.feed import load


def test_web_feed_is_up_to_date():
    """web/feed.json is committed for static hosting; regenerate with: python -m jobfeed.export"""
    assert json.loads(OUT_PATH.read_text(encoding="utf-8")) == build(load())


def test_web_feed_has_clean_links():
    assert not any("utm_" in j["url"] for j in build(load()))

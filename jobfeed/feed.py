"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import re
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"

# Keys are lowercase; lookups lowercase the input first.
CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}

# Query params that only identify where a click came from, never which post it is.
TRACKING_PARAMS = {"fbclid", "gclid", "ref", "ref_src"}


def load(path=DATA_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _clean_text(s):
    """Trim and collapse internal whitespace; None becomes ''."""
    return " ".join((s or "").split())


def normalize_city(city):
    c = _clean_text(city)
    return CITY_ALIASES.get(c.lower(), c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = (experience or "").lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience"))
    return y is not None and y <= 1


def canonical_url(url):
    """URL with tracking params, fragment and trailing slash removed, so reposts compare equal."""
    parts = urlsplit(_clean_text(url))
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), urlencode(query), ""))


def _dedupe_key(job):
    return (
        _clean_text(job.get("company")).lower(),
        _clean_text(job.get("title")).lower(),
        normalize_city(job.get("city")).lower(),
        canonical_url(job.get("url")),
    )


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city, and the same link).

    Case, whitespace, city aliases and tracking params are ignored. The link is part of the
    key because different posts often share company + title + city (e.g. a fresher and a
    senior opening); keying on those alone threw real posts away. Keeps the first copy.
    """
    seen, out = set(), []
    for j in jobs:
        k = _dedupe_key(j)
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out


def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs) if is_fresher(j)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Deduped jobs with normalized cities, filtered, newest first.

    city: matched after normalization, so 'bangalore' finds Bengaluru posts.
    role_contains: case-insensitive substring of the title.
    Empty or blank filters are ignored.
    """
    want_city = normalize_city(city).lower() if _clean_text(city) else None
    want_role = _clean_text(role_contains).lower() or None

    results = []
    for j in dedupe(jobs):
        if fresher_only and not is_fresher(j):
            continue
        job = dict(j, city=normalize_city(j.get("city")))
        if want_city and job["city"].lower() != want_city:
            continue
        if want_role and want_role not in _clean_text(job.get("title")).lower():
            continue
        results.append(job)
    # ISO dates sort lexically; the sort is stable, so ties keep feed order.
    return sorted(results, key=lambda j: j.get("posted_on") or "", reverse=True)

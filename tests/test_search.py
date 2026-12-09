from jobfeed.feed import canonical_url, dedupe, fresher_feed, is_fresher, load, min_years, normalize_city, search


def job(id, title="Data Analyst", company="Acme Labs", city="Pune", experience="Fresher", posted_on="2026-11-10", url=None):
    return {"id": id, "title": title, "company": company, "city": city, "experience": experience,
            "posted_on": posted_on, "url": url or f"https://jobs.example.com/{id}"}


def test_normalize_city_handles_aliases_case_and_whitespace():
    assert normalize_city("  GURGAON ") == "Gurugram"
    assert normalize_city("navi  mumbai") == "Mumbai"
    assert normalize_city("new delhi") == "New Delhi"
    assert normalize_city(None) == ""


def test_min_years_edge_cases():
    assert min_years("Freshers welcome") == 0
    assert min_years("0 to 1 year") == 0
    assert min_years("2+ years") == 2
    assert min_years("") is None
    assert min_years(None) is None
    assert not is_fresher({"experience": "not specified"})


def test_canonical_url_strips_only_tracking():
    assert canonical_url("HTTPS://Jobs.Example.com/1/?utm_source=feed&utm_medium=x#top") == "https://jobs.example.com/1"
    assert canonical_url("https://x/1?id=7&gclid=abc") == "https://x/1?id=7"


def test_dedupe_keeps_distinct_posts_that_share_company_title_city():
    senior = job("A", experience="5+ years", url="https://x/1")
    fresher = job("B", experience="Fresher", url="https://x/2")
    assert len(dedupe([senior, fresher])) == 2
    # The fresher post must not be swallowed by the earlier senior one.
    assert [j["id"] for j in fresher_feed([senior, fresher])] == ["B"]


def test_search_filters_sorts_and_normalizes():
    jobs = [
        job("1", city="bangalore", posted_on="2026-11-01"),
        job("2", city="Bengaluru", posted_on="2026-11-20", title="Senior Data Analyst", experience="0-2 yrs"),
        job("3", city="Pune", posted_on="2026-11-25"),
        job("4", city="Bengaluru", posted_on="2026-11-30", experience="3-5 years"),
        job("5", city="Bengaluru", posted_on="2026-11-15", title="Frontend Developer"),
    ]
    got = search(jobs, city="BANGALORE", role_contains="analyst")
    assert [j["id"] for j in got] == ["2", "1"]
    assert all(j["city"] == "Bengaluru" for j in got)
    assert [j["id"] for j in search(jobs, city="Bengaluru", role_contains="analyst", fresher_only=False)] == ["4", "2", "1"]


def test_search_blank_filters_mean_no_filter_and_dupes_are_removed():
    jobs = [job("1"), job("1b", title="DATA ANALYST", url="https://jobs.example.com/1?utm_source=feed")]
    assert len(search(jobs, city="", role_contains="  ")) == 1


def test_real_dataset():
    jobs = load()
    feed = search(jobs)
    assert len(dedupe(jobs)) == 300  # J301-J325 are reposts of earlier posts
    assert len(feed) == len(fresher_feed(jobs)) == 206
    assert [j["posted_on"] for j in feed] == sorted((j["posted_on"] for j in feed), reverse=True)
    assert all(is_fresher(j) for j in feed)

# job-feed-starter (practice repo for a hiring task)

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed.
Run the tests: `pip install pytest && pytest -q`. See `ISSUE.md` for the task and `NOTES.md` for what changed.

## Web page (`web/`)

A static, mobile-first page with a city filter and a search box. It reads `web/feed.json`, which the Python pipeline generates:

```sh
python -m jobfeed.export            # rebuild web/feed.json after changing data or rules
python -m http.server 8000 -d web   # preview at http://localhost:8000
```

Filters live in the URL (`?city=Pune&q=analyst`), so a filtered view can be shared. To deploy, publish the `web/` folder to any static host.

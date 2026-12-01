"""Finnhub news source for gold_news_bot (reuses its filters and ntfy sender)."""
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta, timezone

import gold_news_bot as g

KEY = os.environ.get("FINNHUB_API_KEY", "").strip()
g.SEEN_FILE = os.environ.get("SEEN_FILE", "finnhub_seen.json")


def get(cat):
    url = f"https://finnhub.io/api/v1/news?category={cat}&token={KEY}"
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r)


def main():
    if not KEY:
        print("no FINNHUB_API_KEY, skipped")
        return
    first = not os.path.exists(g.SEEN_FILE)
    seen = g.load_seen()
    now = time.time()
    found = []
    for cat in ("general", "forex"):
        try:
            items = get(cat)
        except Exception as e:
            print("finnhub error:", type(e).__name__)
            continue
        for it in items:
            title = (it.get("headline") or "").strip()
            if not title or g.SKIP.search(title):
                continue
            if not g.MUST_FOR_GENERAL.search(title):
                continue
            c = g.classify(title)
            ts = it.get("datetime") or 0
            if not c or now - ts > g.MAX_AGE_MIN * 60:
                continue
            k = g.norm_key(title)
            if k in seen:
                continue
            seen[k] = now
            found.append((c, title, it.get("url") or "https://finnhub.io", ts, it.get("source") or "Finnhub"))
    if first:
        print("first run: remembered", len(found), "items, nothing sent")
        found = []
    found.sort(key=lambda x: (-x[0][2], -x[3]))
    tz = timezone(timedelta(hours=7))
    for (cname, emoji, prio), title, link, ts, src in found[: g.MAX_PER_RUN]:
        t = datetime.fromtimestamp(ts, tz).strftime("%H:%M")
        g.send(f"{emoji} {cname}", f"{title}\n{t} | {src} (Finnhub)", prio,
               "warning" if prio >= 5 else "newspaper", link)
        print("sent:", cname, "|", title)
    g.save_seen(seen)
    print("done:", len(found), "new")


if __name__ == "__main__":
    main()

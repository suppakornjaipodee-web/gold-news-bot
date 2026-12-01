"""Write recent gold-relevant Finnhub headlines to news_latest.json (read by Claude)."""
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta, timezone

import gold_news_bot as g

KEY = os.environ.get("FINNHUB_API_KEY", "").strip()
WINDOW_MIN = 240


def get(cat):
    url = f"https://finnhub.io/api/v1/news?category={cat}&token={KEY}"
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r)


def main():
    if not KEY:
        print("no key")
        return
    tz = timezone(timedelta(hours=7))
    now = time.time()
    out, seen = [], set()
    for cat in ("general", "forex"):
        try:
            items = get(cat)
        except Exception as e:
            print("error:", type(e).__name__)
            continue
        for it in items:
            title = (it.get("headline") or "").strip()
            ts = it.get("datetime") or 0
            if not title or now - ts > WINDOW_MIN * 60 or g.SKIP.search(title):
                continue
            c = g.classify(title)
            if not c or not g.MUST_FOR_GENERAL.search(title):
                continue
            k = g.norm_key(title)
            if k in seen:
                continue
            seen.add(k)
            out.append({"time_bkk": datetime.fromtimestamp(ts, tz).strftime("%Y-%m-%d %H:%M"),
                        "ts": ts, "category": c[0], "priority": c[2], "title": title,
                        "source": it.get("source") or "", "url": it.get("url") or ""})
    out.sort(key=lambda x: -x["ts"])
    doc = {"items": out[:30]}
    old = None
    if os.path.exists("news_latest.json"):
        old = json.load(open("news_latest.json", encoding="utf-8"))
    if (old or {}).get("items") != doc["items"]:
        doc["updated_bkk"] = datetime.now(tz).strftime("%Y-%m-%d %H:%M")
        json.dump(doc, open("news_latest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("updated", len(out))
    else:
        print("no change")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""rss-reader: read RSS/Atom feeds without account or key.
By tvppscom - free online toolbox: www.tvpps.com
Standard library only, read-only. Supports gzip, multiple feeds, dedupe,
date sorting when dates parse, and --new with an explicit state file.
Usage: rssread.py <feed-url> [more...] [--count N] [--new] [--state PATH] [--json]
"""
import argparse, gzip, html, json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

UA = "rss-reader/1.2 (personal read-only tool)"

def local(tag): return tag.split("}")[-1]

def child_text(el, *names):
    for child in list(el):
        if local(child.tag) in names and child.text and child.text.strip():
            return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", child.text))).strip()
    return ""

def entry_link(el):
    link = child_text(el, "link")
    if link: return link
    for child in list(el):
        if local(child.tag) == "link" and child.get("href"):
            return child.get("href")
    return child_text(el, "guid", "id")

def parse_date(value):
    if not value: return None
    try:
        dt = parsedate_to_datetime(value)
    except Exception:
        try: dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except Exception: return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt

def parse_feed(xml_bytes, feed_url=""):
    root = ET.fromstring(xml_bytes)
    out = []
    for e in root.iter():
        if local(e.tag) not in ("item", "entry"): continue
        date = child_text(e, "pubDate", "published", "updated", "date")
        out.append({
            "title": child_text(e, "title"), "link": entry_link(e), "date": date,
            "summary": child_text(e, "description", "summary", "content")[:300],
            "feed": feed_url, "_dt": parse_date(date),
        })
    return out

def fetch(feed):
    req = urllib.request.Request(feed, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read(5000000)
        if r.headers.get("Content-Encoding") == "gzip": raw = gzip.decompress(raw)
    return raw

def default_state():
    p = Path.home()/".local/state/rss-reader/seen.json"
    return p

def load_seen(path):
    try: return set(json.loads(path.read_text(encoding="utf-8")))
    except Exception: return set()

def save_seen(path, seen):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(sorted(seen), ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)

def main(argv=None):
    p = argparse.ArgumentParser(description="Read RSS/Atom feeds; deduped and newest first when dates parse.")
    p.add_argument("feeds", nargs="+")
    p.add_argument("--count", type=int, default=10)
    p.add_argument("--new", action="store_true", help="only items not in the seen-state file")
    p.add_argument("--state", help="seen-state JSON path for --new")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    count = max(1, min(100, args.count))
    state_path = Path(args.state).expanduser() if args.state else default_state()
    seen = load_seen(state_path) if args.new else set()
    items, errors = [], []
    for feed in args.feeds:
        try: items.extend(parse_feed(fetch(feed), feed))
        except Exception as e: errors.append({"feed": feed, "error": str(e)})
    deduped, keys = [], set()
    for item in items:
        key = item["link"] or (item["title"] + item["date"])
        if key in keys: continue
        keys.add(key); deduped.append(item)
    deduped.sort(key=lambda x: x["_dt"] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    if args.new:
        deduped = [x for x in deduped if (x["link"] or x["title"]) not in seen]
    out = deduped[:count]
    if args.new:
        for x in out: seen.add(x["link"] or x["title"])
        save_seen(state_path, seen)
    for x in out: x.pop("_dt", None)
    if args.json:
        print(json.dumps({"items": out, "errors": errors}, ensure_ascii=False, indent=2))
    else:
        for i, x in enumerate(out, 1):
            print(f"{i}. {x['title']}\n   {x['date']}  {x['link']}")
            if x["summary"]: print(f"   {x['summary']}")
        for e in errors: print(f"error {e['feed']}: {e['error']}", file=sys.stderr)
        if not out and not errors: print("no new items" if args.new else "no items")
    return 1 if errors and not out else 0

if __name__ == "__main__":
    raise SystemExit(main())

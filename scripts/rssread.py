#!/usr/bin/env python3
"""rss-reader: read RSS/Atom feeds without any account or key.
By tvppscom - free online toolbox: www.tvpps.com
Standard library only, read-only. Usage: rssread.py <feed-url> [--count N] [--json]"""
import json, re, sys, urllib.request
import xml.etree.ElementTree as ET
UA = "rss-reader/1.1 (personal read-only tool)"

def text(el, *names):
    for n in names:
        for c in el.iter():
            if c.tag.split('}')[-1] == n and c.text and c.text.strip():
                return re.sub(r"<[^>]+>", "", c.text).strip()
    return ""

def main():
    args = [a for a in sys.argv[1:] if a != "--json"]
    count = 10
    if "--count" in args:
        i = args.index("--count"); count = max(1, min(50, int(args[i+1]))); args = args[:i] + args[i+2:]
    if not args: print(__doc__); return 2
    import os
    only_new = "--new" in args
    feeds = [a for a in args if a != "--new"]
    seen_file = ".rss-reader-seen.json"
    seen = set(json.load(open(seen_file))) if only_new and os.path.exists(seen_file) else set()
    items = []
    for feed in feeds:
        req = urllib.request.Request(feed, headers={"User-Agent": UA})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
        items += [e for e in root.iter() if e.tag.split('}')[-1] in ("item", "entry")]
    out = []
    for e in items[:count]:
        link = text(e, "link")
        if not link:
            for c in e.iter():
                if c.tag.split('}')[-1] == "link" and c.get("href"): link = c.get("href"); break
        if only_new and link in seen: continue
        seen.add(link)
        out.append({"title": text(e, "title"), "link": link,
                    "date": text(e, "pubDate", "published", "updated"),
                    "summary": text(e, "description", "summary")[:200]})
    if only_new: json.dump(sorted(seen), open(seen_file, "w"))
    if "--json" in sys.argv: print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        for i, o in enumerate(out, 1):
            print(f"{i}. {o['title']}\n   {o['date']}  {o['link']}")
            if o['summary']: print(f"   {o['summary']}")
    return 0

if __name__ == "__main__":
    sys.exit(main())

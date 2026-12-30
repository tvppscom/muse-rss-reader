#!/usr/bin/env python3
"""Offline self-check: no network, no account, no paid service."""
import importlib.util, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(name, rel):
    spec=importlib.util.spec_from_file_location(name, ROOT/rel)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
def skill_text(): return (ROOT/"SKILL.md").read_text(encoding="utf-8")
def check_frontmatter():
    text=skill_text(); assert text.startswith("---\n"), "missing frontmatter"
    assert f"name: {ROOT.name}" in text.split("---",2)[1], "name mismatch"
    assert "description:" in text.split("---",2)[1], "missing description"

def main():
    check_frontmatter(); m=load("rssread","scripts/rssread.py")
    xml=b"""<rss><channel><item><title>New</title><link>https://example.com/2</link><pubDate>Wed, 31 Dec 2026 00:00:00 GMT</pubDate><description>Two</description></item><item><title>Old</title><link>https://example.com/1</link><pubDate>Tue, 30 Dec 2026 00:00:00 GMT</pubDate></item></channel></rss>"""
    items=m.parse_feed(xml,"feed"); assert len(items)==2 and items[0]["_dt"]>items[1]["_dt"]
    print("rss-reader offline ok")
if __name__=="__main__": main()

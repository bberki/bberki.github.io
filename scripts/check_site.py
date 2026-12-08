#!/usr/bin/env python3
"""Check index.html against the portfolio spec. Use --online to also test external links."""
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECTIONS = ["hero", "projects", "demos", "more", "skills"]
FORBIDDEN = [r"\bConnect 4\b", r"\bUnity\b"]
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links = set(), []
        self.stack = []  # (tag, section id or None) for open elements
        self.counts = {}  # (section id, class) -> descendant count

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        for sec in {s for _, s in self.stack if s}:
            for cls in (a.get("class") or "").split():
                self.counts[(sec, cls)] = self.counts.get((sec, cls), 0) + 1
        if tag == "a":
            self.links.append(a)
        if tag not in VOID:
            self.stack.append((tag, a.get("id") if a.get("id") in SECTIONS else None))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break


def fetch(url):
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": "site-check/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.status
        except urllib.error.HTTPError as e:
            status = e.code
        except Exception as e:  # network error
            status = str(e)
        if method == "GET":
            return status


def main():
    online = "--online" in sys.argv[1:]
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    page = Page()
    page.feed(html)
    fails = []

    for s in SECTIONS:
        if s not in page.ids:
            fails.append(f"missing section id={s}")
    for sec, cls in (("projects", "project-card"), ("demos", "demo-card")):
        n = page.counts.get((sec, cls), 0)
        if n != 4:
            fails.append(f"expected 4 .{cls} in #{sec}, found {n}")

    for a in page.links:
        href = (a.get("href") or "").strip()
        if href in ("", "#"):
            fails.append(f"empty or '#' href on link: {a}")
        if (a.get("target") or "").lower() == "_blank" and "noopener" not in (a.get("rel") or "").lower().split():
            fails.append(f"target=_blank without rel=noopener: {href}")

    text = html
    for bad in FORBIDDEN:
        if re.search(bad, text):
            fails.append(f"forbidden string present: {bad!r}")

    if online:
        urls = sorted({a["href"].strip() for a in page.links if (a.get("href") or "").strip().startswith(("http://", "https://"))})
        for url in urls:
            status = fetch(url)
            if "linkedin.com" in url and status in (403, 429, 999):
                print(f"warn {status} (bot-blocked, not a failure) {url}")
            elif not isinstance(status, int) or status >= 400:
                fails.append(f"link failed ({status}): {url}")
            else:
                print(f"ok {status} {url}")

    if fails:
        print("FAIL:")
        for f in fails:
            print(f"  - {f}")
        sys.exit(1)
    print("OK: all checks passed")


if __name__ == "__main__":
    main()

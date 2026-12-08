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
DECOS = ["cover", "page-icon", "avatar", "handle", "termbar", "code"]
FONT_BUDGET = 150 * 1024
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links = set(), []
        self.stack = []  # (tag, section id or None) for open elements
        self.counts = {}  # (section id, class) -> descendant count
        self.elements = []  # (tag, attrs dict) for every start tag

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.elements.append((tag, a))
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


def classes(a):
    return (a.get("class") or "").split()


def check_themes(html, page, fails):
    """Theme infrastructure: data-themes, stylesheet/script wiring, hooks, CSS urls."""
    root = next((a for t, a in page.elements if t == "html"), {})
    ids = (root.get("data-themes") or "").split()
    stems = {p.stem for p in (ROOT / "themes").glob("*.css")}
    if not ids:
        fails.append("<html> lacks data-themes")
    else:
        if ids[0] != "default":
            fails.append(f"data-themes must start with 'default', got {ids[0]!r}")
        if set(ids) != stems:
            fails.append(f"data-themes {sorted(set(ids))} != themes/*.css {sorted(stems)}")

    links = [a for t, a in page.elements if t == "link"]
    if not any(a.get("id") == "theme-css" and a.get("href") == "themes/default.css" for a in links):
        fails.append('missing <link id="theme-css" href="themes/default.css">')
    if not any(a.get("href") == "css/base.css" and a.get("rel") == "stylesheet" for a in links):
        fails.append("missing stylesheet link css/base.css")
    if not any(t == "script" and a.get("src") == "js/theme.js" and "defer" in a for t, a in page.elements):
        fails.append('missing <script src="js/theme.js" defer>')

    m_link = re.search(r'<link[^>]*\bid="theme-css"[^>]*>', html)
    m_head = html.find("</head>")
    inline = [m for m in re.finditer(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S)
              if "localStorage" in m.group(1)]
    if not inline:
        fails.append("missing inline theme snippet (<script> using localStorage) in <head>")
    elif not (m_link and m_link.end() <= inline[0].start() and inline[0].end() <= m_head):
        fails.append("inline theme snippet must come after #theme-css and before </head>")

    for t, a in page.elements:
        c = classes(a)
        if "project-card" in c or "demo-card" in c:
            for attr in ("data-lang", "data-icon"):
                if not a.get(attr):
                    fails.append(f"card missing {attr}: {a.get('class')}")
        if "deco" in c and a.get("aria-hidden") != "true":
            fails.append(f'.deco without aria-hidden="true": {a.get("class")}')
    deco_classes = {cl for t, a in page.elements if "deco" in classes(a) for cl in classes(a)}
    for name in DECOS:
        if f"deco-{name}" not in deco_classes:
            fails.append(f"missing decorative slot .deco-{name}")

    sw = [a for t, a in page.elements if "theme-switcher" in classes(a)]
    if not sw:
        fails.append("missing .theme-switcher")
    elif not all("hidden" in a for a in sw):
        fails.append(".theme-switcher must have the hidden attribute in the HTML")

    for css in sorted((ROOT / "css").glob("*.css")) + sorted((ROOT / "themes").glob("*.css")):
        rel = css.relative_to(ROOT).as_posix()
        font_bytes, seen = 0, set()
        for m in re.finditer(r"url\(\s*(['\"]?)([^'\")]+)\1\s*\)", css.read_text(encoding="utf-8")):
            ref = m.group(2).strip()
            if ref.startswith("data:") or ref.startswith("#"):
                continue
            if re.match(r"^([a-z]+:)?//", ref, re.I):
                fails.append(f"{rel}: external url() not allowed: {ref}")
                continue
            target = (css.parent / ref.split("?")[0].split("#")[0]).resolve()
            if not target.is_file():
                fails.append(f"{rel}: url() points to missing file: {ref}")
            elif target.suffix.lower() == ".woff2" and target not in seen:
                seen.add(target)
                font_bytes += target.stat().st_size
        if font_bytes > FONT_BUDGET:
            fails.append(f"{rel}: fonts total {font_bytes // 1024} KB > {FONT_BUDGET // 1024} KB")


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
        elif href.startswith("#") and href[1:] not in page.ids:
            fails.append(f"in-page link to missing id: {href}")
        if (a.get("target") or "").lower() == "_blank" and "noopener" not in (a.get("rel") or "").lower().split():
            fails.append(f"target=_blank without rel=noopener: {href}")

    check_themes(html, page, fails)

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

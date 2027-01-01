# -*- coding: utf-8 -*-
"""Nav blog link, llms.txt blog section, sitemap lastmod + blog URLs, 404 page.

Blog URLs for sitemap.xml and llms.txt are auto-discovered from site/blog/*.html,
so a new article needs no manual list edit (T2952).
"""
import datetime, glob, html, os, re

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
LASTMOD = "2026-12-26"
BASE = "https://gridtile.xyz"

# 1. nav blog link on hub pages
for f in glob.glob(os.path.join(ROOT, "index*.html")):
    s = open(f, encoding="utf-8").read()
    if 'href="/blog/"' in s.split("</header>")[0]:
        continue
    old = '<a class="hide-sm" href="https://github.com/sovit79">GitHub</a>'
    new = '<a href="/blog/">Blog</a>\n        ' + old
    if old in s:
        s = s.replace(old, new, 1)
        open(f, "w", encoding="utf-8", newline="").write(s)
        print("nav+", os.path.basename(f))
    else:
        print("nav- pattern missing", os.path.basename(f))


def discover_blog():
    """Discover blog pages under site/blog/*.html.

    index.html -> https://gridtile.xyz/blog/ (weekly, 0.8)
    any other *.html -> https://gridtile.xyz/blog/<name> (monthly, 0.7)
    lastmod comes from the file mtime. Sorted newest first, then by name.
    """
    posts = []
    for f in glob.glob(os.path.join(ROOT, "blog", "*.html")):
        name = os.path.basename(f)
        mtime = os.path.getmtime(f)
        lm = datetime.date.fromtimestamp(mtime).isoformat()
        if name == "index.html":
            posts.append({
                "url": BASE + "/blog/", "cf": "weekly", "pr": "0.8",
                "lastmod": lm, "title": None, "mtime": mtime, "name": name,
            })
        else:
            body = open(f, encoding="utf-8", errors="replace").read()
            m = re.search(r"<title>(.*?)</title>", body, re.S | re.I)
            title = html.unescape(re.sub(r"\s+", " ", m.group(1)).strip()) if m else name[:-5]
            posts.append({
                "url": BASE + "/blog/" + name, "cf": "monthly", "pr": "0.7",
                "lastmod": lm, "title": title, "mtime": mtime, "name": name,
            })
    posts.sort(key=lambda p: (-p["mtime"], p["name"]))
    return posts


BLOG = discover_blog()
BLOG_URLS = {p["url"] for p in BLOG}

# 2. llms.txt blog section (regenerated from the same blog source, no duplicates)
lp = os.path.join(ROOT, "llms.txt")
s = open(lp, encoding="utf-8").read()
HEAD = "## Blog — guides and release notes"
INDEX_LINE = "- Index: https://gridtile.xyz/blog/ · RSS: https://gridtile.xyz/feed.xml"
m = re.search(r"^## Blog[^\n]*\n.*?(?=^## |\Z)", s, re.S | re.M)
existing_blog = {}
existing_order = []
if m:
    for line in m.group(0).splitlines():
        lm = re.match(r"^- (.*?): (https://\S+)\s*$", line)
        if lm and lm.group(2) in BLOG_URLS:
            existing_blog[lm.group(2)] = line.strip()
            existing_order.append(lm.group(2))
lines = [HEAD, INDEX_LINE]
for url in existing_order:
    lines.append(existing_blog[url])
for p in BLOG:
    if p["title"] is None or p["url"] in existing_blog:
        continue
    lines.append("- %s: %s" % (p["title"], p["url"]))
    print("llms + blog:", p["url"])
new_sec = "\n".join(lines) + "\n\n"
if m:
    s = s[:m.start()] + new_sec + s[m.end():]
else:
    s = s.replace("## Web services", new_sec + "## Web services", 1)
    print("llms+ blog section")
open(lp, "w", encoding="utf-8", newline="").write(s)
print("llms blog entries:", len(lines) - 2)

# 3. sitemap (blog URLs auto-discovered; existing blocks kept as-is)
sp = os.path.join(ROOT, "sitemap.xml")
s = open(sp, encoding="utf-8").read()
if 'xmlns:xhtml' not in s:
    s = s.replace("<urlset ", '<urlset xmlns:xhtml="http://www.w3.org/1999/xhtml" ', 1)


def add_lastmod(block):
    if "<lastmod>" in block:
        return block
    return block.replace("<changefreq>", "<lastmod>%s</lastmod><changefreq>" % LASTMOD, 1)


blocks = re.findall(r"<url>.*?</url>", s, re.S)
kept, seen = [], set()
for b in blocks:
    b = add_lastmod(b)
    locm = re.search(r"<loc>(.*?)</loc>", b)
    loc = locm.group(1) if locm else ""
    # drop blog entries whose source file no longer exists (e.g. a removed test post)
    if loc.startswith(BASE + "/blog/") and loc not in BLOG_URLS:
        print("sitemap - missing blog file:", loc)
        continue
    if loc in seen:
        print("sitemap dup dropped:", loc)
        continue
    seen.add(loc)
    kept.append(b)

for p in BLOG:
    if p["url"] in seen:
        continue
    kept.append('<url><loc>%s</loc><lastmod>%s</lastmod><changefreq>%s</changefreq><priority>%s</priority></url>'
                % (p["url"], p["lastmod"], p["cf"], p["pr"]))
    seen.add(p["url"])
    print("sitemap + blog:", p["url"])

out = ('<?xml version="1.0" encoding="UTF-8"?>\n'
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
       + "\n".join("  " + b.strip() for b in kept) + "\n</urlset>\n")
open(sp, "w", encoding="utf-8", newline="\n").write(out)
print("sitemap urls:", len(re.findall(r"<loc>", out)))

# 4. 404.html (keep ?v=4 cache-bust query on coupang-banner.js)
p404 = os.path.join(ROOT, "404.html")
open(p404, "w", encoding="utf-8", newline="\n").write("""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page not found — sovit79 apps</title>
<meta name="robots" content="noindex">
<meta name="color-scheme" content="dark">
<style>
:root{--bg:#0b0f17;--line:#232d3f;--tx:#e8eef7;--dim:#93a1b5;--acc:#4cc2ff;--acc2:#a374ff}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px;color:var(--tx);line-height:1.6;
font-family:"Segoe UI Variable Text","Pretendard","Segoe UI",system-ui,-apple-system,sans-serif;
background:radial-gradient(900px 520px at 15% -10%,rgba(76,194,255,.18),transparent 60%),radial-gradient(820px 480px at 88% 0%,rgba(163,116,255,.16),transparent 60%),linear-gradient(180deg,#0b0f17 0%,#0e1420 55%,#101827 100%)}
main{max-width:560px;text-align:center}
.code{font-size:.78rem;letter-spacing:.2em;font-weight:700;color:var(--acc);border:1px solid var(--line);border-radius:999px;padding:.4em 1em;display:inline-block;background:rgba(76,194,255,.06)}
h1{font-size:clamp(1.7rem,4.4vw,2.4rem);font-weight:780;letter-spacing:-.025em;line-height:1.15;margin:.5em 0 .3em}
p{color:var(--dim);margin:.2em 0 1.4em}
.links{display:flex;flex-wrap:wrap;gap:10px;justify-content:center}
.links a{font-size:.9rem;font-weight:600;text-decoration:none;color:var(--tx);border:1px solid var(--line);border-radius:10px;padding:.55em 1em;background:rgba(17,24,39,.7)}
.links a:hover{border-color:var(--acc);color:var(--acc)}
.links a.primary{background:var(--acc);color:#052033;border-color:var(--acc)}
.links a.primary:hover{background:#6fd0ff;color:#052033}
</style></head>
<body><main>
<span class="code">404</span>
<h1>That page is not in the grid</h1>
<p>The URL may have moved or never existed. Try the app hub, the blog, or the app pages below.</p>
<div class="links">
<a class="primary" href="/">All apps</a>
<a href="/blog/">Blog</a>
<a href="/gridtile.html">GridTile</a>
<a href="/iconnest.html">IconNest</a>
<a href="/renotify.html">ReNotif</a>
<a href="/pixsweep.html">PixSweep</a>
<a href="/vidwall.html">VidWall</a>
<a href="/taxicopilot.html">Taxi Copilot</a>
<a href="/milelog.html">MileLog</a>
<a href="/yt-llm-subtitle.html">AI Subtitle</a>
</div>
</main>
<script src="/assets/coupang-banner.js?v=4" defer></script>
</body></html>
""")
print("404 rewritten")

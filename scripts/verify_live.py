# -*- coding: utf-8 -*-
import json, re, sys, urllib.request, xml.dom.minidom as minidom

BASE = "https://gridtile.xyz"
UA = {"User-Agent": "Mozilla/5.0 (gridtile-verify)"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def check_path(p):
    st, body = get(BASE + p)
    ok = "?"
    if st == 200:
        ok = "text/html" if "<html" in body.lower() else "ok"
    return st, len(body), ok, body


urls = []
st, sm = get(BASE + "/sitemap.xml")
print("sitemap", st, len(sm))
try:
    dom = minidom.parseString(sm)
    locs = [n.firstChild.data for n in dom.getElementsByTagName("loc")]
    print("sitemap urls:", len(locs))
    urls = locs
except Exception as e:
    print("sitemap PARSE FAIL", e)

for loc in urls:
    p = loc.replace(BASE, "") or "/"
    st, n, ok, body = check_path(p)
    extra = ""
    if st == 200 and "<html" in body.lower():
        ld = re.findall(r'<script type="application/ld\+json">(.*?)</script>', body, re.S)
        bad = 0
        for x in ld:
            try:
                json.loads(x)
            except Exception:
                bad += 1
        extra = "ld=%d bad=%d" % (len(ld), bad)
    print("%-4s %7d %-52s %s" % (st, n, p, extra))

# extra pages
for p in ["/blog/", "/feed.xml", "/llms.txt", "/robots.txt", "/index.ko.html", "/index.ja.html", "/index.zh.html",
          "/index.de.html", "/index.fr.html", "/index.es.html", "/128276995af0c676e63bef49f0a23c39.txt",
          "/assets/share.js", "/nonexistent-xyz"]:
    st, n, ok, body = check_path(p)
    print("EXTRA %-4s %7d %s" % (st, n, p))

st, body = get(BASE + "/")
for k in ['id="app-search"', 'status new', 'href="/blog/"', "/feed.xml", "BreadcrumbList", '"WebSite"']:
    print("hub has", k, k in body)

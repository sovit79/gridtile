"""Insert the official 'Get it from Microsoft' badge into every landing page CTA.

Idempotent: skips files that already contain the badge link. Run after
site_i18n.py (or standalone) — patch: python scripts/site_badge.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
STORE_URL = "https://apps.microsoft.com/detail/9P6PKGV0WQ3Z"

BADGE = (
    f'<a class="btn btn-ghost" href="{STORE_URL}" aria-label="Get it from Microsoft" style="padding:8px 14px">'
    '<img src="/assets/get-it-from-ms.svg" alt="Get it from Microsoft" style="height:30px;width:auto;display:block"></a>'
)

files = ["index.html", "index.ko.html", "index.ja.html", "index.zh.html",
         "index.de.html", "index.fr.html", "index.es.html"]

for fn in files:
    p = os.path.join(SITE, fn)
    if not os.path.exists(p):
        print("missing", fn)
        continue
    s = open(p, encoding="utf-8").read()
    if "get-it-from-ms.svg" in s:
        print("skip (has badge)", fn)
        continue
    m = re.search(r'(<a class="btn btn-ghost"[^>]*>[^<]*</a>)(\s*</div>)', s)
    if not m:
        print("no CTA match", fn)
        continue
    s = s[:m.end(1)] + "\n        " + BADGE + s[m.end(1):]
    open(p, "w", encoding="utf-8").write(s)
    print("badge ->", fn)


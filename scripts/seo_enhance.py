# -*- coding: utf-8 -*-
"""Global SEO/markup pass for gridtile.xyz (idempotent)."""
import glob, json, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
SITE = "https://gridtile.xyz"
OG_LOCALE = {
    "en": "en_US", "ko": "ko_KR", "ja": "ja_JP", "zh-CN": "zh_CN", "zh": "zh_CN",
    "de": "de_DE", "fr": "fr_FR", "es": "es_ES", "ar": "ar_AR", "hi": "hi_IN",
    "id": "id_ID", "it": "it_IT", "pt": "pt_BR", "ru": "ru_RU", "th": "th_TH",
    "tr": "tr_TR", "vi": "vi_VN",
}
APPS = {
    "gridtile": "GridTile", "iconnest": "IconNest", "renotify": "ReNotif", "pixsweep": "PixSweep",
    "vidwall": "VidWall", "taxicopilot": "Taxi Copilot", "milelog": "MileLog",
    "soulprompt": "AI Gunghapso", "yt-llm-subtitle": "AI Subtitle Retranslate",
}
WS_LD = {
    "@context": "https://schema.org",
    "@graph": [
        {"@type": "WebSite", "@id": SITE + "/#website", "url": SITE + "/",
         "name": "sovit79 \u2014 Apps & tools", "inLanguage": "en",
         "publisher": {"@id": SITE + "/#person"}},
        {"@type": "Person", "@id": SITE + "/#person", "name": "sovit79",
         "url": "https://github.com/sovit79",
         "sameAs": ["https://github.com/sovit79", "https://x.com/kjin_han"]},
    ],
}
SKIP = {"404.html", "apps.html", "privacy.html", "soulprompt-privacy.html"}


def sha_key(*a):
    return "".join(a)


def breadcrumb_ld(name, url, crumbs):
    items = [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)]
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}


def process(path):
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    base = os.path.basename(path)
    s = open(path, encoding="utf-8").read()
    if base in SKIP:
        return rel, "skip"
    orig = s
    m = re.search(r'<html[^>]*lang="([^"]+)"', s)
    lang = m.group(1) if m else "en"
    og_loc = OG_LOCALE.get(lang, "en_US")

    # --- head additions, inserted right before </head> ---
    add = []
    if 'name="robots"' not in s:
        add.append('<meta name="robots" content="index,follow,max-image-preview:large">')
    if 'og:site_name' not in s:
        add.append('<meta property="og:site_name" content="sovit79">')
    if 'og:locale' not in s:
        add.append('<meta property="og:locale" content="%s">' % og_loc)
    if 'application/rss+xml' not in s:
        add.append('<link rel="alternate" type="application/rss+xml" title="sovit79 blog" href="/feed.xml">')

    def og(name):
        mm = re.search(r'<meta property="og:%s" content="([^"]*)"' % name, s)
        return mm.group(1) if mm else None

    if 'name="twitter:title"' not in s and og("title"):
        add.append('<meta name="twitter:title" content="%s">' % og("title"))
    if 'name="twitter:description"' not in s and og("description"):
        add.append('<meta name="twitter:description" content="%s">' % og("description"))
    if 'name="twitter:image"' not in s and og("image"):
        add.append('<meta name="twitter:image" content="%s">' % og("image"))
    if add:
        s = s.replace("</head>", "\n" + "\n".join(add) + "\n</head>", 1)

    # --- JSON-LD WebSite + Person ---
    if '"WebSite"' not in s:
        block = '<script type="application/ld+json">\n%s\n</script>\n</head>' % json.dumps(WS_LD, ensure_ascii=False, indent=1)
        s = s.replace("</head>", block, 1)

    # --- BreadcrumbList ---
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', s)
    if canon and '"BreadcrumbList"' not in s:
        curl = canon.group(1)
        title_m = re.search(r"<title>(.*?)</title>", s, re.S)
        title = re.sub(r"\s*[—-].*$", "", title_m.group(1)).strip() if title_m else ""
        if not title:
            title = "Home"
        if base.startswith("index"):
            crumbs = None  # hub pages: no breadcrumb
        elif rel.startswith("blog/"):
            crumbs = [("Home", SITE + "/"), ("Blog", SITE + "/blog/"), (title, curl)]
        else:
            stem = base.rsplit(".", 1)[0]
            app = None
            for k, v in APPS.items():
                if stem == k or stem.startswith(k + "."):
                    app = v
                    break
            if app:
                crumbs = [("Home", SITE + "/"), (app, curl)]
            else:
                crumbs = None
        if crumbs:
            ld = breadcrumb_ld(title, curl, crumbs)
            block = '<script type="application/ld+json">\n%s\n</script>\n</head>' % json.dumps(ld, ensure_ascii=False, indent=1)
            s = s.replace("</head>", block, 1)

    # --- footer blog link ---
    fm = re.search(r"<footer.*?</footer>", s, re.S)
    if fm and '/blog/' not in fm.group(0):
        f = fm.group(0)
        nf = f
        if '<a href="/">All apps</a>' in f:
            nf = f.replace('<a href="/">All apps</a>', '<a href="/">All apps</a> \u00b7 <a href="/blog/">Blog</a>', 1)
        else:
            nf = re.sub(r"(<span>\u00a9[^<]*</span>)", r'\1\n    <a href="/blog/">Blog</a>', f, count=1)
        if nf != f:
            s = s.replace(f, nf, 1)

    # --- share bar on app + blog pages ---
    is_blog = rel.startswith("blog/")
    is_app = (not is_blog) and any(base == k + ".html" or base.startswith(k + ".") for k in APPS) and not base.startswith("index")
    if (is_blog or is_app) and "data-share" not in s:
        share = '<div class="share" data-share></div>\n<script src="/assets/share.js" defer></script>\n'
        if 'src="/assets/coupang-banner.js"' in s:
            s = s.replace('<script src="/assets/coupang-banner.js"', share + '<script src="/assets/coupang-banner.js"', 1)
        else:
            s = s.replace("</body>", share + "</body>", 1)

    if s != orig:
        open(path, "w", encoding="utf-8", newline="").write(s)
        return rel, "updated"
    return rel, "unchanged"


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")) + glob.glob(os.path.join(ROOT, "blog", "*.html")))
    stats = {}
    for f in files:
        rel, st = process(f)
        stats[st] = stats.get(st, 0) + 1
        print("%-52s %s" % (rel, st))
    print("STATS", stats)


if __name__ == "__main__":
    main()

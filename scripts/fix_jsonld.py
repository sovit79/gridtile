# -*- coding: utf-8 -*-
"""Repair unescaped inner double quotes inside JSON-LD blocks (pre-existing bug on 5 renotify locales)."""
import glob, json, os, re

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")


def fix_block(txt):
    out = []
    i = 0
    in_str = False
    n = len(txt)
    while i < n:
        ch = txt[i]
        if not in_str:
            out.append(ch)
            if ch == '"':
                in_str = True
            i += 1
            continue
        if ch == "\\":
            out.append(txt[i:i + 2])
            i += 2
            continue
        if ch == '"':
            j = i + 1
            while j < n and txt[j] in " \t\r\n":
                j += 1
            nxt = txt[j] if j < n else ""
            if nxt in ",:}]" or nxt == "":
                out.append(ch)
                in_str = False
                i += 1
            else:
                out.append('\\"')
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


fixed = 0
for f in sorted(glob.glob(os.path.join(ROOT, "*.html")) + glob.glob(os.path.join(ROOT, "blog", "*.html"))):
    s = open(f, encoding="utf-8").read()
    changed = False
    for m in list(re.finditer(r'(<script type="application/ld\+json">)(.*?)(</script>)', s, re.S)):
        raw = m.group(2)
        try:
            json.loads(raw)
            continue
        except Exception:
            cand = fix_block(raw)
            try:
                json.loads(cand)
                s = s.replace(m.group(0), m.group(1) + cand + m.group(3), 1)
                changed = True
                fixed += 1
                print("fixed", os.path.relpath(f, ROOT))
            except Exception as e:
                print("STILL BAD", os.path.relpath(f, ROOT), str(e)[:80])
    if changed:
        open(f, "w", encoding="utf-8", newline="").write(s)
print("fixed blocks:", fixed)

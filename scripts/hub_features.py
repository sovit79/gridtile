# -*- coding: utf-8 -*-
"""Hub (index*.html) features: search box, New badges, language hint, count updates."""
import os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")

L = {
    "en": dict(ph="Search apps, platforms, keywords\u2026", al="Search apps", tpl="{n} of {t} shown",
               none="No app matches that search.", new="New"),
    "ko": dict(ph="\uc571\u00b7\ud50c\ub7ab\ud3fc\u00b7\ud0a4\uc6cc\ub4dc \uac80\uc0c9\u2026", al="\uc571 \uac80\uc0c9", tpl="{t}\uac1c \uc911 {n}\uac1c \ud45c\uc2dc",
               none="\uac80\uc0c9\uacb0\uacfc\uac00 \uc5c6\uc2b5\ub2c8\ub2e4.", new="\uc2e0\uad00"),
    "ja": dict(ph="\u30a2\u30d7\u30ea\u30fb\u30d7\u30e9\u30c3\u30c8\u30d5\u30a9\u30fc\u30e0\u3092\u691c\u7d22\u2026", al="\u30a2\u30d7\u30ea\u3092\u691c\u7d22", tpl="{t} \u4ef6\u4e2d {n} \u4ef6",
               none="\u8a72\u5f53\u3059\u308b\u30a2\u30d7\u30ea\u306f\u3042\u308a\u307e\u305b\u3093\u3002", new="\u65b0\u7740"),
    "zh": dict(ph="\u641c\u7d22\u5e94\u7528\u3001\u5e73\u53f0\u6216\u5173\u952e\u8bcd\u2026", al="\u641c\u7d22\u5e94\u7528", tpl="\u663e\u793a {n} / {t}",
               none="\u6ca1\u6709\u5339\u914d\u7684\u5e94\u7528\u3002", new="\u65b0\u54c1"),
    "de": dict(ph="Apps, Plattformen, Stichw\u00f6rter suchen\u2026", al="Apps suchen", tpl="{n} von {t} angezeigt",
               none="Keine App passt zu dieser Suche.", new="Neu"),
    "fr": dict(ph="Rechercher apps, plateformes, mots-cl\u00e9s\u2026", al="Rechercher une app", tpl="{n} sur {t} affich\u00e9s",
               none="Aucune app ne correspond.", new="Nouveau"),
    "es": dict(ph="Buscar apps, plataformas, palabras clave\u2026", al="Buscar apps", tpl="{n} de {t} mostradas",
               none="Ninguna app coincide con la b\u00fasqueda.", new="Nuevo"),
}

CSS = """
/* search + language hint + new badge */
.searchwrap{position:relative;max-width:440px;margin:16px auto 0}
.searchwrap input{width:100%;font:inherit;font-size:.95rem;color:var(--tx);background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:.66em 2.8em .66em 1em;outline:none}
.searchwrap input:focus{border-color:var(--acc);box-shadow:0 0 0 3px rgba(76,194,255,.15)}
.searchwrap input::placeholder{color:#6b7a90}
.searchwrap kbd{position:absolute;right:10px;top:50%;transform:translateY(-50%);font:inherit;font-size:.72rem;color:#6b7a90;border:1px solid var(--line);border-radius:6px;padding:.05em .45em;background:#0e1420;pointer-events:none}
.searchwrap input:focus + kbd{opacity:0}
.noresults{display:none;text-align:center;color:var(--dim);padding:8px 0 34px;font-size:.95rem}
.langhint{display:flex;justify-content:center;margin:14px 0 0}
.langhint a{font-size:.86rem;font-weight:600;color:var(--acc);border:1px solid var(--line);background:rgba(76,194,255,.06);border-radius:999px;padding:.42em 1.05em;text-decoration:none}
.langhint a:hover{border-color:var(--acc)}
.status.new{color:#7ee787;background:rgba(126,231,135,.1);border-color:rgba(126,231,135,.35)}
"""

SCRIPT_TMPL = """
<script>
(function(){
 var TPL=%(tpl)r, NONE=%(none)r;
 var input=document.getElementById('app-search');
 if(!input) return;
 var cards=[].slice.call(document.querySelectorAll('.card'));
 var count=document.querySelector('.count');
 var origCount=count?count.textContent:'';
 var nores=document.getElementById('noresults');
 var active='all';
 function apply(){
   var q=(input.value||'').trim().toLowerCase();
   var shown=0;
   cards.forEach(function(c){
     var okCat=(active==='all'||c.getAttribute('data-cat')===active);
     var okQ=(!q||c.textContent.toLowerCase().indexOf(q)!==-1);
     c.hidden=!(okCat&&okQ);
     if(!c.hidden) shown++;
   });
   if(count) count.textContent=(q||active!=='all')?TPL.replace('{n}',shown).replace('{t}',cards.length):origCount;
   if(nores) nores.style.display=(shown===0)?'block':'none';
 }
 document.querySelectorAll('.filters button').forEach(function(b){
   b.addEventListener('click',function(){active=b.getAttribute('data-filter')||'all';setTimeout(apply,0);});
 });
 input.addEventListener('input',apply);
 input.addEventListener('keydown',function(e){if(e.key==='Escape'){input.value='';apply();input.blur();}});
 document.addEventListener('keydown',function(e){
   if(e.key==='/'&&document.activeElement!==input&&!/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)){e.preventDefault();input.focus();}
 });
 apply();
})();
</script>
<script>
(function(){
 var path=location.pathname;
 var links=[].slice.call(document.querySelectorAll('nav.lang a'));
 links.forEach(function(a){
   a.addEventListener('click',function(){try{localStorage.setItem('gt_lang',new URL(a.href).pathname);}catch(e){}});
 });
 var stored=null;
 try{stored=localStorage.getItem('gt_lang');}catch(e){}
 if(!stored||stored===path) return;
 var t=links.filter(function(a){return new URL(a.href).pathname===stored&&a.getAttribute('aria-current')!=='page';})[0];
 var h=document.getElementById('langhint');
 if(t&&h){var a=document.createElement('a');a.href=t.href;a.textContent='\\ud83c\\udf10 '+t.textContent.trim()+' \\u2192';h.appendChild(a);h.hidden=false;}
})();
</script>
"""


def lang_of(fn):
    if fn == "index.html":
        return "en"
    m = re.match(r"index\.([a-z]{2})\.html$", fn)
    return m.group(1) if m else "en"


def process(path):
    fn = os.path.basename(path)
    lang = lang_of(fn)
    S = L[lang]
    s = open(path, encoding="utf-8").read()
    if 'id="app-search"' in s:
        return fn, "already"
    # 1. CSS
    if ".searchwrap" not in s:
        s = s.replace("</style>", CSS + "</style>", 1)
    # 2. langhint container after header
    s = s.replace("</header>", '</header>\n<div class="wrap"><div class="langhint" id="langhint" hidden></div></div>', 1)
    # 3. search box after filters div
    m = re.search(r'(<div class="filters"[^>]*>.*?</div>)', s, re.S)
    if not m:
        return fn, "no-filters"
    search = ('\n      <div class="searchwrap"><input id="app-search" type="search" placeholder="%s" aria-label="%s" '
              'autocomplete="off" spellcheck="false"><kbd>/</kbd></div>' % (S["ph"], S["al"]))
    s = s[:m.end()] + search + s[m.end():]
    # 4. noresults block after grid section
    s = s.replace('    </section>\n  </div>\n</main>',
                  '    </section>\n    <p class="noresults" id="noresults">%s</p>\n  </div>\n</main>' % S["none"], 1)
    # 5. New badges on Taxi Copilot + MileLog cards
    for icon in ("/assets/taxi-copilot-icon.svg", "/assets/milelog-icon.svg"):
        pat = re.compile(r'(<article class="card" data-cat="android">)\s*(<div class="top"><div class="icon"><img src="%s")' % re.escape(icon))
        s = pat.sub(lambda mm: mm.group(1) + '\n <span class="status new">%s</span>%s' % (S["new"], mm.group(2)), s, count=1)
    # 6. script before </body>
    script = SCRIPT_TMPL % dict(tpl=S["tpl"], none=S["none"])
    s = s.replace("</body>", script + "</body>", 1)
    open(path, "w", encoding="utf-8", newline="").write(s)
    return fn, "updated"


def main():
    for fn in ["index.html", "index.ko.html", "index.ja.html", "index.zh.html", "index.de.html", "index.fr.html", "index.es.html"]:
        p = os.path.join(ROOT, fn)
        print(process(p))


if __name__ == "__main__":
    main()

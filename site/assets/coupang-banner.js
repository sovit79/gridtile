(function () {
  if (window.__promoBannerLoaded) return;
  window.__promoBannerLoaded = true;
  var ALI_HREF = "https://s.click.aliexpress.com/e/_c3sPDGGd?bz=725*90";
  var ALI_IMG = "https://ae-pic-a1.aliexpress-media.com/kf/S34d560b33b3b4b5bbc40916b3d897f96o.png";
  var GEO_URL = "https://myskill.cloud/api/geo";
  var API_BASE = window.PROMO_API_BASE || "https://myskill.cloud";
  var ALI_DISCLOSURE = {
    en: "Ad · AliExpress affiliate link", ko: "광고 · 알리익스프레스 제휴 링크", ja: "広告・AliExpress アフィリエイトリンク",
    zh: "广告 · AliExpress 联盟链接", es: "Anuncio · enlace de afiliado de AliExpress", fr: "Annonce · lien d'affiliation AliExpress",
    de: "Anzeige · AliExpress-Partnerlink", pt: "Anúncio · link de afiliado AliExpress", ru: "Реклама · партнёрская ссылка AliExpress",
    id: "Iklan · tautan afiliasi AliExpress", vi: "Quảng cáo · liên kết tiếp thị AliExpress", th: "โฆษณา · ลิงก์พันธมิตร AliExpress",
    tr: "Reklam · AliExpress ortaklık bağlantısı", hi: "विज्ञापन · AliExpress सहयोगी लिंक", ar: "إعلان · رابط تسويق AliExpress",
    it: "Annuncio · link affiliato AliExpress"
  };
  var SIZES = {
    leaderboard: { w: 725, h: 90, count: 4, cols: 4, card: "row", img: 56 },
    square: { w: 300, h: 250, count: 4, cols: 2, card: "grid", img: 60 },
    sidebar: { w: 160, h: 600, count: 3, cols: 1, card: "col", img: 52 }
  };
  var country = "", geoAsked = false;
  function esc(v) { return String(v == null ? "" : v).replace(/[&<>"']/g, function (c) { return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]; }); }
  function disclosureFor(lang) { return ALI_DISCLOSURE[String(lang || "en").split("-")[0].toLowerCase()] || ALI_DISCLOSURE.en; }
  function detectLang() {
    var seg = (location.pathname.split("/")[1] || "").toLowerCase();
    if (/^(ko|en|ja|zh|es|fr|de|pt|ru|id|vi|th|tr|hi|ar|it|bn)$/.test(seg)) return seg;
    try {
      var ls = localStorage.getItem("salesconquest:locale") || localStorage.getItem("i18nextLng") || "";
      ls = String(ls).split("-")[0].toLowerCase();
      if (ls) return ls;
    } catch (e) {}
    var h = String(document.documentElement.lang || "").split("-")[0].toLowerCase();
    if (h) return h;
    return String(navigator.language || "en").split("-")[0].toLowerCase();
  }
  function getCountry(cb) {
    try { var c = sessionStorage.getItem("promo:country"); if (c) { country = c; return cb(c); } } catch (e) {}
    if (!window.fetch) return cb("");
    var done = false;
    function fin(v) { if (done) return; done = true; try { if (v) sessionStorage.setItem("promo:country", v); } catch (e) {} country = v; cb(v); }
    setTimeout(function () { fin(""); }, 1200);
    fetch(GEO_URL, { mode: "cors", credentials: "omit" }).then(function (r) { return r.json(); }).then(function (j) { fin(String((j && j.country) || "").toUpperCase()); }).catch(function () { fin(""); });
  }
  function wantCoupang(lang) { return country === "KR" && lang === "ko"; }
  function coupangHtml(size) {
    var s = SIZES[size] || SIZES.leaderboard;
    var id = size === "square" ? 1069242 : size === "sidebar" ? 1069243 : 1069199;
    return '<div style="width:100%;max-width:' + s.w + 'px;margin:0 auto;min-height:' + s.h + 'px;overflow:hidden">' +
      '<iframe src="https://ads-partners.coupang.com/widgets.html?id=' + id + '&template=carousel&trackingCode=AF4737267&subId=&width=' + s.w + '&height=' + s.h + '&tsource=" width="' + s.w + '" height="' + s.h + '" title="쿠팡 추천 상품" loading="lazy" referrerpolicy="unsafe-url" style="display:block;width:100%;height:' + s.h + 'px;border:0;border-radius:12px;background:#fff"></iframe></div>' +
      '<p style="margin:6px 0 0;font-size:11px;text-align:center;opacity:.7">쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>';
  }
  function aliFallback(size) {
    return '<a href="' + ALI_HREF + '" target="_blank" rel="sponsored noopener noreferrer" aria-label="AliExpress Brand Day" style="display:block;max-width:725px;min-height:90px;margin:0 auto"><img src="' + ALI_IMG + '" width="725" height="90" alt="AliExpress Brand Day - Shopping with confidence at Brand+" loading="lazy" style="display:block;width:100%;height:auto;aspect-ratio:725/90;border-radius:12px"></a>';
  }
  function cardHtml(p, s) {
    if (s.card === "row") {
      return '<a href="' + esc(p.link) + '" target="_blank" rel="sponsored noopener noreferrer" aria-label="AliExpress" style="flex:1 0 168px;max-width:180px;display:flex;gap:8px;align-items:center;padding:6px;border:1px solid rgba(128,128,128,.25);border-radius:10px;text-decoration:none;color:inherit;background:rgba(128,128,128,.07)">' +
        '<img src="' + esc(p.image) + '" alt="" loading="lazy" style="width:56px;height:56px;object-fit:cover;border-radius:8px;flex:none">' +
        '<span style="min-width:0;display:flex;flex-direction:column;gap:2px"><span style="font-size:11px;line-height:1.25;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">' + esc(p.title) + '</span><span style="font-size:12px;font-weight:700">' + esc(p.price) + ' ' + esc(p.currency) + '</span></span></a>';
    }
    if (s.card === "grid") {
      return '<a href="' + esc(p.link) + '" target="_blank" rel="sponsored noopener noreferrer" aria-label="AliExpress" style="display:flex;flex-direction:column;gap:4px;align-items:center;padding:5px;border:1px solid rgba(128,128,128,.25);border-radius:10px;text-decoration:none;color:inherit;background:rgba(128,128,128,.07);min-width:0">' +
        '<img src="' + esc(p.image) + '" alt="" loading="lazy" style="width:' + s.img + 'px;height:' + s.img + 'px;object-fit:cover;border-radius:8px">' +
        '<span style="font-size:10.5px;line-height:1.25;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;width:100%">' + esc(p.title) + '</span>' +
        '<span style="font-size:11px;font-weight:700">' + esc(p.price) + ' ' + esc(p.currency) + '</span></a>';
    }
    return '<a href="' + esc(p.link) + '" target="_blank" rel="sponsored noopener noreferrer" aria-label="AliExpress" style="display:flex;gap:6px;align-items:center;padding:5px;border:1px solid rgba(128,128,128,.25);border-radius:10px;text-decoration:none;color:inherit;background:rgba(128,128,128,.07)">' +
      '<img src="' + esc(p.image) + '" alt="" loading="lazy" style="width:' + s.img + 'px;height:' + s.img + 'px;object-fit:cover;border-radius:8px;flex:none">' +
      '<span style="min-width:0;display:flex;flex-direction:column;gap:2px"><span style="font-size:10.5px;line-height:1.25;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">' + esc(p.title) + '</span><span style="font-size:11px;font-weight:700">' + esc(p.price) + ' ' + esc(p.currency) + '</span></span></a>';
  }
  function buildSection(size, lang, products, offset) {
    var s = SIZES[size] || SIZES.leaderboard;
    var section = document.createElement("section");
    section.className = "promo-banner promo-aliexpress";
    section.setAttribute("data-promo-size", size);
    section.setAttribute("aria-label", "AliExpress");
    section.style.cssText = "max-width:" + (size === "leaderboard" ? 757 : s.w + 32) + "px;margin:14px auto 0;padding:0 16px;box-sizing:border-box";
    if (!products || !products.length) {
      section.innerHTML = aliFallback(size) + '<p style="margin:6px 0 0;font-size:11px;text-align:center;opacity:.7">' + esc(disclosureFor(lang)) + "</p>";
      return section;
    }
    var n = s.count, list = [];
    for (var i = 0; i < Math.min(n, products.length); i++) list.push(products[(offset + i) % products.length]);
    var wrap = document.createElement("div");
    if (s.card === "row") wrap.style.cssText = "display:flex;flex-wrap:wrap;gap:8px;overflow-x:auto;max-width:" + s.w + "px;min-height:" + s.h + "px;margin:0 auto;scrollbar-width:thin";
    else if (s.card === "grid") wrap.style.cssText = "display:grid;grid-template-columns:1fr 1fr;gap:6px;max-width:" + s.w + "px;min-height:" + s.h + "px;margin:0 auto";
    else wrap.style.cssText = "display:flex;flex-direction:column;gap:6px;max-width:" + s.w + "px;min-height:" + Math.min(s.h, 320) + "px;margin:0 auto";
    wrap.innerHTML = list.map(function (p) { return cardHtml(p, s); }).join("");
    section.appendChild(wrap);
    var p = document.createElement("p");
    p.style.cssText = "margin:6px 0 0;font-size:11px;text-align:center;opacity:.7";
    p.textContent = disclosureFor(lang);
    section.appendChild(p);
    return section;
  }
  var slots = [];
  function scheduleRotate(slot, lang) {
    if (slot.timer) clearInterval(slot.timer);
    if (!slot.products || slot.products.length <= (SIZES[slot.size] || SIZES.leaderboard).count) return;
    slot.timer = setInterval(function () {
      if (!slot.el || !slot.el.parentNode) return;
      slot.offset = (slot.offset + (SIZES[slot.size] || SIZES.leaderboard).count) % slot.products.length;
      var fresh = buildSection(slot.size, slot.lang, slot.products, slot.offset);
      slot.el.parentNode.replaceChild(fresh, slot.el);
      slot.el = fresh;
    }, 5000);
  }
  function renderAli(slot, products) {
    if (!slot || !slot.el || !slot.el.parentNode) return;
    if (!products || !products.length) return;
    slot.products = products; slot.offset = 0;
    var fresh = buildSection(slot.size, slot.lang, products, 0);
    slot.el.parentNode.replaceChild(fresh, slot.el);
    slot.el = fresh;
    scheduleRotate(slot, slot.lang);
  }
  function loadAli(slot) {
    if (slot.loading || !window.fetch) return;
    slot.loading = true;
    var u = API_BASE + "/api/ali/banner?lang=" + encodeURIComponent(slot.lang) + (slot.kw ? "&kw=" + encodeURIComponent(slot.kw) : "");
    fetch(u, { mode: "cors", credentials: "omit" }).then(function (r) { return r.json(); }).then(function (j) {
      slot.loading = false;
      if (j && j.ok && j.products && j.products.length) renderAli(slot, j.products);
    }).catch(function () { slot.loading = false; });
  }
  function renderSlot(slot) {
    var lang = slot.lang || detectLang();
    slot.lang = lang;
    var isAli = !wantCoupang(lang);
    if (!isAli) {
      var cp = document.createElement("section");
      cp.className = "promo-banner promo-coupang";
      cp.setAttribute("data-promo-size", slot.size);
      cp.setAttribute("aria-label", "쿠팡 추천 상품");
      cp.style.cssText = "max-width:" + (slot.size === "leaderboard" ? 712 : (SIZES[slot.size] || SIZES.leaderboard).w + 32) + "px;margin:14px auto 0;padding:0 16px;box-sizing:border-box";
      cp.innerHTML = coupangHtml(slot.size);
      if (slot.el && slot.el.parentNode) slot.el.parentNode.replaceChild(cp, slot.el);
      else if (document.body) document.body.insertBefore(cp, document.body.firstChild);
      slot.el = cp; slot.products = null;
      if (slot.timer) { clearInterval(slot.timer); slot.timer = null; }
      return;
    }
    if (!slot.el) {
      var ali = buildSection(slot.size, lang, null, 0);
      if (document.body) document.body.insertBefore(ali, document.body.firstChild);
      slot.el = ali;
    } else if (slot.el.classList && slot.el.classList.contains("promo-coupang")) {
      var fresh = buildSection(slot.size, lang, null, 0);
      slot.el.parentNode.replaceChild(fresh, slot.el);
      slot.el = fresh;
    }
    loadAli(slot);
    var poll = slot.poll || (slot.poll = setInterval(function () {
      var l = detectLang();
      if (l !== slot.lang) { slot.lang = l; slot.loading = false; renderSlot(slot); }
    }, 1500));
  }
  function mount(el, opts) {
    opts = opts || {};
    var size = opts.size || el.getAttribute("data-size") || "leaderboard";
    if (!SIZES[size]) size = "leaderboard";
    var slot = { el: el, size: size, lang: opts.lang || detectLang(), kw: opts.kw || window.PROMO_ALI_KW || "" };
    slots.push(slot);
    renderSlot(slot);
    return slot;
  }
  function init() {
    if (!document.body) return;
    var custom = document.querySelectorAll("[data-promo-slot]");
    if (custom.length) {
      Array.prototype.forEach.call(custom, function (el) { mount(el, { size: el.getAttribute("data-promo-slot") || el.getAttribute("data-size") }); });
    } else if (document.body.getAttribute("data-promo-auto") !== "off") {
      var root = document.createElement("div");
      root.className = "promo-banner-root";
      root.style.cssText = "position:relative;z-index:1";
      document.body.insertBefore(root, document.body.firstChild);
      mount(root, { size: "leaderboard" });
    }
    getCountry(function () { slots.forEach(function (s) { if (wantCoupang(s.lang)) renderSlot(s); }); });
    setInterval(function () {
      slots.forEach(function (s) {
        var l = detectLang();
        if (l !== s.lang) { s.lang = l; s.loading = false; renderSlot(s); }
      });
    }, 1500);
  }
  window.PromoBanner = { mount: mount, refresh: function () { slots.forEach(renderSlot); } };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();

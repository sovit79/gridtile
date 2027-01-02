/* sovit79 share bar — renders buttons into every [data-share] element */
(function () {
  var css =
    ".share{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:28px 0 10px;padding-top:18px;border-top:1px solid #232d3f}" +
    ".share .share-lbl{font-size:.78rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#94a3b8;margin-right:4px}" +
    ".share a,.share button{font:inherit;font-size:.84rem;font-weight:600;line-height:1.2;color:#93a1b5;background:#111827;border:1px solid #232d3f;border-radius:999px;padding:.5em 1em;text-decoration:none;cursor:pointer;transition:color .15s,border-color .15s,background .15s}" +
    ".share a:hover,.share button:hover{color:#e8eef7;border-color:#4cc2ff;background:rgba(76,194,255,.08)}" +
    ".share button.copied{color:#7ee787;border-color:rgba(126,231,135,.5)}" +
    "@media (max-width:640px){.share a,.share button{min-height:44px;display:inline-flex;align-items:center}}" +
    "@media (prefers-reduced-motion:reduce){.share a,.share button{transition:none}}";
  function addCss() {
    if (document.getElementById("share-css")) return;
    var st = document.createElement("style");
    st.id = "share-css";
    st.textContent = css;
    document.head.appendChild(st);
  }
  function pageUrl() {
    return location.href.split("#")[0];
  }
  function render(el) {
    if (el.getAttribute("data-share-done")) return;
    el.setAttribute("data-share-done", "1");
    var url = pageUrl();
    var title = (el.getAttribute("data-share-title") || document.title || "").trim();
    var u = encodeURIComponent(url);
    var t = encodeURIComponent(title);
    var links = [
      ["X", "https://twitter.com/intent/tweet?url=" + u + "&text=" + t],
      ["Threads", "https://www.threads.net/intent/post?text=" + t + "%20" + u],
      ["Reddit", "https://www.reddit.com/submit?url=" + u + "&title=" + t],
      ["Hacker News", "https://news.ycombinator.com/submitlink?u=" + u + "&t=" + t],
      ["Facebook", "https://www.facebook.com/sharer/sharer.php?u=" + u]
    ];
    var frag = document.createDocumentFragment();
    var lbl = document.createElement("span");
    lbl.className = "share-lbl";
    lbl.textContent = "Share";
    frag.appendChild(lbl);
    links.forEach(function (pair) {
      var a = document.createElement("a");
      a.href = pair[1];
      a.target = "_blank";
      a.rel = "noopener noreferrer nofollow";
      a.textContent = pair[0];
      frag.appendChild(a);
    });
    var btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = "Copy link";
    btn.addEventListener("click", function () {
      var done = function () {
        btn.textContent = "Copied!";
        btn.classList.add("copied");
        setTimeout(function () {
          btn.textContent = "Copy link";
          btn.classList.remove("copied");
        }, 1800);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(done, function () { window.prompt("Copy this link", url); });
      } else {
        window.prompt("Copy this link", url);
      }
    });
    frag.appendChild(btn);
    el.appendChild(frag);
  }
  function init() {
    var els = [].slice.call(document.querySelectorAll("[data-share]"));
    if (!els.length) return;
    addCss();
    els.forEach(render);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();

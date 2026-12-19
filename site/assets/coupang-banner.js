(function(){
  function fit(){
    document.querySelectorAll('.cp-banner-wrap').forEach(function(w){
      var f=w.querySelector('iframe'); if(!f) return;
      var W=Number(f.getAttribute('width'))||680, H=Number(f.getAttribute('height'))||140;
      var s=Math.min(1, w.clientWidth/W);
      f.style.transform='scale('+s+')';
      w.style.height=Math.round(H*s)+'px';
    });
  }
  function make(){
    var sec=document.createElement('section');
    sec.className='cp-banner';
    sec.setAttribute('aria-label','쿠팡 추천 상품');
    sec.style.cssText='max-width:712px;margin:20px auto;padding:0 16px;box-sizing:border-box';
    sec.innerHTML='<div class="cp-banner-wrap" style="width:100%;overflow:hidden"><iframe src="https://ads-partners.coupang.com/widgets.html?id=1069199&template=carousel&trackingCode=AF4737267&subId=&width=680&height=140&tsource=" width="680" height="140" frameborder="0" scrolling="no" referrerpolicy="unsafe-url" title="쿠팡 추천 상품" loading="lazy" style="display:block;border:0;transform-origin:top left"></iframe></div><p style="margin:6px 0 0;font-size:11px;text-align:center;opacity:.75">쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>';
    return sec;
  }
  function init(){
    if (document.querySelector('.cp-banner')) return;
    // top: below header
    var header=document.querySelector('header');
    var main=document.querySelector('main');
    if (header && header.parentNode) header.parentNode.insertBefore(make(), header.nextSibling);
    // middle: roughly halfway through main content
    if (main) {
      var wrap=main.querySelector('.wrap') || main;
      var kids=Array.from(wrap.children).filter(function(el){ return el.tagName!=='NAV'; });
      if (kids.length > 2) {
        var mid=Math.floor(kids.length/2);
        wrap.insertBefore(make(), kids[mid].nextSibling);
      } else {
        wrap.appendChild(make());
      }
    }
    // bottom: before footer
    var footer=document.querySelector('footer');
    if (footer && footer.parentNode) footer.parentNode.insertBefore(make(), footer);
    fit(); setTimeout(fit, 400);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
  window.addEventListener('resize', fit);
})();

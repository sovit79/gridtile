(function(){
  function fit(){
    document.querySelectorAll('.cp-banner-wrap').forEach(function(w){
      var f=w.querySelector('iframe'); if(!f) return;
      var s=Math.min(1, w.clientWidth/680);
      f.style.transform='scale('+s+')';
      w.style.height=Math.round(140*s)+'px';
    });
  }
  function init(){
    if (document.querySelector('.cp-banner')) return;
    var sec=document.createElement('section');
    sec.className='cp-banner';
    sec.setAttribute('aria-label','쿠팡 추천 상품');
    sec.style.cssText='max-width:680px;margin:24px auto;padding:0 16px';
    sec.innerHTML='<div class="cp-banner-wrap" style="width:100%;overflow:hidden"><iframe src="https://ads-partners.coupang.com/widgets.html?id=1069199&template=carousel&trackingCode=AF4737267&subId=&width=680&height=140&tsource=" width="680" height="140" frameborder="0" scrolling="no" referrerpolicy="unsafe-url" title="쿠팡 추천 상품" style="display:block;border:0;transform-origin:top left"></iframe></div><p style="margin:6px 0 0;font-size:11px;text-align:center;opacity:.75">쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>';
    var footer=document.querySelector('footer');
    if (footer && footer.parentNode) footer.parentNode.insertBefore(sec, footer); else document.body.appendChild(sec);
    fit(); setTimeout(fit, 400);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
  window.addEventListener('resize', fit);
})();

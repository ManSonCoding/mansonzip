// 이용자 수: Google Analytics(gtag.js). 공개 주소에서만 켜지고, 광고용 기능은 끈다.
(function () {
  if (location.hostname !== 'mansoncoding.github.io') return;
  var ID = '__GA_ID__', KEY = 'mansonzip.nocount', loaded = false;
  function apply() {
    // 세지 않을 브라우저: 주소 끝에 #count-off 를 붙여 한 번 연다 (#count-on 으로 되돌림)
    var off = location.hash === '#count-off';
    try {
      if (off) localStorage.setItem(KEY, '1');
      if (location.hash === '#count-on') localStorage.removeItem(KEY);
      off = localStorage.getItem(KEY) === '1';
    } catch (e) {}
    window['ga-disable-' + ID] = off;
    var link = document.getElementById('count-toggle');
    link.textContent = off ? '이 브라우저는 세지 않는 중 (다시 세기)' : '이 브라우저는 세지 않기';
    link.setAttribute('href', off ? '#count-on' : '#count-off');
    if (off || loaded) return;
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', ID, { allow_google_signals: false, allow_ad_personalization_signals: false });
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + ID;
    document.head.appendChild(s);
  }
  window.addEventListener('hashchange', apply);
  apply();
})();

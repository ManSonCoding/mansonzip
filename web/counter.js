// 월 이용자 수: 브라우저마다 그달 첫 방문만 GoatCounter 에 한 번 알린다. 쿠키와 외부 스크립트는 쓰지 않는다.
(function () {
  if (location.hostname !== 'mansoncoding.github.io' || navigator.webdriver) return;
  var KEY = 'mansonzip.counted';  // 마지막으로 센 달(예: 2027-01), 세지 않을 기기는 'off'
  try {
    // 만드는 사람의 기기: 주소 끝에 #count-off 를 붙여 한 번 열면 그 브라우저는 세지 않는다 (#count-on 으로 되돌림)
    if (location.hash === '#count-off') localStorage.setItem(KEY, 'off');
    if (location.hash === '#count-on') localStorage.removeItem(KEY);
    var month = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Seoul' }).format(new Date()).slice(0, 7);
    var last = localStorage.getItem(KEY);
    if (last === 'off' || last === month) return;
    localStorage.setItem(KEY, last || '');  // 저장이 막힌 브라우저는 방문마다 세게 되므로 여기서 그만둔다
    var img = new Image();
    img.onload = function () { try { localStorage.setItem(KEY, month); } catch (e) {} };
    img.src = 'https://__COUNTER_CODE__.goatcounter.com/count?e=true&p=' + encodeURIComponent('monthly-' + month) +
      '&rnd=' + Math.random().toString(36).slice(2);
  } catch (e) {}
})();

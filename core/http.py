"""기관 사이트에서 목록 페이지를 받아온다. 표준 라이브러리만 쓴다."""
from __future__ import annotations

import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Dict, Optional

USER_AGENT = os.environ.get(
    "MANSONZIP_USER_AGENT", "Mozilla/5.0 (compatible; housing-notice-reader/0.1)"
)
TIMEOUT = 30
MIN_GAP = 1.0  # 같은 실행 안에서 요청 사이에 두는 간격(초)
_last_request = 0.0


def cookie_opener() -> urllib.request.OpenerDirector:
    """쿠키를 심고 같은 주소로 되돌리는 사이트용."""
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor())


def fetch(url: str, data: Optional[Dict[str, str]] = None, referer: Optional[str] = None,
          retries: int = 2, opener: Optional[urllib.request.OpenerDirector] = None) -> str:
    """GET(또는 data가 있으면 POST)으로 받아 글자로 돌려준다. 쿠키가 필요한 곳은 cookie_opener() 를 넘긴다."""
    global _last_request
    body = urllib.parse.urlencode(data).encode("utf-8") if data is not None else None
    headers = {"User-Agent": USER_AGENT, "Accept-Language": "ko-KR,ko;q=0.9"}
    if referer:
        headers["Referer"] = referer
    last_error: Optional[Exception] = None
    for attempt in range(retries + 1):
        wait = MIN_GAP - (time.monotonic() - _last_request)
        if wait > 0:
            time.sleep(wait)
        try:
            req = urllib.request.Request(url, data=body, headers=headers)
            with (opener.open if opener else urllib.request.urlopen)(req, timeout=TIMEOUT) as res:
                raw = res.read()
                charset = res.headers.get_content_charset() or "utf-8"
            _last_request = time.monotonic()
            return raw.decode(charset, errors="replace")
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            _last_request = time.monotonic()
            last_error = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"요청 실패: {url} ({last_error})")

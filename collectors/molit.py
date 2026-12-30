"""국토교통부 보도자료 목록 (www.molit.go.kr). 공고가 아니라 소식이라 SOURCES 에는 넣지 않는다."""
from __future__ import annotations

import re
from datetime import date, timedelta
from typing import List

from core.classify import parse_date
from core.htmltable import parse_rows, require_rows
from core.http import cookie_opener, fetch
from core.news import KEEP_DAYS, News, topic_of

NAME = "국토교통부"
BASE = "https://www.molit.go.kr/USR/NEWS/m_71"
PAGE_SIZE = 50
MAX_PAGES = 8
# 분야가 주택토지면 모두, 국토도시면 제목에 주택·신도시 이야기가 있을 때만 담는다
CITY_WORDS = ("주택", "신도시", "정비구역", "재건축", "재개발")
_ID = re.compile(r"[?&]id=(\d+)")


def parse(html: str) -> List[tuple]:
    """(분야, News) 목록. 칸 순서: 번호, 제목, 분야, 등록일, 조회."""
    out = []
    for row in parse_rows(html):
        m = _ID.search(row.attr("href") or "")
        posted = parse_date(row.text(3))
        if not m or not posted:
            continue
        out.append((row.text(2), News(id=f"MOLIT:{m.group(1)}", source=NAME, title=row.text(1), posted=posted,
                                      url=f"{BASE}/dtl.jsp?id={m.group(1)}")))
    return out


def wanted(field: str, title: str) -> bool:
    if "동정]" in title:  # 장관·차관 일정
        return False
    return field == "주택토지" or (field == "국토도시" and any(w in title for w in CITY_WORDS))


def collect(full: bool = False) -> List[News]:
    """평소에는 최근 한 쪽만, full 이면 보관 기간 전체를 읽는다."""
    today = date.today()
    start = today - timedelta(days=KEEP_DAYS)
    opener = cookie_opener()  # 처음 부르면 쿠키를 주고 같은 주소로 되돌린다
    found: List[News] = []
    for page in range(1, (MAX_PAGES if full else 1) + 1):
        rows = parse(fetch(f"{BASE}/lst.jsp?search_regdate_s={start}&search_regdate_e={today + timedelta(days=1)}"
                           f"&psize={PAGE_SIZE}&lcmspage={page}", opener=opener))
        if page == 1:
            require_rows(rows, "국토교통부 보도자료")
        for field, n in rows:
            if wanted(field, n.title):
                n.topic = topic_of(n.title) or "시장·제도"
                found.append(n)
        if len(rows) < PAGE_SIZE:
            break
    return found

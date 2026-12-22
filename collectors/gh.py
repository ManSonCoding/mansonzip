"""GH 주택청약센터 (apply.gh.or.kr) 임대주택·매입임대 공고 목록.

www.gh.or.kr 은 robots.txt 로 수집을 막고 있어서 쓰지 않는다.
GH 분양은 청약홈에 올라온다.
"""
from __future__ import annotations

import time
from typing import List

from core.classify import classify_targets, normalize_region, parse_date
from core.htmltable import parse_rows, require_rows
from core.http import fetch
from core.models import Notice

NAME = "GH"
HOST = "https://apply.gh.or.kr"
REFERER = HOST + "/co/coa/selectMainView.do"
SECTIONS = ["sr7150", "sr7155"]
SECTION_NAMES = {"sr7150": "임대주택", "sr7155": "매입임대"}
GAP = 5  # 두 목록 사이에 쉬는 시간(초)
warning = ""  # 마지막 수집에서 일부만 실패했을 때의 설명


def parse(html: str, section: str) -> List[Notice]:
    notices: List[Notice] = []
    for row in parse_rows(html):
        number = row.attr("data-pbancno")
        if not number or len(row.cells) < 8:
            continue
        kind_code = row.attr("data-pbanckndcd") or "01"
        type_name = row.text(1)
        title = row.text(2)
        region_detail = row.text(3)
        notices.append(Notice(
            id=f"GH:{section}-{number}",
            source=NAME,
            title=title,
            supply="임대",
            type=type_name,
            region=normalize_region(region_detail, default="경기"),
            region_detail=region_detail,
            posted=parse_date(row.text(5)),
            deadline=parse_date(row.text(6)),
            raw_status=row.text(7),
            targets=classify_targets(title, type_name),
            url=f"{HOST}/sb/sr/{section}/selectPbancDetailView.do?pbancNo={number}&pbanckndcd={kind_code}",
        ))
    return notices


def collect() -> List[Notice]:
    """목록 하나가 실패해도 나머지는 살린다. 실패한 목록은 warning 에 적는다."""
    global warning
    warning = ""
    notices: List[Notice] = []
    errors: List[str] = []
    for i, section in enumerate(SECTIONS):
        if i:
            time.sleep(GAP)
        try:
            html = fetch(f"{HOST}/sb/sr/{section}/selectPbancRentHouseList.do", data={}, referer=REFERER)
            notices.extend(require_rows(parse(html, section), f"GH 청약센터 {section}"))
        except RuntimeError as e:
            errors.append(f"{SECTION_NAMES[section]} 목록 실패: {e}")
    if not notices:
        raise RuntimeError("; ".join(errors))
    warning = "; ".join(errors)
    return notices

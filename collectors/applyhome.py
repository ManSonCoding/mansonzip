"""청약홈 (applyhome.co.kr) APT 분양정보 목록. 민영·국민주택을 모두 담는다."""
from __future__ import annotations

from typing import List

from core.classify import classify_targets, normalize_region, parse_date, parse_period
from core.htmltable import parse_rows, require_rows
from core.http import fetch
from core.models import Notice

NAME = "청약홈"
BASE = "https://www.applyhome.co.kr/ai/aia"
PAGES = 5  # 한 쪽에 10건, 최근 공고부터
REGION_ALIAS = {"광주": "광주·전남", "전남": "광주·전남"}


def parse(html: str) -> List[Notice]:
    notices: List[Notice] = []
    for row in parse_rows(html):
        number = row.attrs.get("data-pbno")
        house = row.attrs.get("data-hmno")
        if not number or len(row.cells) < 9:
            continue
        region_detail = row.text(0)
        house_class = row.text(1)        # 민영 / 국민
        sale_or_rent = row.text(2)       # 분양주택 / 분양전환 가능임대 …
        title = row.attrs.get("data-honm") or row.text(3)
        start, end = parse_period(row.text(7))
        type_name = f"{house_class}주택" if house_class in ("민영", "국민") else house_class
        notices.append(Notice(
            id=f"청약홈:{number}",
            source=NAME,
            title=title,
            supply="임대" if "임대" in sale_or_rent else "분양",
            type=type_name,
            region=REGION_ALIAS.get(region_detail) or normalize_region(region_detail),
            region_detail=region_detail,
            posted=parse_date(row.text(6)),
            apply_start=start,
            deadline=end,
            announce=parse_date(row.text(8)),
            targets=classify_targets(title, type_name),
            url=f"{BASE}/selectAPTLttotPblancDetail.do?houseManageNo={house or number}&pblancNo={number}",
        ))
    return notices


def collect() -> List[Notice]:
    found = {}
    for page in range(1, PAGES + 1):
        html = fetch(f"{BASE}/selectAPTLttotPblancListView.do?pageIndex={page}")
        for n in parse(html):
            found[n.id] = n
    return require_rows(list(found.values()), "청약홈 APT")

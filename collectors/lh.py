"""LH 청약플러스 (apply.lh.or.kr) 임대·분양 공고 목록."""
from __future__ import annotations

from datetime import date, timedelta
from typing import List

from core.classify import classify_targets, normalize_region, parse_date
from core.htmltable import parse_rows, require_rows
from core.http import fetch
from core.models import Notice

NAME = "LH"
BASE = "https://apply.lh.or.kr/lhapply/apply/wt/wrtanc"
LIST_URL = BASE + "/selectWrtancList.do"
# (공급 구분, 메뉴 번호, 유형 묶음 코드)
BOARDS = [("임대", "1026", "061339"), ("분양", "1027", "05395455")]
OPEN_STATUSES = ["공고중", "접수중", "정정공고중"]
SKIP_TYPES = {"가정어린이집"}
LOOKBACK_DAYS = 365  # 수시모집처럼 오래 열려 있는 공고까지 잡는다


def parse(html: str, supply: str, mi: str) -> List[Notice]:
    notices: List[Notice] = []
    for row in parse_rows(html, skip_tags=("em",)):
        pan_id = None
        for cell in row.cells:
            for _, attrs in cell.nodes:
                if "wrtancInfoBtn" in attrs.get("class", ""):
                    pan_id = attrs.get("data-id1")
                    ids = (attrs.get("data-id2", ""), attrs.get("data-id3", ""), attrs.get("data-id4", ""))
        if not pan_id or len(row.cells) < 8:
            continue
        type_name = row.text(1)
        if type_name in SKIP_TYPES:
            continue
        title = row.text(2)
        region_detail = row.text(3)
        notices.append(Notice(
            id=f"LH:{pan_id}",
            source=NAME,
            title=title,
            supply=supply,
            type=type_name,
            region=normalize_region(region_detail),
            region_detail=region_detail,
            posted=parse_date(row.text(5)),
            deadline=parse_date(row.text(6)),
            raw_status=row.text(7),
            targets=classify_targets(title, type_name),
            url=(f"{BASE}/selectWrtancInfo.do?panId={pan_id}&ccrCnntSysDsCd={ids[0]}"
                 f"&uppAisTpCd={ids[1]}&aisTpCd={ids[2]}&mi={mi}"),
        ))
    return notices


def collect() -> List[Notice]:
    today = date.today()
    start = today - timedelta(days=LOOKBACK_DAYS)
    found = {}
    for supply, mi, group in BOARDS:
        for status in OPEN_STATUSES:
            html = fetch(LIST_URL, data={
                "currPage": "1", "listCo": "100", "panSs": status,
                "uppAisTpCd": group, "srchUppAisTpCd": group, "mi": mi, "srchY": "Y",
                "startDt": start.isoformat(), "endDt": today.isoformat(),
            })
            for n in parse(html, supply, mi):
                found[n.id] = n
    return require_rows(list(found.values()), "LH 청약플러스")

"""SH 서울주택도시개발공사 (i-sh.co.kr) 주택임대·주택분양 게시판.

목록에 제목과 등록일만 있어서 접수 마감일은 알 수 없다.
발표·안내 글이 섞여 있어 제목으로 모집 공고만 가려낸다.
"""
from __future__ import annotations

import re
from typing import List

from core.classify import classify_targets, parse_date
from core.htmltable import parse_rows, require_rows
from core.http import fetch
from core.models import Notice

NAME = "SH"
HOST = "https://www.i-sh.co.kr"
# (공급 구분, 게시판 경로, 분류 번호)
BOARDS = [
    ("임대", "/main/lay2/program/S1T294C297/www/brd/m_247", "2"),
    ("분양", "/main/lay2/program/S1T294C296/www/brd/m_244", "1"),
]
PAGES = 3  # 한 쪽에 10건. 발표 글에 밀려난 모집 공고까지 잡는다
_SEQ = re.compile(r"getDetailView\('(\d+)'\)")
NOT_RECRUIT = ("발표", "결과", "경쟁률", "당첨", "계약", "명단", "연기", "취소", "회신", "채용", "설명회")
TYPE_WORDS = ("장기전세주택", "국민임대", "공공임대", "영구임대", "매입임대", "행복주택", "청년안심주택",
              "희망하우징", "전세임대", "장기안심주택", "재개발임대", "토지임대부", "공공분양", "사회주택")


def is_recruit(title: str) -> bool:
    return "모집" in title and not any(w in title for w in NOT_RECRUIT)


def parse(html: str, supply: str, board: str) -> List[Notice]:
    notices: List[Notice] = []
    for row in parse_rows(html, skip_tags=("span",)):
        seq = None
        for cell in row.cells:
            for _, attrs in cell.nodes:
                m = _SEQ.search(attrs.get("onclick", ""))
                if m:
                    seq = m.group(1)
        if not seq or len(row.cells) < 4:
            continue
        title = row.text(1)
        type_name = next((w for w in TYPE_WORDS if w in title), "")
        notices.append(Notice(
            id=f"SH:{seq}",
            source=NAME,
            title=title,
            supply=supply,
            type=type_name,
            region="서울",
            region_detail="서울",
            posted=parse_date(row.text(3)),
            kind="모집" if is_recruit(title) else "기타",
            targets=classify_targets(title, type_name),
            url=f"{HOST}{board}/view.do?seq={seq}",
        ))
    return notices


def collect() -> List[Notice]:
    found = {}
    for supply, board, category in BOARDS:
        for page in range(1, PAGES + 1):
            html = fetch(f"{HOST}{board}/list.do", data={"page": str(page), "multi_itm_seq": category})
            rows = require_rows(parse(html, supply, board), f"SH {supply} 게시판 {page}쪽")
            for n in rows:
                if n.kind == "모집":  # 발표·안내 글은 담지 않는다
                    found[n.id] = n
    return list(found.values())

"""HTML 표의 행을 읽는다.

기관 목록은 전부 <table> 이라서 행과 칸만 뽑으면 된다.
닫는 </td> 가 빠진 페이지(GH)도 있어서, 새 칸이 열리면 앞 칸을 닫는다.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Dict, Iterable, List, Optional, Tuple

_SPACE = re.compile(r"\s+")


class Cell:
    def __init__(self, attrs: Dict[str, str]):
        self.parts: List[str] = []
        self.nodes: List[Tuple[str, Dict[str, str]]] = [("td", attrs)]

    @property
    def text(self) -> str:
        return _SPACE.sub(" ", " ".join(self.parts)).strip()


class Row:
    def __init__(self, attrs: Dict[str, str]):
        self.attrs = attrs
        self.cells: List[Cell] = []

    def attr(self, name: str) -> Optional[str]:
        """행이나 그 안의 태그에서 이 속성을 가진 첫 값을 찾는다."""
        if name in self.attrs:
            return self.attrs[name]
        for cell in self.cells:
            for _, attrs in cell.nodes:
                if name in attrs:
                    return attrs[name]
        return None

    def text(self, index: int) -> str:
        return self.cells[index].text if index < len(self.cells) else ""


class _Parser(HTMLParser):
    def __init__(self, skip_tags: Iterable[str]):
        super().__init__(convert_charrefs=True)
        self.rows: List[Row] = []
        self.row: Optional[Row] = None
        self.cell: Optional[Cell] = None
        self.skip_tags = set(skip_tags) | {"script", "style"}
        self.skip_depth = 0

    def _end_cell(self) -> None:
        if self.row is not None and self.cell is not None:
            self.row.cells.append(self.cell)
        self.cell = None
        self.skip_depth = 0

    def _end_row(self) -> None:
        self._end_cell()
        if self.row is not None and self.row.cells:
            self.rows.append(self.row)
        self.row = None

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "tr":
            self._end_row()
            self.row = Row(a)
        elif tag == "td" and self.row is not None:
            self._end_cell()
            self.cell = Cell(a)
        elif self.cell is not None:
            self.cell.nodes.append((tag, a))
            if tag in self.skip_tags:
                self.skip_depth += 1

    def handle_endtag(self, tag):
        if tag in ("tr", "tbody", "table"):
            self._end_row()
        elif tag == "td":
            self._end_cell()
        elif tag in self.skip_tags and self.skip_depth:
            self.skip_depth -= 1

    def handle_data(self, data):
        if self.cell is not None and not self.skip_depth:
            self.cell.parts.append(data)


def parse_rows(html: str, skip_tags: Iterable[str] = ()) -> List[Row]:
    """<td> 가 하나라도 있는 행을 모두 돌려준다. skip_tags 안의 글자는 버린다."""
    p = _Parser(skip_tags)
    p.feed(html)
    p.close()
    p._end_row()
    return p.rows


def require_rows(items, where: str):
    """목록에서 한 줄도 못 읽었으면 페이지 구조가 바뀐 것으로 보고 멈춘다."""
    if not items:
        raise RuntimeError(f"{where}: 목록에서 공고를 하나도 읽지 못했다 (페이지 구조가 바뀌었을 수 있음)")
    return items

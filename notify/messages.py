"""알림에 보낼 글을 만든다. 채널마다 줄 모양과 길이 제한만 다르다."""
from __future__ import annotations

from datetime import date
from typing import Callable, Iterable, List, Optional

from core.classify import effective_status

LIMIT = 3800  # 텔레그램 한 메시지 4096자 제한보다 여유 있게
Line = Callable[[dict, date], str]


def _short(d: str) -> str:
    return d[5:].replace("-", ".")


def where_text(n: dict) -> str:
    return "·".join(x for x in (n["source"], n.get("type") or n["supply"], n.get("region")) if x)


def when_text(n: dict, today: date) -> str:
    if not n.get("deadline"):
        return "마감일은 원문 확인"
    left = (date.fromisoformat(n["deadline"]) - today).days
    d_day = "오늘 마감" if left == 0 else f"D-{left}"
    if n.get("apply_start") and today.isoformat() < n["apply_start"]:
        return f"접수 {_short(n['apply_start'])}~{_short(n['deadline'])}"
    return f"마감 {_short(n['deadline'])} ({d_day})"


def line(n: dict, today: date) -> str:
    return f"[{where_text(n)}] {n['title']}\n{when_text(n, today)}\n{n['url']}"


def chunks(header: str, lines: Iterable[str], limit: int = LIMIT) -> List[str]:
    """머리말과 공고 줄들을 길이 제한에 맞춰 여러 메시지로 나눈다."""
    out: List[str] = []
    current = header
    for item in lines:
        if len(current) + len(item) + 2 > limit:
            out.append(current)
            current = header + " (이어서)"
        current += "\n\n" + item
    out.append(current)
    return out


def wanted(n: dict, regions: Optional[List[str]], targets: Optional[List[str]]) -> bool:
    if n.get("kind", "모집") != "모집":
        return False
    if regions and n.get("region") not in regions and n.get("region") != "전국":
        return False
    if targets and not set(targets) & set(n.get("targets") or []):
        return False
    return True


def closing_soon(notices: List[dict], today: date, within: int = 3) -> List[dict]:
    """오늘부터 within 일 안에 마감하는, 접수가 이미 열린 공고. 마감 빠른 순."""
    soon = []
    for n in notices:
        if not n.get("deadline"):
            continue
        left = (date.fromisoformat(n["deadline"]) - today).days
        status = effective_status(n.get("raw_status", ""), n.get("apply_start"), n["deadline"], today)
        if 0 <= left <= within and status != "마감":
            soon.append(n)
    return sorted(soon, key=lambda n: n["deadline"])


def new_messages(notices: List[dict], today: date, fmt: Line = line, limit: int = LIMIT,
                 header: Callable[[str], str] = str) -> List[str]:
    if not notices:
        return []
    return chunks(header(f"새 공고 {len(notices)}건"), (fmt(n, today) for n in notices), limit)


def deadline_messages(notices: List[dict], today: date, within: int = 3, fmt: Line = line,
                      limit: int = LIMIT, header: Callable[[str], str] = str) -> List[str]:
    soon = closing_soon(notices, today, within)
    if not soon:
        return []
    return chunks(header(f"{within}일 안에 마감 {len(soon)}건"), (fmt(n, today) for n in soon), limit)

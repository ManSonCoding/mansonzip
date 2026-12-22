"""알림에 보낼 글을 만든다."""
from __future__ import annotations

from datetime import date
from typing import Iterable, List, Optional

from core.classify import effective_status

LIMIT = 3800  # 텔레그램 한 메시지 4096자 제한보다 여유 있게


def _short(d: str) -> str:
    return d[5:].replace("-", ".")


def line(n: dict, today: date) -> str:
    where = "·".join(x for x in (n["source"], n.get("type") or n["supply"], n.get("region")) if x)
    if n.get("apply_start") and n.get("deadline"):
        when = f"접수 {_short(n['apply_start'])}~{_short(n['deadline'])}"
    elif n.get("deadline"):
        left = (date.fromisoformat(n["deadline"]) - today).days
        when = f"마감 {_short(n['deadline'])} (D-{left})" if left > 0 else f"마감 {_short(n['deadline'])} (오늘)"
    else:
        when = "마감일은 원문 확인"
    return f"[{where}] {n['title']}\n{when}\n{n['url']}"


def chunks(header: str, lines: Iterable[str]) -> List[str]:
    """머리말과 공고 줄들을 길이 제한에 맞춰 여러 메시지로 나눈다."""
    out: List[str] = []
    current = header
    for item in lines:
        if len(current) + len(item) + 2 > LIMIT:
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


def new_messages(notices: List[dict], today: date) -> List[str]:
    if not notices:
        return []
    return chunks(f"새 공고 {len(notices)}건", (line(n, today) for n in notices))


def deadline_messages(notices: List[dict], today: date, within: int = 3) -> List[str]:
    """오늘부터 within 일 안에 마감하는, 아직 열려 있는 공고."""
    soon = []
    for n in notices:
        if not n.get("deadline"):
            continue
        left = (date.fromisoformat(n["deadline"]) - today).days
        if 0 <= left <= within and effective_status(n.get("raw_status", ""), n.get("apply_start"),
                                                   n["deadline"], today) != "마감":
            soon.append(n)
    if not soon:
        return []
    soon.sort(key=lambda n: n["deadline"])
    return chunks(f"{within}일 안에 마감 {len(soon)}건", (line(n, today) for n in soon))

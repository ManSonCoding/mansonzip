"""기관마다 다른 표기를 한 가지로 맞춘다: 날짜, 지역, 대상, 상태."""
from __future__ import annotations

import re
from datetime import date
from typing import List, Optional, Tuple

_DATE = re.compile(r"(\d{4})\s*[.\-/]\s*(\d{1,2})\s*[.\-/]\s*(\d{1,2})")

SIDO = [
    ("서울", "서울"), ("부산", "부산"), ("대구", "대구"), ("인천", "인천"),
    ("전남광주", "광주·전남"), ("광주광역", "광주·전남"), ("전라남", "광주·전남"), ("전남", "광주·전남"),
    ("대전", "대전"), ("울산", "울산"), ("세종", "세종"), ("경기", "경기"),
    ("강원", "강원"), ("충청북", "충북"), ("충북", "충북"), ("충청남", "충남"), ("충남", "충남"),
    ("전북", "전북"), ("전라북", "전북"),
    ("경상북", "경북"), ("경북", "경북"), ("경상남", "경남"), ("경남", "경남"), ("제주", "제주"),
]


def parse_date(text: str) -> Optional[str]:
    """'2026.12.22', '2026-12-22' 같은 글자에서 첫 날짜를 YYYY-MM-DD 로."""
    m = _DATE.search(text or "")
    if not m:
        return None
    y, mo, d = (int(x) for x in m.groups())
    try:
        return date(y, mo, d).isoformat()
    except ValueError:
        return None


def parse_period(text: str) -> Tuple[Optional[str], Optional[str]]:
    """'2026-12-31 ~ 2027-01-06' 에서 시작일과 끝일."""
    found = _DATE.findall(text or "")
    out: List[str] = []
    for y, mo, d in found[:2]:
        try:
            out.append(date(int(y), int(mo), int(d)).isoformat())
        except ValueError:
            pass
    if not out:
        return None, None
    return out[0], out[-1]


def normalize_region(text: str, default: str = "") -> str:
    """시도 짧은 이름. 못 알아보면 default."""
    t = (text or "").strip()
    if not t:
        return default
    if t.startswith("전국"):
        return "전국"
    for prefix, short in SIDO:
        if t.startswith(prefix):
            return short
    return default


def classify_targets(title: str, type_name: str = "") -> List[str]:
    """제목과 유형 이름에 드러난 대상만 붙인다. 자격 판정이 아니다."""
    text = f"{title} {type_name}"
    targets: List[str] = []
    happy = "행복주택" in text  # 행복주택은 청년·신혼부부 계층을 함께 모집한다
    if happy or "신혼" in text or "신생아" in text:
        targets.append("신혼부부")
    if happy or "청년" in text or "대학생" in text:
        targets.append("청년")
    return targets


def effective_status(raw_status: str, apply_start: Optional[str], deadline: Optional[str],
                     today: date) -> str:
    """오늘 기준 상태: 접수예정 / 접수중 / 공고중 / 마감 / 확인필요.

    날짜가 있으면 날짜를 믿고, 없으면 기관이 쓴 상태를 따른다.
    """
    t = today.isoformat()
    if deadline and t > deadline:
        return "마감"
    if apply_start and t < apply_start:
        return "접수예정"
    if apply_start and deadline and apply_start <= t <= deadline:
        return "접수중"
    raw = raw_status or ""
    if "마감" in raw or "종료" in raw:
        return "마감"
    if "접수중" in raw:
        return "접수중"
    if "공고" in raw or "예정" in raw:
        return "공고중"
    return "확인필요"

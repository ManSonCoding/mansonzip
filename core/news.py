"""부동산 소식(제목·기관·날짜·원문 링크만)을 data/news.json 에 쌓는다. 본문은 저장하지 않는다."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from typing import Dict, Iterable, List

KEEP_DAYS = 90

# 제목에 나온 말로 붙이는 주제. 위에서부터 먼저 맞는 하나만 붙인다.
TOPICS = [
    ("임대", ("임대", "전세", "월세", "행복주택", "주거급여", "주거복지", "임차")),
    ("청약·분양", ("청약", "분양", "특별공급", "공공주택", "신혼", "사전청약", "입주자모집")),
    ("공급·개발", ("신도시", "택지", "공공주택지구", "재건축", "재개발", "정비사업", "도시정비", "주택공급",
                "주택 공급", "지구지정", "지구 지정", "노후계획도시", "착공", "인허가")),
    ("시장·제도", ("주택", "아파트", "부동산", "실거래", "집값", "공시가격", "토지거래", "오피스텔", "미분양")),
]
GYEONGGI = ("경기", "수원", "용인", "성남", "고양", "화성", "부천", "안산", "안양", "남양주", "평택", "의정부",
            "시흥", "파주", "김포", "광명", "군포", "하남", "오산", "양주", "이천", "구리시", "안성", "포천",
            "의왕", "여주", "동두천", "과천", "가평", "양평", "연천", "3기 신도시", "수도권")


@dataclass
class News:
    id: str            # "<기관>:<글 번호>"
    source: str        # 글을 낸 기관
    title: str
    posted: str        # YYYY-MM-DD
    url: str
    topic: str = ""
    gyeonggi: bool = False  # 제목에 경기 시군이나 수도권이 나오는지

    def __post_init__(self):
        self.gyeonggi = is_gyeonggi(self.title)


def topic_of(title: str) -> str:
    """맞는 주제가 없으면 빈 글자."""
    for name, words in TOPICS:
        if any(w in title for w in words):
            return name
    return ""


def is_gyeonggi(title: str) -> bool:
    return any(w in title for w in GYEONGGI)


def merge(old: Iterable[dict], found: Iterable[News], now: datetime) -> List[dict]:
    by_id: Dict[str, dict] = {n["id"]: n for n in old}
    by_id.update((n.id, asdict(n)) for n in found)
    limit = (now.date() - timedelta(days=KEEP_DAYS)).isoformat()
    kept = [n for n in by_id.values() if n["posted"] >= limit]
    return sorted(kept, key=lambda n: (n["posted"], n["id"]), reverse=True)

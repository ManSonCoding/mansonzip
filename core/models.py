"""모든 기관의 공고를 담는 공통 형식."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from typing import List, Optional


@dataclass
class Notice:
    id: str                      # "<기관>:<기관 안의 공고 번호>"
    source: str                  # LH / GH / SH / 청약홈
    title: str
    supply: str                  # "임대" 또는 "분양"
    type: str = ""               # 기관이 쓴 유형 이름 그대로 (행복주택, 매입임대 …)
    region: str = ""             # 시도 짧은 이름 (서울, 경기 …), 모르면 ""
    region_detail: str = ""      # 기관이 쓴 지역 표기 그대로
    posted: Optional[str] = None       # 게시일 YYYY-MM-DD
    apply_start: Optional[str] = None  # 접수 시작일
    deadline: Optional[str] = None     # 접수 마감일
    announce: Optional[str] = None     # 당첨자 발표일
    raw_status: str = ""         # 기관이 쓴 상태 그대로
    kind: str = "모집"           # "모집" 또는 "기타"(발표·안내 등)
    targets: List[str] = field(default_factory=list)  # 신혼부부, 청년
    url: str = ""
    first_seen: str = ""         # 처음 수집한 시각 (KST)
    last_seen: str = ""          # 마지막으로 목록에서 본 날짜

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Notice":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in known})

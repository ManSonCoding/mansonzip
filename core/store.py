"""수집한 공고를 data/notices.json 에 쌓는다."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

from .models import Notice

KST = timezone(timedelta(hours=9))
KEEP_DAYS_AFTER_DEADLINE = 30   # 마감 뒤 이만큼 지나면 지운다
KEEP_DAYS_WITHOUT_DEADLINE = 60  # 마감일이 없는 공고는 게시일 기준


def now_kst() -> datetime:
    return datetime.now(KST).replace(microsecond=0)


def minutes_since_update(data: dict, now: datetime) -> float:
    """마지막 수집 뒤 몇 분 지났는지. 수집한 적이 없으면 아주 큰 값."""
    updated = data.get("updated")
    if not updated:
        return float("inf")
    return (now - datetime.fromisoformat(updated)).total_seconds() / 60


def load(path: Path) -> dict:
    if not path.exists():
        return {"updated": "", "sources": {}, "notices": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def merge(old: Iterable[dict], collected: Iterable[Notice], now: datetime) -> Tuple[List[dict], List[dict]]:
    """기존 목록에 새로 수집한 것을 합친다. (전체 목록, 이번에 처음 본 공고) 를 돌려준다."""
    stamp = now.isoformat()
    by_id: Dict[str, dict] = {n["id"]: n for n in old}
    fresh: List[dict] = []
    for notice in collected:
        d = notice.to_dict()
        d["last_seen"] = stamp[:10]  # 날짜만: 실행할 때마다 파일 전체가 바뀌지 않게
        before = by_id.get(notice.id)
        if before is None:
            d["first_seen"] = stamp
            fresh.append(d)
        else:
            d["first_seen"] = before.get("first_seen") or stamp
        by_id[notice.id] = d

    today = now.date()
    kept: List[dict] = []
    for d in by_id.values():
        if d.get("deadline"):
            limit = (today - timedelta(days=KEEP_DAYS_AFTER_DEADLINE)).isoformat()
            if d["deadline"] < limit:
                continue
        else:
            base = d.get("posted") or (d.get("first_seen") or stamp)[:10]
            limit = (today - timedelta(days=KEEP_DAYS_WITHOUT_DEADLINE)).isoformat()
            if base < limit:
                continue
        kept.append(d)
    kept.sort(key=lambda d: (d.get("posted") or "", d["id"]), reverse=True)
    kept_ids = {d["id"] for d in kept}
    return kept, [d for d in fresh if d["id"] in kept_ids]


def drop_superseded(notices: List[dict]) -> List[dict]:
    """같은 기관에 '[정정공고] X' 가 있으면 원래 공고 'X' 는 뺀다."""
    def key(n: dict) -> Tuple[str, str]:
        title = n["title"].replace("[정정공고]", "").replace("(정정공고)", "")
        return n["source"], "".join(title.split())

    corrected = {key(n) for n in notices if "정정공고" in n["title"]}
    return [n for n in notices if "정정공고" in n["title"] or key(n) not in corrected]

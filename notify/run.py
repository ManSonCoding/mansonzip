"""새 공고와 마감 임박 공고를 알린다.

- 새 공고: 아직 알리지 않은 공고를 한 번만 보낸다.
- 마감 임박: 하루에 한 번, 그날 첫 실행 때 보낸다.
- 처음 실행할 때와 알림 채널이 없을 때는 보내지 않고 '알린 것'으로만 적어 둔다.
  (나중에 채널을 연결했을 때 쌓인 공고가 한꺼번에 쏟아지지 않게)
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Callable, List, Optional

from core.store import now_kst

from . import telegram
from .messages import deadline_messages, new_messages, wanted


def _list_env(name: str) -> Optional[List[str]]:
    values = [v.strip() for v in os.environ.get(name, "").split(",") if v.strip()]
    return values or None


def run(data_path: Path, state_path: Path, send: Optional[Callable[[str], None]] = None,
        today=None) -> int:
    data = json.loads(data_path.read_text(encoding="utf-8"))
    notices = data.get("notices", [])
    first_run = not state_path.exists()
    state = {"notified": [], "deadline_digest": ""}
    if not first_run:
        state.update(json.loads(state_path.read_text(encoding="utf-8")))
    today = today or now_kst().date()
    if send is None and telegram.config() is not None:
        send = telegram.send

    regions, targets = _list_env("NOTIFY_REGIONS"), _list_env("NOTIFY_TARGETS")
    known = set(state["notified"])
    fresh = [n for n in notices if n["id"] not in known]
    to_send = [n for n in fresh if wanted(n, regions, targets)]
    messages: List[str] = []
    if send is not None and not first_run:
        messages += new_messages(to_send, today)
        if state["deadline_digest"] != today.isoformat():
            messages += deadline_messages([n for n in notices if wanted(n, regions, targets)], today)

    for text in messages:
        send(text)  # 실패하면 여기서 멈추고 상태를 저장하지 않는다 → 다음 실행에서 다시 보낸다

    state["notified"] = sorted(n["id"] for n in notices)
    if send is not None and not first_run:
        state["deadline_digest"] = today.isoformat()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    if send is None:
        print(f"알림 채널 미설정: 보내지 않음 (새 공고 {len(fresh)}건은 알린 것으로 기록)")
    elif first_run:
        print(f"첫 실행: 기존 공고 {len(fresh)}건은 보내지 않고 기준으로만 기록")
    else:
        print(f"알림 {len(messages)}건 전송 (새 공고 {len(to_send)}건)")
    return 0

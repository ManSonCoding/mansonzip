"""새 공고와 마감 임박 공고를 알린다.

채널(디스코드, 텔레그램)마다 따로 기억한다.
- 새 공고: 그 채널에 아직 알리지 않은 공고를 한 번만 보낸다.
- 마감 임박: 하루에 한 번, 그날 첫 실행 때 보낸다.
- 채널을 처음 연결한 실행: 인사 한 줄과 마감 임박만 보내고, 이미 있던 공고는 '알린 것'으로 적는다.
  (쌓여 있던 공고가 한꺼번에 쏟아지지 않게)
- 전송이 실패한 채널은 기록을 바꾸지 않는다 → 다음 실행에서 다시 보낸다.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional

from core.classify import effective_status
from core.store import drop_superseded, now_kst

from . import discord, telegram
from .messages import LIMIT, Line, deadline_messages, line, new_messages, wanted


@dataclass
class Channel:
    send: Callable[[str], None]
    fmt: Line = line
    limit: int = LIMIT
    header: Callable[[str], str] = str


def configured_channels() -> Dict[str, Channel]:
    channels: Dict[str, Channel] = {}
    if discord.config():
        channels["discord"] = Channel(discord.send, discord.line, discord.LIMIT, discord.header)
    if telegram.config():
        channels["telegram"] = Channel(telegram.send)
    return channels


def _list_env(name: str) -> Optional[List[str]]:
    values = [v.strip() for v in os.environ.get(name, "").split(",") if v.strip()]
    return values or None


def run(data_path: Path, state_path: Path, channels: Optional[Dict[str, Channel]] = None,
        today=None) -> int:
    data = json.loads(data_path.read_text(encoding="utf-8"))
    notices = data.get("notices", [])
    state = {"channels": {}}
    if state_path.exists():
        state["channels"] = json.loads(state_path.read_text(encoding="utf-8")).get("channels", {})
    today = today or now_kst().date()
    if channels is None:
        channels = configured_channels()
    if not channels:
        print("알림 채널 미설정: 보내지 않음")
        return 0

    regions, targets = _list_env("NOTIFY_REGIONS"), _list_env("NOTIFY_TARGETS")
    scope = drop_superseded([n for n in notices if wanted(n, regions, targets)])
    all_ids = sorted(n["id"] for n in notices)
    failed: List[str] = []

    for name, ch in channels.items():
        st = state["channels"].get(name)
        if st is None:  # 이 채널에 처음 보내는 실행
            open_count = sum(1 for n in scope if effective_status(
                n.get("raw_status", ""), n.get("apply_start"), n.get("deadline"), today) != "마감")
            where = ", ".join(regions) if regions else "전국"
            who = f" · 대상 {', '.join(targets)}" if targets else ""
            messages = [f"집봇 연결됨. 알림 범위: {where}{who} · 지금 접수 가능한 공고 {open_count}건.\n"
                        "새 공고가 뜨면 바로, 3일 안에 마감하는 공고는 매일 아침 알립니다."]
            messages += deadline_messages(scope, today, fmt=ch.fmt, limit=ch.limit, header=ch.header)
            fresh: List[dict] = []
        else:
            known = set(st.get("notified", []))
            fresh = [n for n in scope if n["id"] not in known]
            messages = new_messages(fresh, today, fmt=ch.fmt, limit=ch.limit, header=ch.header)
            if st.get("deadline_digest") != today.isoformat():
                messages += deadline_messages(scope, today, fmt=ch.fmt, limit=ch.limit, header=ch.header)
        try:
            for text in messages:
                ch.send(text)
        except Exception as e:
            failed.append(name)
            print(f"{name}: 전송 실패 - {e}", file=sys.stderr)
            continue
        state["channels"][name] = {"notified": all_ids, "deadline_digest": today.isoformat()}
        print(f"{name}: 메시지 {len(messages)}건 전송" + (" (첫 연결)" if st is None else f" (새 공고 {len(fresh)}건)"))

    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 1 if failed else 0

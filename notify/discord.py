"""디스코드 채널로 글을 보낸다 ('집봇').

채널의 웹후크 주소 하나만 있으면 된다. 봇 계정이나 켜 두는 프로그램이 필요 없다.
주소는 환경 변수 DISCORD_WEBHOOK_URL 에서 읽는다. 주소를 아는 사람은 누구나 그 채널에 글을 쓸 수 있으니 비밀로 둔다.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from datetime import date
from typing import Optional

from .messages import when_text, where_text

NAME = "집봇"
LIMIT = 1900  # 디스코드 한 메시지 2000자 제한보다 여유 있게
GAP = 0.6     # 웹후크는 2초에 5건까지라서 사이를 둔다
_ESCAPE = str.maketrans({c: "\\" + c for c in "\\*_~`|>"})


def config() -> Optional[str]:
    return os.environ.get("DISCORD_WEBHOOK_URL", "").strip() or None


def line(n: dict, today: date) -> str:
    """굵은 제목 한 줄, 그 아래 기관·유형·지역 · 일정 · 원문 링크(미리보기 없음)."""
    return (f"**{n['title'].translate(_ESCAPE)}**\n"
            f"{where_text(n)} · {when_text(n, today)} · [원문](<{n['url']}>)")


def header(text: str) -> str:
    return f"## {text}"


def send(text: str, url: Optional[str] = None) -> None:
    url = url or config()
    if not url:
        raise RuntimeError("DISCORD_WEBHOOK_URL 이 설정되지 않았다")
    body = json.dumps({
        "content": text,
        "username": NAME,
        "flags": 4,                          # 링크 미리보기 끄기
        "allowed_mentions": {"parse": []},   # 공고 제목에 @ 가 있어도 아무도 부르지 않는다
    }).encode("utf-8")
    headers = {"Content-Type": "application/json", "User-Agent": "housing-notice-reader/0.1"}
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, data=body, headers=headers)
            with urllib.request.urlopen(req, timeout=30):
                time.sleep(GAP)
                return
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:  # 너무 빨리 보냄: 서버가 말한 만큼 기다린다
                try:
                    wait = float(json.loads(e.read().decode("utf-8")).get("retry_after", 2))
                except (ValueError, AttributeError):
                    wait = 2.0
                time.sleep(min(wait, 30) + 0.5)
                continue
            raise RuntimeError(f"디스코드 전송 실패: HTTP {e.code}")
        except urllib.error.URLError as e:
            raise RuntimeError(f"디스코드 전송 실패: {e.reason}")

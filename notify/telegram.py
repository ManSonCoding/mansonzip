"""텔레그램 채널로 글을 보낸다. 봇 토큰과 채널 ID 는 환경 변수에서 읽는다."""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from typing import Optional, Tuple


def config() -> Optional[Tuple[str, str]]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    return (token, chat) if token and chat else None


def send(text: str) -> None:
    conf = config()
    if conf is None:
        raise RuntimeError("TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID 가 설정되지 않았다")
    token, chat = conf
    body = urllib.parse.urlencode({"chat_id": chat, "text": text, "disable_web_page_preview": "true"}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body)
    with urllib.request.urlopen(req, timeout=30) as res:
        answer = json.loads(res.read().decode("utf-8"))
    if not answer.get("ok"):
        raise RuntimeError(f"텔레그램 전송 실패: {answer.get('description')}")

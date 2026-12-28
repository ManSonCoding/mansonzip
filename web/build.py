"""data/notices.json 으로 정적 사이트(site/)를 만든다: index.html, notices.json, feed.xml."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import List
from xml.sax.saxutils import escape

from core.store import drop_superseded

TEMPLATE = Path(__file__).resolve().parent / "template.html"
COUNTER = Path(__file__).resolve().parent / "counter.js"
# Google Analytics 측정 ID("G-"로 시작). 비워 두면 이용자 수를 세지 않는다.
GA_ID = ""
COUNTER_NOTE = (
    '  <p>이용자 수를 알기 위해 Google Analytics를 씁니다. 쿠키를 저장하고 방문 기록을 Google에 보냅니다. '
    '<a href="https://policies.google.com/technologies/partner-sites?hl=ko" target="_blank" rel="noopener">'
    'Google의 정보 사용 방법</a> · <a id="count-toggle" href="#count-off">이 브라우저는 세지 않기</a></p>\n')
PUBLIC_FIELDS = ["id", "source", "title", "supply", "type", "region", "region_detail", "posted",
                 "apply_start", "deadline", "announce", "raw_status", "targets", "url", "first_seen"]
FEED_SIZE = 50


def public_data(data: dict) -> dict:
    recruiting = [n for n in data.get("notices", []) if n.get("kind", "모집") == "모집"]
    notices = [{k: n.get(k) for k in PUBLIC_FIELDS} for n in drop_superseded(recruiting)]
    return {"updated": data.get("updated", ""), "sources": data.get("sources", {}), "notices": notices}


def feed_xml(data: dict, site_url: str = "") -> str:
    """새로 수집한 공고 순서의 Atom 피드."""
    latest: List[dict] = sorted(data["notices"], key=lambda n: (n.get("first_seen") or "", n.get("posted") or ""),
                                reverse=True)[:FEED_SIZE]
    updated = data.get("updated") or "1970-01-01T00:00:00+09:00"
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<feed xmlns="http://www.w3.org/2005/Atom">',
           "<title>맨손집 새 공고</title>",
           "<subtitle>흩어진 공공주택·청약 공고를 한곳에서 놓치지 않게</subtitle>",
           "<id>tag:mansonzip,2026:feed</id>",
           f"<updated>{escape(updated)}</updated>",
           "<author><name>맨손집</name></author>"]
    if site_url:
        out.append(f'<link rel="alternate" href="{escape(site_url, {chr(34): "&quot;"})}"/>')
    for n in latest:
        where = " · ".join(x for x in (n["source"], n.get("type") or n["supply"], n.get("region")) if x)
        when = []
        if n.get("posted"):
            when.append(f"게시 {n['posted']}")
        if n.get("apply_start") and n.get("deadline"):
            when.append(f"접수 {n['apply_start']} ~ {n['deadline']}")
        elif n.get("deadline"):
            when.append(f"마감 {n['deadline']}")
        out += ["<entry>",
                f"<title>{escape('[' + where + '] ' + n['title'])}</title>",
                f'<link href="{escape(n["url"], {chr(34): "&quot;"})}"/>',
                f"<id>tag:mansonzip,2026:{escape(n['id'])}</id>",
                f"<updated>{escape(n.get('first_seen') or updated)}</updated>",
                f"<summary>{escape(' · '.join(when))}</summary>",
                "</entry>"]
    out.append("</feed>")
    return "\n".join(out) + "\n"


def with_counter(html: str, ga_id: str) -> str:
    code = COUNTER.read_text(encoding="utf-8").replace("__GA_ID__", ga_id)
    script = f"<script>\n{code}</script>\n" if ga_id else ""
    return html.replace("__COUNTER_NOTE__", COUNTER_NOTE if ga_id else "").replace("__COUNTER__", script)


def build_site(data_path: Path, out_dir: Path) -> Path:
    data = public_data(json.loads(data_path.read_text(encoding="utf-8")))
    out_dir.mkdir(parents=True, exist_ok=True)
    embedded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = with_counter(TEMPLATE.read_text(encoding="utf-8"), GA_ID).replace("__DATA__", embedded)
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    (out_dir / "notices.json").write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "feed.xml").write_text(feed_xml(data, os.environ.get("SITE_URL", "")), encoding="utf-8")
    return out_dir / "index.html"

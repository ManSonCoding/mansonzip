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
# GoatCounter 사이트 코드(주소가 abc.goatcounter.com 이면 "abc"). 비워 두면 이용자 수를 세지 않는다.
COUNTER_CODE = ""
COUNTER_NOTE = "  <p>이용자 수를 알기 위해 브라우저마다 한 달에 한 번 방문을 셉니다(GoatCounter, 쿠키 없음).</p>\n"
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


def with_counter(html: str, code: str) -> str:
    script = f"<script>\n{COUNTER.read_text(encoding='utf-8').replace('__COUNTER_CODE__', code)}</script>\n" if code else ""
    return html.replace("__COUNTER_NOTE__", COUNTER_NOTE if code else "").replace("__COUNTER__", script)


def build_site(data_path: Path, out_dir: Path) -> Path:
    data = public_data(json.loads(data_path.read_text(encoding="utf-8")))
    out_dir.mkdir(parents=True, exist_ok=True)
    embedded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = with_counter(TEMPLATE.read_text(encoding="utf-8"), COUNTER_CODE).replace("__DATA__", embedded)
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    (out_dir / "notices.json").write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "feed.xml").write_text(feed_xml(data, os.environ.get("SITE_URL", "")), encoding="utf-8")
    return out_dir / "index.html"

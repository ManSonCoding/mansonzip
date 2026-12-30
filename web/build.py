"""data/ 의 자료로 정적 사이트(site/)를 만든다: index.html, news.html, dangsu.html, notices.json, feed.xml."""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import List
from xml.sax.saxutils import escape

from core.news import TOPICS
from core.store import drop_superseded

TEMPLATE = Path(__file__).resolve().parent / "template.html"
DANGSU = Path(__file__).resolve().parent / "dangsu.html"  # 당수 미리보기: 완성된 한 장짜리 페이지를 그대로 복사한다
NEWS_TEMPLATE = Path(__file__).resolve().parent / "news.html"
PAGES = [("index.html", "공고"), ("news.html", "소식"),
         ("dangsu.html", "당수 미리보기")]  # 머리말 메뉴. 페이지를 늘리면 여기에 넣는다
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


def nav(current: str) -> str:
    links = "".join(f'<a href="{href}"' + (' aria-current="page"' if href == current else "") + f">{name}</a>"
                    for href, name in PAGES)
    return f'<nav class="pages" aria-label="페이지">{links}</nav>'


def embed(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def news_page(news_path: Path, style: str) -> str:
    news = {"updated": "", "sources": {}, "items": []}
    if news_path.exists():
        news = json.loads(news_path.read_text(encoding="utf-8"))
    data = {**news, "topics": [name for name, _ in TOPICS]}
    html = NEWS_TEMPLATE.read_text(encoding="utf-8")
    return html.replace("__STYLE__", style).replace("__NAV__", nav("news.html")).replace("__DATA__", embed(data))


def build_site(data_path: Path, out_dir: Path) -> Path:
    data = public_data(json.loads(data_path.read_text(encoding="utf-8")))
    out_dir.mkdir(parents=True, exist_ok=True)
    template = TEMPLATE.read_text(encoding="utf-8")
    html = template.replace("__NAV__", nav("index.html")).replace("__DATA__", embed(data))
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    style = template.split("<style>\n", 1)[1].split("\n</style>", 1)[0]  # 모양은 첫 페이지와 같이 쓴다
    (out_dir / "news.html").write_text(news_page(data_path.with_name("news.json"), style), encoding="utf-8")
    (out_dir / "notices.json").write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "feed.xml").write_text(feed_xml(data, os.environ.get("SITE_URL", "")), encoding="utf-8")
    shutil.copyfile(DANGSU, out_dir / "dangsu.html")
    return out_dir / "index.html"

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

import main
from collectors import molit
from core.news import News, merge
from core.store import KST
from web.build import build_site

HTML = (Path(__file__).parent / "fixtures" / "molit_news.html").read_text(encoding="utf-8")


class NewsTest(unittest.TestCase):
    def test_collect(self):
        with mock.patch.object(molit, "fetch", return_value=HTML) as fetch:
            found = molit.collect(full=True)
        self.assertEqual(fetch.call_count, 1)  # 한 쪽이 다 안 차면 다음 쪽을 읽지 않는다
        self.assertEqual([n.id for n in found], ["MOLIT:95092819", "MOLIT:95092772"])
        n = found[0]
        self.assertEqual(n.title, "국민 주거안정을 위한 공적임대주택 공급에 속도를 낸다")
        self.assertEqual((n.posted, n.topic, n.gyeonggi), ("2026-12-30", "임대", False))
        self.assertEqual(n.url, "https://www.molit.go.kr/USR/NEWS/m_71/dtl.jsp?id=95092819")
        self.assertEqual(found[1].topic, "공급·개발")

    def test_changed_page_is_an_error(self):
        with mock.patch.object(molit, "fetch", return_value="<html></html>"):
            with self.assertRaises(RuntimeError):
                molit.collect()

    def test_merge_keeps_90_days(self):
        old = [{"id": "a", "posted": "2026-09-01"}, {"id": "b", "posted": "2026-12-01"}]
        out = merge(old, [News("c", "국토교통부", "수도권 주택", "2026-12-30", "https://example.com")],
                    datetime(2026, 12, 30, tzinfo=KST))
        self.assertEqual([x["id"] for x in out], ["c", "b"])
        self.assertTrue(out[0]["gyeonggi"])

    def test_failure_keeps_old_items(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "news.json"
            path.write_text(json.dumps({"updated": "x", "sources": {}, "items": [{"id": "a"}]}), encoding="utf-8")
            with mock.patch.object(main, "NEWS", path), mock.patch.object(molit, "fetch", side_effect=RuntimeError("끊김")):
                self.assertEqual(main.news(), 0)
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual((data["updated"], data["items"]), ("x", [{"id": "a"}]))
            self.assertFalse(data["sources"]["국토교통부"]["ok"])

    def test_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            notices, out = Path(tmp) / "notices.json", Path(tmp) / "site"
            notices.write_text('{"notices": []}', encoding="utf-8")
            build_site(notices, out)  # news.json 이 아직 없어도 만들어진다
            item = {"id": "a", "title": "</script><b>제목", "posted": "2026-12-30"}
            (Path(tmp) / "news.json").write_text(json.dumps({"updated": "", "sources": {}, "items": [item]}), encoding="utf-8")
            build_site(notices, out)
            html = (out / "news.html").read_text(encoding="utf-8")
            for mark in ("__DATA__", "__NAV__", "__STYLE__", "</script><b>"):
                self.assertNotIn(mark, html)
            self.assertIn('href="news.html" aria-current="page"', html)
            self.assertIn('href="news.html"', (out / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

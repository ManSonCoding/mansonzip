import json
import tempfile
import unittest
import xml.dom.minidom
from datetime import date
from pathlib import Path

from notify.messages import deadline_messages, new_messages, wanted
from notify.run import run
from web.build import build_site


def n(i, **kw):
    base = dict(id=f"T:{i}", source="LH", title=f"공고 {i}", supply="임대", type="행복주택", region="경기",
                region_detail="경기도", posted="2026-12-20", apply_start=None, deadline="2026-12-31",
                announce=None, raw_status="공고중", kind="모집", targets=["청년"], url=f"https://example.com/{i}",
                first_seen="2026-12-22T09:00:00+09:00", last_seen="2026-12-22")
    base.update(kw)
    return base


def write(path: Path, notices):
    path.write_text(json.dumps({"updated": "2026-12-22T09:00:00+09:00",
                                "sources": {"LH": {"ok": True, "count": len(notices)}},
                                "notices": notices}, ensure_ascii=False), encoding="utf-8")


class NotifyTest(unittest.TestCase):
    def test_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, state = Path(tmp) / "notices.json", Path(tmp) / "state.json"
            sent = []
            today = date(2026, 12, 22)

            write(data, [n(1), n(2)])
            run(data, state, send=sent.append, today=today)
            self.assertEqual(sent, [])  # 첫 실행은 기준만 잡는다

            write(data, [n(1), n(2), n(3, title="새로 뜬 공고"), n(4, deadline="2026-12-23")])
            run(data, state, send=sent.append, today=today)
            self.assertEqual(len(sent), 2)
            self.assertIn("새 공고 2건", sent[0])
            self.assertIn("새로 뜬 공고", sent[0])
            self.assertIn("3일 안에 마감 1건", sent[1])

            sent.clear()
            run(data, state, send=sent.append, today=today)
            self.assertEqual(sent, [])  # 같은 날 다시 돌려도 또 보내지 않는다

    def test_failed_send_is_retried(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, state = Path(tmp) / "notices.json", Path(tmp) / "state.json"
            today = date(2026, 12, 22)
            write(data, [n(1)])
            run(data, state, send=lambda t: None, today=today)
            write(data, [n(1), n(2)])

            def broken(text):
                raise RuntimeError("전송 실패")

            with self.assertRaises(RuntimeError):
                run(data, state, send=broken, today=today)
            sent = []
            run(data, state, send=sent.append, today=today)
            self.assertIn("새 공고 1건", sent[0])

    def test_filters_and_chunks(self):
        self.assertTrue(wanted(n(1), ["경기"], ["청년"]))
        self.assertFalse(wanted(n(1), ["서울"], None))
        self.assertTrue(wanted(n(1, region="전국"), ["서울"], None))
        self.assertFalse(wanted(n(1), None, ["신혼부부"]))
        self.assertFalse(wanted(n(1, kind="기타"), None, None))
        many = [n(i, title="가" * 200) for i in range(40)]
        messages = new_messages(many, date(2026, 12, 22))
        self.assertGreater(len(messages), 1)
        self.assertTrue(all(len(m) <= 4096 for m in messages))
        self.assertEqual(deadline_messages([n(1, deadline="2026-12-21")], date(2026, 12, 22)), [])


class BuildTest(unittest.TestCase):
    def test_site(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, out = Path(tmp) / "notices.json", Path(tmp) / "site"
            write(data, [n(1, title="</script><b>위험한 제목 & 기호"), n(2, kind="기타"),
                         n(3, title="원래 공고"), n(4, title="[정정공고]원래 공고")])
            build_site(data, out)
            html = (out / "index.html").read_text(encoding="utf-8")
            self.assertNotIn("__DATA__", html)
            self.assertNotIn("</script><b>", html)  # 제목이 페이지를 깨지 못한다
            public = json.loads((out / "notices.json").read_text(encoding="utf-8"))
            self.assertEqual([x["id"] for x in public["notices"]], ["T:1", "T:4"])
            self.assertNotIn("last_seen", public["notices"][0])
            feed = xml.dom.minidom.parse(str(out / "feed.xml"))
            self.assertEqual(len(feed.getElementsByTagName("entry")), 2)


if __name__ == "__main__":
    unittest.main()

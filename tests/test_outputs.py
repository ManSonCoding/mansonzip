import http.server
import json
import tempfile
import threading
import unittest
import xml.dom.minidom
from datetime import date
from pathlib import Path
from unittest import mock

from notify import discord
from notify.messages import deadline_messages, new_messages, wanted
from notify.run import Channel, run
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
            channels = {"test": Channel(sent.append)}
            today = date(2026, 12, 22)

            write(data, [n(1), n(2, deadline="2026-12-24")])
            self.assertEqual(run(data, state, channels, today), 0)
            self.assertEqual(len(sent), 2)  # 첫 연결: 인사 + 마감 임박. 기존 공고를 새 공고로 보내지 않는다
            self.assertIn("집봇 연결됨", sent[0])
            self.assertIn("지금 접수 가능한 공고 2건", sent[0])
            self.assertIn("3일 안에 마감 1건", sent[1])

            sent.clear()
            write(data, [n(1), n(2, deadline="2026-12-24"), n(3, title="새로 뜬 공고")])
            run(data, state, channels, today)
            self.assertEqual(len(sent), 1)  # 마감 임박은 오늘 이미 보냈다
            self.assertIn("새 공고 1건", sent[0])
            self.assertIn("새로 뜬 공고", sent[0])

            sent.clear()
            run(data, state, channels, today)
            self.assertEqual(sent, [])  # 같은 날 다시 돌려도 또 보내지 않는다

            run(data, state, channels, date(2026, 12, 23))
            self.assertEqual(len(sent), 1)  # 다음 날 첫 실행에 마감 임박을 다시 보낸다
            self.assertIn("3일 안에 마감 1건", sent[0])

    def test_failed_channel_is_retried_and_others_continue(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, state = Path(tmp) / "notices.json", Path(tmp) / "state.json"
            today = date(2026, 12, 22)
            good, flaky, broken = [], [], [True]

            def flaky_send(text):
                if broken[0]:
                    raise RuntimeError("전송 실패")
                flaky.append(text)

            channels = {"flaky": Channel(flaky_send), "good": Channel(good.append)}
            write(data, [n(1)])
            broken[0] = False
            run(data, state, channels, today)
            good.clear(), flaky.clear()

            write(data, [n(1), n(2)])
            broken[0] = True
            self.assertEqual(run(data, state, channels, today), 1)  # 한 채널 실패를 알린다
            self.assertEqual(len(good), 1)                            # 다른 채널은 받았다
            broken[0] = False
            self.assertEqual(run(data, state, channels, today), 0)
            self.assertIn("새 공고 1건", flaky[0])                     # 실패했던 채널에만 다시 간다
            self.assertEqual(len(good), 1)

    def test_no_channel(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, state = Path(tmp) / "notices.json", Path(tmp) / "state.json"
            write(data, [n(1)])
            self.assertEqual(run(data, state, {}, date(2026, 12, 22)), 0)
            self.assertFalse(state.exists())  # 나중에 연결하면 그때가 첫 연결이다

    def test_scope_env(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, state = Path(tmp) / "notices.json", Path(tmp) / "state.json"
            sent = []
            channels = {"test": Channel(sent.append)}
            today = date(2026, 12, 22)
            write(data, [n(1)])
            with mock.patch.dict("os.environ", {"NOTIFY_REGIONS": "경기"}):
                run(data, state, channels, today)
                self.assertIn("알림 범위: 경기", sent[0])
                sent.clear()
                write(data, [n(1), n(2, region="부산"), n(3, region="전국"), n(4)])
                run(data, state, channels, today)
            self.assertIn("새 공고 2건", sent[0])  # 경기 1건 + 전국 1건, 부산은 뺀다
            self.assertNotIn("공고 2\n", sent[0])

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


class DiscordTest(unittest.TestCase):
    def test_line(self):
        text = discord.line(n(1, title="[정정공고] 부천_행복주택 *모집*"), date(2026, 12, 22))
        self.assertEqual(text, "**[정정공고] 부천\\_행복주택 \\*모집\\***\n"
                               "LH·행복주택·경기 · 마감 12.31 (D-9) · [원문](<https://example.com/1>)")
        many = [n(i, title="가" * 200) for i in range(40)]
        messages = new_messages(many, date(2026, 12, 22), fmt=discord.line, limit=discord.LIMIT,
                                header=discord.header)
        self.assertTrue(all(len(m) <= 2000 for m in messages))
        self.assertTrue(messages[0].startswith("## 새 공고 40건"))

    def test_send_to_local_server(self):
        """실제 디스코드 대신 내 컴퓨터에 띄운 서버로 보내서 요청 모양을 확인한다."""
        got = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                got.append((self.headers["Content-Type"], json.loads(body)))
                if len(got) == 1:  # 첫 요청은 '너무 빠름'으로 돌려보낸다
                    self.send_response(429)
                    self.end_headers()
                    self.wfile.write(b'{"retry_after": 0.01}')
                else:
                    self.send_response(204)
                    self.end_headers()

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with mock.patch.object(discord, "GAP", 0):
                discord.send("안녕 @everyone", url=f"http://127.0.0.1:{server.server_port}/hook")
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(len(got), 2)  # 429 뒤에 한 번 더 보냈다
        kind, payload = got[1]
        self.assertEqual(kind, "application/json")
        self.assertEqual(payload["content"], "안녕 @everyone")
        self.assertEqual(payload["username"], "집봇")
        self.assertEqual(payload["allowed_mentions"], {"parse": []})

    def test_send_without_url(self):
        with mock.patch.dict("os.environ", {"DISCORD_WEBHOOK_URL": ""}):
            with self.assertRaises(RuntimeError):
                discord.send("x")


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

    def test_counter(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, out = Path(tmp) / "notices.json", Path(tmp) / "site"
            write(data, [n(1)])
            for ga_id in ("", "G-TEST"):
                with mock.patch("web.build.GA_ID", ga_id):
                    html = build_site(data, out).read_text(encoding="utf-8")
                self.assertNotIn("__COUNTER", html)
                self.assertNotIn("__GA_ID__", html)
                self.assertEqual("var ID = 'G-TEST'" in html, bool(ga_id))
                self.assertEqual("쿠키를 저장하고" in html, bool(ga_id))


if __name__ == "__main__":
    unittest.main()

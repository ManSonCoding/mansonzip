import unittest
from datetime import date, datetime

from core.classify import classify_targets, effective_status, normalize_region, parse_date, parse_period
from core.htmltable import parse_rows, require_rows
from core.models import Notice
from core.store import KST, drop_superseded, merge, minutes_since_update


def notice(i, **kw):
    base = dict(id=f"T:{i}", source="T", title=f"공고 {i}", supply="임대", posted="2026-12-20",
                deadline="2026-12-31")
    base.update(kw)
    return Notice(**base)


class ClassifyTest(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(parse_date("2026.12.22"), "2026-12-22")
        self.assertEqual(parse_date("2026. 9. 7."), "2026-09-07")
        self.assertIsNone(parse_date("-"))
        self.assertIsNone(parse_date("2026.13.40"))
        self.assertEqual(parse_period("2026-12-31 ~ 2027-01-06"), ("2026-12-31", "2027-01-06"))
        self.assertEqual(parse_period("2026-12-31"), ("2026-12-31", "2026-12-31"))
        self.assertEqual(parse_period(""), (None, None))

    def test_region(self):
        self.assertEqual(normalize_region("서울특별시"), "서울")
        self.assertEqual(normalize_region("경기도 외"), "경기")
        self.assertEqual(normalize_region("전남광주통합특별시"), "광주·전남")
        self.assertEqual(normalize_region("전국"), "전국")
        self.assertEqual(normalize_region("광주시", default="경기"), "경기")  # GH 의 경기 광주시
        self.assertEqual(normalize_region("경상북도"), "경북")

    def test_targets(self):
        self.assertEqual(classify_targets("26년 4차 신혼·신생아매입임대Ⅰ 예비입주자 모집"), ["신혼부부"])
        self.assertEqual(classify_targets("청년 매입임대주택 예비입주자 모집공고"), ["청년"])
        self.assertEqual(classify_targets("부천시 예비입주자 모집공고", "행복주택"), ["신혼부부", "청년"])
        self.assertEqual(classify_targets("수원시 영구임대주택 예비입주자 모집공고"), [])

    def test_status(self):
        today = date(2026, 12, 22)
        self.assertEqual(effective_status("공고중", None, "2026-12-21", today), "마감")
        self.assertEqual(effective_status("접수중", None, "2026-12-22", today), "접수중")
        self.assertEqual(effective_status("", "2026-12-28", "2026-12-30", today), "접수예정")
        self.assertEqual(effective_status("", "2026-12-21", "2026-12-23", today), "접수중")
        self.assertEqual(effective_status("공고중", None, "2027-01-06", today), "공고중")
        self.assertEqual(effective_status("접수마감", None, None, today), "마감")
        self.assertEqual(effective_status("", None, None, today), "확인필요")


class TableTest(unittest.TestCase):
    def test_unclosed_cells_and_skip(self):
        html = "<table><tr><td>1<td><a data-x='7'>제목 <em>1일전</em></a><td>끝</tr><tr><th>머리</th></tr></table>"
        rows = parse_rows(html, skip_tags=("em",))
        self.assertEqual(len(rows), 1)
        self.assertEqual([c.text for c in rows[0].cells], ["1", "제목", "끝"])
        self.assertEqual(rows[0].attr("data-x"), "7")

    def test_require_rows(self):
        with self.assertRaises(RuntimeError):
            require_rows([], "어디")


class StoreTest(unittest.TestCase):
    def test_merge_keeps_first_seen_and_prunes(self):
        t1 = datetime(2026, 12, 22, 9, 0, tzinfo=KST)
        t2 = datetime(2026, 12, 23, 9, 0, tzinfo=KST)
        all1, fresh1 = merge([], [notice(1), notice(2, deadline="2026-11-01"), notice(3, deadline=None, posted="2026-09-01")], t1)
        self.assertEqual({n["id"] for n in all1}, {"T:1"})  # 오래된 두 건은 버린다
        self.assertEqual([n["id"] for n in fresh1], ["T:1"])
        all2, fresh2 = merge(all1, [notice(1, title="바뀐 제목"), notice(4)], t2)
        one = next(n for n in all2 if n["id"] == "T:1")
        self.assertEqual(one["title"], "바뀐 제목")
        self.assertEqual(one["first_seen"], t1.isoformat())
        self.assertEqual(one["last_seen"], "2026-12-23")
        self.assertEqual([n["id"] for n in fresh2], ["T:4"])

    def test_source_failure_keeps_old(self):
        t1 = datetime(2026, 12, 22, 9, 0, tzinfo=KST)
        all1, _ = merge([], [notice(1)], t1)
        all2, fresh = merge(all1, [], t1)  # 수집 실패로 아무것도 안 들어온 경우
        self.assertEqual(len(all2), 1)
        self.assertEqual(fresh, [])

    def test_minutes_since_update(self):
        now = datetime(2026, 12, 23, 10, 53, tzinfo=KST)
        self.assertEqual(minutes_since_update({"updated": "2026-12-23T10:25:00+09:00"}, now), 28)
        self.assertEqual(minutes_since_update({"updated": "2026-12-23T01:25:00+00:00"}, now), 28)  # 시간대가 달라도 같다
        self.assertEqual(minutes_since_update({"updated": ""}, now), float("inf"))

    def test_drop_superseded(self):
        a = notice(1, title="20261207_부천시 행복주택 예비입주자 모집공고").to_dict()
        b = notice(2, title="[정정공고]20261207_부천시 행복주택 예비입주자 모집공고").to_dict()
        c = notice(3, title="다른 공고").to_dict()
        self.assertEqual([n["id"] for n in drop_superseded([a, b, c])], ["T:2", "T:3"])


if __name__ == "__main__":
    unittest.main()

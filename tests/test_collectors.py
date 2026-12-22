"""저장해 둔 실제 목록 HTML(2026-12-22 수집)로 수집기를 확인한다. 네트워크를 쓰지 않는다."""
import unittest
from pathlib import Path

from collectors import applyhome, gh, lh, sh

FIXTURES = Path(__file__).parent / "fixtures"


def read(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


class LHTest(unittest.TestCase):
    def test_rent(self):
        notices = lh.parse(read("lh_rent.html"), "임대", "1026")
        self.assertEqual(len(notices), 8)
        n = notices[0]
        self.assertEqual(n.id, "LH:2015122300021143")
        self.assertEqual(n.title, "서울양원S2BL 신혼희망타운 행복주택 예비입주자 모집공고")  # '1일전' 표시는 뺀다
        self.assertEqual((n.supply, n.type, n.region), ("임대", "행복주택(신혼희망)", "서울"))
        self.assertEqual((n.posted, n.deadline, n.raw_status), ("2026-12-22", "2027-01-06", "공고중"))
        self.assertEqual(n.targets, ["신혼부부", "청년"])
        self.assertIn("panId=2015122300021143&ccrCnntSysDsCd=03&uppAisTpCd=39&aisTpCd=42&mi=1026", n.url)

    def test_sale(self):
        notices = lh.parse(read("lh_sale.html"), "분양", "1027")
        self.assertEqual(len(notices), 4)
        self.assertTrue(all(n.supply == "분양" and n.deadline for n in notices))


class GHTest(unittest.TestCase):
    def test_rent_with_unclosed_cells(self):
        notices = gh.parse(read("gh_rent.html"), "sr7150")
        self.assertEqual(len(notices), 5)
        n = notices[0]
        self.assertEqual(n.id, "GH:sr7150-931")
        self.assertEqual((n.type, n.region, n.region_detail), ("장기전세", "경기", "안산시"))
        self.assertEqual((n.posted, n.deadline, n.raw_status), ("2026-12-11", "2026-12-21", "접수마감"))
        self.assertTrue(n.url.endswith("/sb/sr/sr7150/selectPbancDetailView.do?pbancNo=931&pbanckndcd=01"))

    def test_buy(self):
        notices = gh.parse(read("gh_buy.html"), "sr7155")
        self.assertEqual(notices[0].id, "GH:sr7155-855")
        self.assertEqual(notices[0].targets, ["청년"])


class SHTest(unittest.TestCase):
    def test_board(self):
        notices = sh.parse(read("sh_rent.html"), "임대", "/main/x")
        self.assertEqual(len(notices), 10)
        by_kind = {n.title: n.kind for n in notices}
        self.assertEqual(by_kind["제52차 장기전세주택 입주자 모집공고(2026.12.21. 공고)"], "모집")
        self.assertEqual(by_kind["2025년 공공 및 주거환경임대주택 예비6차 당첨자 발표"], "기타")
        self.assertEqual(sum(1 for n in notices if n.kind == "모집"), 2)
        first = notices[0]
        self.assertFalse(first.title.startswith("NEW"))
        self.assertEqual((first.posted, first.deadline, first.region), ("2026-12-22", None, "서울"))

    def test_is_recruit(self):
        self.assertTrue(sh.is_recruit("동작구 신혼부부(수요자맞춤형)주택 잔여세대 입주자 모집 공고"))
        self.assertFalse(sh.is_recruit("희망하우징 입주자 모집공고(2026. 9. 17.) 당첨자 및 예비자 발표"))
        self.assertFalse(sh.is_recruit("홈페이지 등 공사 시스템 일시 중단 안내"))


class ApplyhomeTest(unittest.TestCase):
    def test_apt(self):
        notices = applyhome.parse(read("applyhome_apt.html"))
        self.assertEqual(len(notices), 6)
        n = notices[1]
        self.assertEqual(n.id, "청약홈:2026000648")
        self.assertEqual((n.title, n.type, n.region), ("수원당수지구 B-3블록 공공분양주택", "국민주택", "경기"))
        self.assertEqual((n.posted, n.apply_start, n.deadline, n.announce),
                         ("2026-12-18", "2026-12-28", "2026-12-30", "2027-01-14"))


if __name__ == "__main__":
    unittest.main()

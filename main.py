"""맨손집 실행 명령.

  python3 main.py collect   기관에서 공고를 받아 data/notices.json 에 합친다
  python3 main.py news      정부 보도자료에서 부동산 소식을 받아 data/news.json 에 합친다
  python3 main.py build     data/ 의 자료로 site/ 를 만든다
  python3 main.py notify    새 공고와 마감 임박 공고를 알린다 (텔레그램 설정 시)
  python3 main.py all       위 넷을 차례로
  python3 main.py stale     마지막 수집이 2시간보다 오래됐으면 true, 아니면 false 를 출력한다
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "notices.json"
NEWS = ROOT / "data" / "news.json"
STATE = ROOT / "data" / "notify_state.json"
SITE = ROOT / "site"


def collect() -> int:
    from collectors import SOURCES
    from core import store

    now = store.now_kst()
    data = store.load(DATA)
    collected = []
    report = dict(data.get("sources", {}))
    failed = 0
    for source in SOURCES:
        try:
            found = source.collect()
            collected.extend(found)
            warning = getattr(source, "warning", "")  # 일부 목록만 실패한 경우
            report[source.NAME] = {"ok": True, "count": len(found), "checked": now.isoformat(),
                                   "error": warning[:200]}
            print(f"{source.NAME}: {len(found)}건" + (f" (일부 실패: {warning})" if warning else ""))
        except Exception as e:  # 한 기관이 실패해도 나머지는 계속한다
            failed += 1
            before = report.get(source.NAME, {})
            report[source.NAME] = {"ok": False, "count": 0, "checked": before.get("checked", ""),
                                   "error": str(e)[:200]}
            print(f"{source.NAME}: 실패 - {e}", file=sys.stderr)
    notices, fresh = store.merge(data.get("notices", []), collected, now)
    store.save(DATA, {"updated": now.isoformat(), "sources": report, "notices": notices})
    print(f"합계 {len(notices)}건, 이번에 처음 본 공고 {len(fresh)}건")
    return 1 if failed == len(SOURCES) else 0


def news() -> int:
    """소식은 곁들이는 자료라서, 실패해도 0을 돌려주고 이전 자료를 그대로 둔다."""
    from collectors import molit
    from core import news as box
    from core import store

    now = store.now_kst()
    data = store.load(NEWS) if NEWS.exists() else {"updated": "", "sources": {}, "items": []}
    try:
        found = molit.collect(full=not data["items"])
    except Exception as e:
        data["sources"] = {molit.NAME: {"ok": False, "error": str(e)[:200]}}
        store.save(NEWS, data)
        print(f"소식: 실패 - {e}", file=sys.stderr)
        return 0
    items = box.merge(data["items"], found, now)
    store.save(NEWS, {"updated": now.isoformat(), "sources": {molit.NAME: {"ok": True, "error": ""}}, "items": items})
    print(f"소식: 이번에 읽은 {len(found)}건, 합계 {len(items)}건")
    return 0


def build() -> int:
    from web.build import build_site

    out = build_site(DATA, SITE)
    print(f"사이트 생성: {out}")
    return 0


def notify() -> int:
    from notify.run import run

    return run(DATA, STATE)


STALE_MINUTES = 120  # 예비 예약 실행은 이보다 최근에 수집했으면 건너뛴다


def stale() -> int:
    from core import store

    age = store.minutes_since_update(store.load(DATA), store.now_kst())
    print("true" if age >= STALE_MINUTES else "false")
    return 0


def main(argv) -> int:
    commands = {"collect": [collect], "news": [news], "build": [build], "notify": [notify],
                "all": [collect, news, build, notify], "stale": [stale]}
    if len(argv) != 2 or argv[1] not in commands:
        print(__doc__)
        return 2
    for step in commands[argv[1]]:
        code = step()
        if code:
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

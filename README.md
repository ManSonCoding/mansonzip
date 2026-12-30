# 맨손집 (mansonzip)

> 흩어진 공공주택·청약 공고를 한곳에서 놓치지 않게.

**바로 보기: https://mansoncoding.github.io/mansonzip/**

LH, GH, SH 등 기관마다 따로 올라오는 공공주택·청약 공고를 모아서, 내 조건에 맞는 공고가 뜨면 마감 전에 알려주는 서비스입니다.

## 배경

- 공공주택·청약 공고는 LH, GH, SH 등 기관별 사이트에 흩어져 있어서, 매일 여러 곳을 돌아보지 않으면 놓치기 쉽습니다.
- 대상은 **신혼부부와 청년**입니다.
- **분양과 임대(매입임대 포함)** 를 모두 다룹니다.
- 무료입니다.
- [ManSonCoding](https://github.com/ManSonCoding)의 맨손 시리즈입니다: 맨손코딩, 맨손리딩(mansonreading), 맨손집(mansonzip).

## 현재 상태

LH, GH, SH, 청약홈 네 곳의 공고 목록을 모아 한 페이지로 보여줍니다.

- **수집**: 네 기관의 목록을 읽어 `data/notices.json`에 쌓습니다. GitHub Actions가 하루 6번(한국 시간 07시대부터 3시간 간격) 실행하고, 그때마다 페이지도 새로 올립니다. 깨우는 방법은 [docs/sources.md](docs/sources.md)의 "실행 주기"에 있습니다.
- **페이지**: 마감이 가까운 순서로 보여주고, 대상(신혼부부·청년)·유형(임대·분양)·기관·지역으로 거릅니다.
- **소식**: `news.html`은 국토교통부 보도자료 가운데 주택·청약·임대 관련 글을 제목, 날짜, 원문 링크로 보여줍니다. 본문은 싣지 않습니다.
- **당수 미리보기**: `web/dangsu.html`은 수원 당수지구가 다 지어진 모습을 보는 3차원 지도입니다. 도면을 보고 다시 그린 예시라 공식 자료가 아니고, 출처는 페이지 아래에 있습니다. 걷는 사람은 MakeHuman(CC0), 나무는 ez-tree(MIT)로 만들었습니다. 완성된 파일이라 빌드할 때 그대로 복사합니다.
- **알림**: 디스코드 채널(‘집봇’)이나 텔레그램으로 새 공고는 바로, 3일 안에 마감하는 공고는 매일 아침 첫 실행 때 보냅니다. 새 공고 RSS(`feed.xml`)도 나옵니다.

기관별 수집 방법과 한계는 [docs/sources.md](docs/sources.md)에 있습니다.

## 실행

파이썬 3.9 이상이면 되고, 따로 설치할 패키지는 없습니다.

```bash
python3 main.py collect   # 기관에서 공고를 받아 data/notices.json 에 합친다
python3 main.py news      # 정부 보도자료를 받아 data/news.json 에 합친다
python3 main.py build     # site/index.html, site/feed.xml 을 만든다
python3 main.py notify    # 새 공고·마감 임박 알림 (텔레그램 설정 시)
python3 -m unittest discover -s tests
```

### 알림 켜기

**디스코드(집봇)**: 받을 채널의 설정 → 연동 → 웹후크에서 웹후크를 만들고 주소를 복사한 뒤, 레포 Secrets에 `DISCORD_WEBHOOK_URL`로 넣습니다.

```bash
gh secret set DISCORD_WEBHOOK_URL --repo ManSonCoding/mansonzip
```

**텔레그램**: Secrets에 `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`를 넣습니다.

알림 범위도 Secrets로 좁힙니다: `NOTIFY_REGIONS`(예: `경기,서울`), `NOTIFY_TARGETS`(예: `신혼부부,청년`). 비워 두면 전국·전체입니다.
채널을 처음 연결한 실행에서는 인사 한 줄과 마감 임박 공고만 보내고, 이미 있던 공고는 새 공고로 보내지 않습니다.

## 폴더 구조

```
mansonzip/
├── main.py             # 실행 명령 (collect / build / notify / all)
├── collectors/         # 기관별 공고 수집기 (lh, gh, sh, applyhome)와 보도자료 수집기(molit)
├── core/               # 공통 공고 형식, 날짜·지역·대상 분류, 저장
├── notify/             # 알림 글 만들기, 디스코드·텔레그램 전송
├── web/                # 공개 페이지 틀과 생성기
├── data/               # 수집한 공고 (Actions가 갱신해서 커밋)
├── docs/               # 기관별 수집 방법, 한계
├── tests/              # 실제 목록 HTML 샘플로 하는 테스트
└── .github/workflows/  # 예약 수집
```

흐름은 한 방향입니다: `collectors` → `core` → `notify` / `web`.
기관을 늘릴 때는 `collectors`에 파일을 하나 만들고 `collectors/__init__.py`의 목록에 넣습니다.

"""기관별 수집기. 기관을 늘릴 때는 파일을 하나 만들고 여기 SOURCES 에 넣는다."""
from . import applyhome, gh, lh, sh

SOURCES = [lh, gh, sh, applyhome]

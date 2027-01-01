"""보너스: 기상청 단기예보에서 장소 주변의 가까운 시각 날씨를 받는다."""
import math
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from core import public_data

URL = "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst"
KST = timezone(timedelta(hours=9))
SKY = {"1": "맑음", "3": "구름 많음", "4": "흐림"}
RAIN = {"1": "비", "2": "비 또는 눈", "3": "눈", "4": "소나기"}


def to_grid(longitude: float, latitude: float) -> tuple[int, int]:
    """위경도를 기상청 격자 좌표로 바꾼다. 기상청이 안내한 변환식과 상수를 쓴다."""
    rad = math.pi / 180
    radius = 6371.00877 / 5.0  # 지구 반지름(km) / 격자 간격(km)
    slat1, slat2 = 30.0 * rad, 60.0 * rad
    olon, olat = 126.0 * rad, 38.0 * rad

    def tangent(value: float) -> float:
        return math.tan(math.pi * 0.25 + value * 0.5)

    sn = math.log(math.cos(slat1) / math.cos(slat2)) / math.log(tangent(slat2) / tangent(slat1))
    sf = tangent(slat1) ** sn * math.cos(slat1) / sn
    ro = radius * sf / tangent(olat) ** sn
    ra = radius * sf / tangent(latitude * rad) ** sn
    theta = (longitude * rad - olon) * sn
    return int(ra * math.sin(theta) + 43 + 0.5), int(ro - ra * math.cos(theta) + 136 + 0.5)


def latest_base(now: datetime) -> tuple[str, str]:
    """가장 최근에 나온 예보의 발표 날짜와 시각. 02시부터 3시간마다 나오고 공개까지 10여 분 걸린다."""
    ready = now - timedelta(minutes=15)
    hour = (ready.hour + 1) // 3 * 3 - 1
    if hour < 2:
        ready -= timedelta(days=1)
        hour = 23
    return ready.strftime("%Y%m%d"), f"{hour:02d}00"


def describe(rows: list[dict]) -> str | None:
    """예보 중 가장 이른 시각의 값을 한 줄로 만든다."""
    if not rows:
        return None
    first = min((row["fcstDate"], row["fcstTime"]) for row in rows)
    values = {row["category"]: str(row["fcstValue"]) for row in rows if (row["fcstDate"], row["fcstTime"]) == first}
    sky = RAIN.get(values.get("PTY", "0")) or SKY.get(values.get("SKY", ""))
    if not sky or "TMP" not in values:
        return None
    return f"{int(first[1][:2])}시 예보 {sky}, {values['TMP']}℃"


def get_weather(grid: tuple[int, int], now: datetime) -> str | None:
    base_date, base_time = latest_base(now)
    rows = public_data.call(
        URL,
        {
            "dataType": "JSON",
            "numOfRows": 60,
            "pageNo": 1,
            "base_date": base_date,
            "base_time": base_time,
            "nx": grid[0],
            "ny": grid[1],
        },
    )
    current = now.strftime("%Y%m%d%H00")
    return describe([row for row in rows if row["fcstDate"] + row["fcstTime"] >= current])


def add_weather(places: list[dict]) -> int:
    """장소마다 weather를 채우고 실패한 수를 돌려준다. 같은 격자는 한 번만 부른다."""
    now = datetime.now(KST)
    grids = []
    for place in places:
        try:
            grids.append(to_grid(float(place["longitude"]), float(place["latitude"])))
        except (TypeError, ValueError):
            grids.append(None)

    def fetch(grid):
        try:
            return get_weather(grid, now)
        except (public_data.PublicDataError, KeyError, ValueError):
            return None

    unique = list({grid for grid in grids if grid})
    with ThreadPoolExecutor(max_workers=6) as pool:
        found = dict(zip(unique, pool.map(fetch, unique)))
    for place, grid in zip(places, grids):
        place["weather"] = found.get(grid)
    return sum(place["weather"] is None for place in places)

"""한국관광공사 반려동물 동반여행 API에서 지역 목록과 장소 목록을 받는다."""
from core import public_data

BASE_URL = "https://apis.data.go.kr/B551011/KorPetTourService2"
COMMON = {"MobileOS": "ETC", "MobileApp": "TodayDaeng", "_type": "json"}

# 화면과 LLM에 함께 쓰는 장소 수 상한
MAX_PLACES = 6

PLACE_TYPES = {
    "12": "관광지",
    "14": "문화시설",
    "28": "레포츠",
    "32": "숙박",
    "38": "쇼핑",
    "39": "음식점",
}


def get_regions() -> list[dict]:
    """시·도 이름과 코드를 받는다. 행정구역이 바뀌어도 코드를 고치지 않도록 API에서 받아 온다."""
    rows = public_data.call(f"{BASE_URL}/ldongCode2", {**COMMON, "numOfRows": 50, "pageNo": 1})
    return [{"code": str(row["code"]), "name": row["name"]} for row in rows if row.get("code") and row.get("name")]


def get_places(region: str, place_type: str) -> list[dict]:
    """조건에 맞는 장소를 상한까지만 돌려준다. 이름과 주소는 API 값만 쓴다."""
    rows = public_data.call(
        f"{BASE_URL}/areaBasedList2",
        {
            **COMMON,
            "numOfRows": 20,
            "pageNo": 1,
            "arrange": "C",  # 최근에 수정된 정보부터
            "lDongRegnCd": region,
            "contentTypeId": place_type,
        },
    )
    places = []
    for row in rows:
        if not row.get("title"):
            continue
        address = f"{row.get('addr1') or ''} {row.get('addr2') or ''}".strip()
        places.append(
            {
                "name": row["title"],
                "address": address or "주소 정보 없음",
                "image": (row.get("firstimage") or "").replace("http://", "https://"),
                "longitude": row.get("mapx"),
                "latitude": row.get("mapy"),
            }
        )
    # 사진이 등록된 곳을 먼저 보여 준다. 같은 조건끼리는 API가 준 순서를 지킨다.
    places.sort(key=lambda place: not place["image"])
    return places[:MAX_PLACES]

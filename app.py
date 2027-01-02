"""서버 진입점. /api/ 경로는 여기서 답하고, 나머지 주소는 frontend 폴더의 화면을 보여 준다."""
import logging
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from core import places, reasons, weather
from core.public_data import PublicDataError
from core.reasons import ReasonError

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")  # 로컬에서만 쓴다. 배포에서는 Vercel 환경변수를 읽는다.

log = logging.getLogger("uvicorn.error")
app = FastAPI(title="오늘같이댕")


@app.get("/api/ping")
def ping():
    return {"status": "ok"}


@app.get("/api/options")
def options():
    """화면의 선택 상자에 넣을 값"""
    try:
        regions = places.get_regions()
    except PublicDataError as error:
        log.warning("지역 목록 실패: %s", error)
        return JSONResponse({"error": "지역 목록을 불러오지 못했어요. 잠시 뒤 새로고침해 주세요."}, status_code=502)
    types = [{"code": code, "name": name} for code, name in places.PLACE_TYPES.items()]
    tones = [{"code": code, "name": tone["name"]} for code, tone in reasons.TONES.items()]
    return {"regions": regions, "types": types, "tones": tones}


@app.get("/api/recommend")
def recommend(region: str = "", type: str = "", tone: str = "neighbor"):
    if not region.isdigit() or type not in places.PLACE_TYPES or tone not in reasons.TONES:
        return JSONResponse({"items": [], "error": "지역, 장소 종류, 말투를 선택해 주세요."}, status_code=400)
    try:
        items = places.get_places(region, type)
    except PublicDataError as error:
        log.warning("장소 목록 실패: %s", error)
        return JSONResponse(
            {"items": [], "error": "장소 정보를 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요."}, status_code=502
        )
    if not items:
        return {"items": []}

    failed = weather.add_weather(items)  # 실패해도 날씨만 비우고 계속한다
    if failed:
        log.warning("날씨 없음: %s곳", failed)

    result = {"items": items}
    try:
        written = reasons.get_reasons(items, places.PLACE_TYPES[type], tone)
    except ReasonError as error:
        log.warning("추천 이유 실패: %s", error)
        written = [None] * len(items)
        result["notice"] = "추천 이유를 불러오지 못했어요. 장소 목록은 그대로 볼 수 있어요."
    for item, reason in zip(items, written):
        item["reason"] = reason
    return result


app.frontend("/", directory=str(BASE_DIR / "frontend"), fallback=None)

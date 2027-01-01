"""서버 진입점. /api/ 경로는 여기서 답하고, 나머지 주소는 frontend 폴더의 화면을 보여 준다."""
import logging
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from core import places
from core.public_data import PublicDataError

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
    return {"regions": regions, "types": types}


@app.get("/api/recommend")
def recommend(region: str = "", type: str = ""):
    if not region.isdigit() or type not in places.PLACE_TYPES:
        return JSONResponse({"items": [], "error": "지역과 장소 종류를 선택해 주세요."}, status_code=400)
    try:
        items = places.get_places(region, type)
    except PublicDataError as error:
        log.warning("장소 목록 실패: %s", error)
        return JSONResponse(
            {"items": [], "error": "장소 정보를 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요."}, status_code=502
        )
    return {"items": items}


app.frontend("/", directory=str(BASE_DIR / "frontend"), fallback=None)

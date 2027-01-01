"""서버 진입점. /api/ 경로는 여기서 답하고, 나머지 주소는 frontend 폴더의 화면을 보여 준다."""
from pathlib import Path

from fastapi import FastAPI

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="오늘같이댕")


@app.get("/api/ping")
def ping():
    return {"status": "ok"}


app.frontend("/", directory=str(BASE_DIR / "frontend"), fallback=None)

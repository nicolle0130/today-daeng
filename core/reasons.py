"""장소 목록 전체를 LLM에 한 번에 보내 장소별 추천 이유를 받는다."""
import json
import os
from pathlib import Path

from openai import OpenAI

# 배포 환경에서도 파일을 찾도록 이 파일의 위치를 기준으로 경로를 정한다.
PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "reason.txt"

TONES = {
    "neighbor": {"name": "다정한 이웃", "guide": "친절한 이웃이 권하듯 다정하고 부드러운 '~요' 존댓말. 반말은 쓰지 않음"},
    "guide": {"name": "꼼꼼한 안내원", "guide": "여행 안내원처럼 차분하고 정중한 '~습니다' 말투"},
}


class ReasonError(Exception):
    """추천 이유를 받지 못했을 때 쓰는 오류"""


def build_prompt(places: list[dict], type_name: str, tone: str) -> str:
    listed = [
        {"id": number, "name": place["name"], "address": place["address"], "type": type_name, "weather": place.get("weather")}
        for number, place in enumerate(places, start=1)
    ]
    prompt = PROMPT_FILE.read_text(encoding="utf-8")
    prompt = prompt.replace("{tone}", TONES[tone]["guide"])
    return prompt.replace("{places}", json.dumps(listed, ensure_ascii=False))


def parse_reasons(text: str, count: int) -> list[str | None]:
    """LLM 답에서 추천 이유만 꺼낸다. 빠진 장소는 None으로 둔다."""
    try:
        # 앞뒤에 설명이나 ```json 표시가 붙어도 중괄호 부분만 읽는다.
        rows = json.loads(text[text.index("{") : text.rindex("}") + 1])["reasons"]
        found = {int(row["id"]): str(row["reason"]).strip() for row in rows if row.get("reason")}
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ReasonError("LLM 응답을 JSON으로 읽지 못했습니다") from None
    return [found.get(number) or None for number in range(1, count + 1)]


def list_models(client: OpenAI) -> str:
    """모델 이름을 정하지 않았을 때 로그에서 고를 수 있도록 목록을 받는다."""
    try:
        return ", ".join(model.id for model in client.models.list())
    except Exception as error:
        return f"조회 실패 ({type(error).__name__} {getattr(error, 'status_code', '')})"


def get_reasons(places: list[dict], type_name: str, tone: str) -> list[str | None]:
    key = os.getenv("LLM_API_KEY", "").strip()
    model = os.getenv("LLM_MODEL", "").strip()
    if not key:
        raise ReasonError("LLM_API_KEY 환경변수가 없습니다")
    # LLM_BASE_URL을 비우면 OpenAI 주소를, 적으면 OpenAI 호환 서비스 주소를 쓴다.
    base_url = os.getenv("LLM_BASE_URL", "").strip() or "https://api.openai.com/v1"
    client = OpenAI(api_key=key, base_url=base_url, timeout=40, max_retries=1)
    if not model:
        raise ReasonError(f"LLM_MODEL 환경변수가 없습니다. 쓸 수 있는 모델: {list_models(client)}")
    prompt = build_prompt(places, type_name, tone)
    try:
        # 코디세이 API는 JSON 전용 옵션(response_format)을 지원하지 않아 프롬프트로만 형식을 지정한다.
        answer = client.chat.completions.create(model=model, messages=[{"role": "user", "content": prompt}])
        text = answer.choices[0].message.content or ""
    except Exception as error:  # 어떤 이유로 실패해도 장소 목록은 보여 줘야 한다
        status = getattr(error, "status_code", "")
        detail = str(getattr(error, "body", None) or "")[:300].replace(key, "[키]")
        raise ReasonError(f"LLM 호출 실패: {type(error).__name__} {status} {detail}".strip()) from None
    return parse_reasons(text, len(places))

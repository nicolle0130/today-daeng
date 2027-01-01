"""공공데이터포털 API를 부르는 공통 함수. 장소와 날씨가 같은 방식과 같은 키를 쓴다."""
import logging
import os
from urllib.parse import unquote

import httpx

# httpx는 호출한 주소를 통째로 로그에 남긴다. 주소에 인증키가 들어 있으므로 기록을 끈다.
logging.getLogger("httpx").setLevel(logging.WARNING)


class PublicDataError(Exception):
    """공공데이터 호출이 실패했을 때 쓰는 오류. 메시지에 인증키를 넣지 않는다."""


def call(url: str, params: dict) -> list[dict]:
    """API를 불러 결과 목록을 돌려준다. 결과가 없으면 빈 목록이다."""
    key = os.getenv("DATA_API_KEY", "").strip()
    if not key:
        raise PublicDataError("DATA_API_KEY 환경변수가 없습니다")

    # 포털은 Encoding 키와 Decoding 키를 함께 준다. 어느 쪽을 넣어도 되도록 한 번 풀어서 쓴다.
    query = {"serviceKey": unquote(key), **params}
    try:
        response = httpx.get(url, params=query, timeout=10)
    except httpx.HTTPError as error:
        # 오류 원문에는 키가 든 주소가 있을 수 있어 종류만 남긴다.
        raise PublicDataError(f"연결 실패: {type(error).__name__}") from None
    if response.status_code != 200:
        raise PublicDataError(f"HTTP {response.status_code}")

    # 상태 코드가 200이어도 본문이 오류 메시지일 수 있다.
    try:
        header = response.json()["response"]["header"]
        code = str(header["resultCode"])
    except (ValueError, KeyError, TypeError):
        raise PublicDataError("응답이 약속한 JSON 형식이 아닙니다") from None
    if code == "03":  # 기상청 등에서 쓰는 '데이터 없음'
        return []
    if code not in ("00", "0000"):
        raise PublicDataError(f"API 오류 코드 {code}")

    body = response.json()["response"].get("body") or {}
    items = body.get("items") or {}  # 0건이면 items가 빈 문자열로 온다
    found = items.get("item", []) if isinstance(items, dict) else []
    return found if isinstance(found, list) else [found]

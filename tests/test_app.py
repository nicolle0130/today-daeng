"""외부 API를 가짜 응답으로 바꿔 정상, 0건, 실패 상황을 확인한다. 실행: python -m pytest"""
import logging
from datetime import datetime

import httpx
import pytest
from fastapi.testclient import TestClient

import app as server
from core import places, public_data, reasons, weather

client = TestClient(server.app)
URL = "/api/recommend?region=51&type=12&tone=guide"


def reply(rows, code="0000"):
    items = {"item": rows} if rows else ""
    return httpx.Response(200, json={"response": {"header": {"resultCode": code}, "body": {"items": items}}})


def spots(count):
    return [{"title": f"장소{n}", "addr1": "강원", "mapx": "128.9", "mapy": "37.7"} for n in range(count)]


FORECAST = [
    {"fcstDate": "29991231", "fcstTime": "1500", "category": c, "fcstValue": v}
    for c, v in (("TMP", "3"), ("SKY", "1"), ("PTY", "0"))
]


@pytest.fixture(autouse=True)
def setup(monkeypatch):
    monkeypatch.setenv("DATA_API_KEY", "test")
    monkeypatch.setattr(reasons, "get_reasons", lambda items, *_: ["이유"] * len(items))


def fake(monkeypatch, place_reply, weather_reply=None):
    def get(url, **_):
        return (weather_reply or reply(FORECAST)) if "VilageFcst" in url else place_reply
    monkeypatch.setattr(public_data.httpx, "get", get)


def test_ping():
    assert client.get("/api/ping").json() == {"status": "ok"}


def test_success_and_limit(monkeypatch):
    fake(monkeypatch, reply(spots(15)))
    items = client.get(URL).json()["items"]
    assert len(items) == places.MAX_PLACES
    assert items[0]["reason"] == "이유" and items[0]["weather"] == "15시 예보 맑음, 3℃"


def test_empty(monkeypatch):
    fake(monkeypatch, reply([]))
    response = client.get(URL)
    assert response.status_code == 200 and response.json() == {"items": []}


@pytest.mark.parametrize(
    "bad", [reply([], "30"), httpx.Response(500), httpx.Response(200, text="<xml>SERVICE_KEY_ERROR</xml>"),
            httpx.Response(200, json={"resultCode": "10"})]
)
def test_place_failure(monkeypatch, bad):
    fake(monkeypatch, bad)
    response = client.get(URL)
    assert response.status_code == 502 and response.json()["items"] == [] and response.json()["error"]


def test_weather_failure_keeps_list(monkeypatch):
    fake(monkeypatch, reply(spots(2)), httpx.Response(500))
    items = client.get(URL).json()["items"]
    assert len(items) == 2 and items[0]["weather"] is None


def test_llm_failure_keeps_list(monkeypatch):
    def fail(*_):
        raise reasons.ReasonError("실패")
    monkeypatch.setattr(reasons, "get_reasons", fail)
    fake(monkeypatch, reply(spots(2)))
    data = client.get(URL).json()
    assert len(data["items"]) == 2 and data["items"][0]["reason"] is None and data["notice"]


def test_bad_input():
    assert client.get("/api/recommend?region=x&type=12").status_code == 400


def test_parse_reasons():
    text = '```json\n{"reasons": [{"id": 2, "reason": "둘"}]}\n```'
    assert reasons.parse_reasons(text, 2) == [None, "둘"]
    with pytest.raises(reasons.ReasonError):
        reasons.parse_reasons("죄송합니다", 2)


def test_prompt_has_tone_and_weather():
    row = [{"name": "가", "address": "나", "weather": "15시 예보 맑음, 3℃"}]
    neighbor, guide = (reasons.build_prompt(row, "관광지", tone) for tone in ("neighbor", "guide"))
    assert neighbor != guide and "맑음" in neighbor and "{tone}" not in neighbor and "{places}" not in neighbor
    assert "존댓말" in neighbor


def test_grid_and_base_time():
    assert weather.to_grid(126.9780, 37.5665) == (60, 127)  # 서울
    assert weather.to_grid(129.0756, 35.1796) == (98, 76)  # 부산
    at = lambda h, m: weather.latest_base(datetime(2027, 1, 2, h, m, tzinfo=weather.KST))
    assert at(0, 5) == ("20270101", "2300")
    assert at(2, 10) == ("20270101", "2300")
    assert at(2, 20) == ("20270102", "0200")
    assert at(14, 0) == ("20270102", "1100")
    assert at(23, 30) == ("20270102", "2300")


def test_key_is_not_logged(caplog):
    caplog.set_level(logging.INFO)  # 배포 환경처럼 INFO까지 기록하는 상황
    transport = httpx.MockTransport(lambda request: httpx.Response(200))
    with httpx.Client(transport=transport) as web:
        web.get("https://example.com/?serviceKey=secret")
    assert "secret" not in caplog.text


def test_places_with_photo_come_first(monkeypatch):
    rows = [{"title": "가"}, {"title": "나", "firstimage": "http://a/1.jpg"}, {"title": "다"}, {"title": "라", "firstimage": "http://a/2.jpg"}]
    monkeypatch.setattr(public_data, "call", lambda *args: rows)
    assert [item["name"] for item in places.get_places("41", "32")] == ["나", "라", "가", "다"]

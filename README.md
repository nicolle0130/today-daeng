# 오늘같이댕

지역과 장소 종류를 고르면 반려견과 함께 갈 수 있는 장소, 주변 날씨, 장소별 추천 이유를 보여 주는 웹 서비스입니다.

- **배포 주소:** https://today-daeng.vercel.app
- **LLM 모델:** gpt-5.4-mini (코디세이 API, OpenAI 호환 방식)

## 사용 방법
1. 배포 주소에 접속합니다.
2. 지역과 장소 종류를 선택합니다.
3. 추천 이유의 말투(다정한 이웃 / 꼼꼼한 안내원)를 선택하고 찾기를 누릅니다.

## 환경변수
값은 저장소에 올리지 않고 Vercel의 Environment Variables에 등록합니다.

| 이름 | 용도 |
|---|---|
| `DATA_API_KEY` | 공공데이터포털 인증키 (장소, 날씨 공용) |
| `LLM_API_KEY` | LLM API 키 |
| `LLM_MODEL` | 사용할 LLM 모델 이름 |
| `LLM_BASE_URL` | OpenAI 호환 서비스를 쓸 때의 주소 (OpenAI를 쓰면 비워 둠) |

공공데이터포털에서 활용신청이 필요한 API: 한국관광공사_반려동물_동반여행_서비스, 기상청_단기예보 조회서비스

## 구조
| 위치 | 역할 |
|---|---|
| `frontend/` | 화면 (HTML, CSS, JavaScript) |
| `app.py` | 서버와 `/api/` 경로 |
| `core/places.py` | 장소 API |
| `core/weather.py` | 날씨 API (보너스) |
| `core/reasons.py` | LLM 추천 이유 |
| `prompts/reason.txt` | LLM에 보내는 프롬프트 |

## 내 컴퓨터에서 실행 (Windows)
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app:app --reload
```
`.env`에 키를 적은 뒤 http://127.0.0.1:8000 에 접속합니다.

## 출처
장소 정보와 사진: 한국관광공사 / 날씨: 기상청

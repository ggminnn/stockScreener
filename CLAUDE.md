# stockScreener

한국 주식 스크리너 — FastAPI + Claude API 기반 자동화 시스템

## 프로젝트 개요

매일 09:30 한국 상장 종목을 PER/PBR/ROE 기준으로 필터링하고, Claude 에이전트가 분석 코멘트를 생성하여 텔레그램으로 발송한다.

## 아키텍처

```
stockScreener/
├── app/
│   ├── main.py          # FastAPI 앱 진입점, APScheduler 등록
│   ├── agent.py         # Claude 단일 에이전트 (향후 오케스트레이터 패턴 확장 예정)
│   ├── screener.py      # FinanceDataReader 기반 종목 수집 & 필터링
│   ├── notifier.py      # 텔레그램 Bot API 발송
│   └── config.py        # .env 로드, 설정값 상수
├── .env                 # 환경변수 (git 제외)
├── .env.example         # 환경변수 템플릿
├── requirements.txt
└── CLAUDE.md
```

## 핵심 모듈 역할

| 파일 | 역할 |
|------|------|
| `main.py` | FastAPI 라우터, APScheduler 09:30 잡 등록 |
| `agent.py` | Claude API 호출, 스크리닝 결과 분석 코멘트 생성 |
| `screener.py` | FinanceDataReader로 KOSPI/KOSDAQ 종목 수집, PER/PBR/ROE 필터 |
| `notifier.py` | 텔레그램 메시지 포맷 & 발송 |
| `config.py` | `pydantic-settings`로 .env 파싱 |

## 코딩 컨벤션

- **변수명·함수명**: 전부 `camelCase` (Python 관례 예외 적용)
- **클래스명**: `PascalCase`
- **상수**: `UPPER_SNAKE_CASE`
- **타입힌트**: 모든 함수 시그니처에 필수
- 주석은 `WHY`가 불명확할 때만 작성

## 에이전트 설계 원칙

- 현재: 단일 에이전트 (`agent.py`) — Claude API tool_use 기반
- 확장 계획: 오케스트레이터 + 서브에이전트 패턴
  - orchestrator: 필터 조건 결정, 서브에이전트 태스크 분배
  - subagents: 섹터별 분석, 리스크 평가, 뉴스 수집 등

## 환경변수 (.env)

| 키 | 설명 |
|----|------|
| `ANTHROPIC_API_KEY` | Claude API 키 |
| `TELEGRAM_BOT_TOKEN` | 텔레그램 봇 토큰 |
| `TELEGRAM_CHAT_ID` | 발송 대상 채팅/채널 ID |
| `SCHEDULE_HOUR` | 실행 시간 (기본 9) |
| `SCHEDULE_MINUTE` | 실행 분 (기본 30) |
| `PER_MAX` | PER 상한 필터 (기본 15) |
| `PBR_MAX` | PBR 상한 필터 (기본 1.5) |
| `ROE_MIN` | ROE 하한 필터 (기본 10) |

## 로컬 개발

```bash
# 가상환경 활성화
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows

# 서버 실행
uvicorn app.main:app --reload --port 8000

# 수동 스크리닝 트리거
curl -X POST http://localhost:8000/run

```
## 코딩 규칙
- 환경변수는 .env 파일로 관리
- 함수마다 한국어 주석 필수
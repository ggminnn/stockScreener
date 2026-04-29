# 📈 StockScreener

> **매일 오전 9:30, AI가 한국 주식을 분석하고 텔레그램으로 리포트를 발송하는 자동화 시스템**

Claude AI 오케스트레이터가 4개의 전문 에이전트를 병렬로 지휘하여, KOSPI/KOSDAQ 종목을 재무 지표로 필터링하고 다각도 분석 리포트를 생성합니다.

---

## 프로젝트 소개

한국 주식 시장에서 저평가 우량주를 매일 자동으로 발굴하고 싶다는 아이디어에서 시작했습니다.

단순 필터링에 그치지 않고, **Claude AI 멀티 에이전트 아키텍처**를 적용하여 재무·추세·뉴스·거래량을 동시에 분석한 종합 리포트를 텔레그램으로 수신할 수 있습니다.

**핵심 목적**
- 매일 반복되는 종목 탐색 작업 완전 자동화
- LLM 멀티 에이전트 패턴 실전 구현 및 검증
- 복수의 분석 관점(재무/뉴스/모멘텀/거래량)을 병렬로 처리하여 응답 시간 최소화

---

## 기술 스택

| 분류 | 기술 |
|------|------|
| **백엔드 프레임워크** | FastAPI |
| **AI 에이전트** | Claude API (claude-sonnet-4-6) |
| **주식 데이터** | FinanceDataReader, 네이버 증권 API |
| **스케줄러** | APScheduler (Cron 기반) |
| **데이터베이스** | PostgreSQL (asyncpg 커넥션 풀) |
| **알림** | Telegram Bot API |
| **비동기 처리** | asyncio (에이전트 병렬 실행) |

---

## 시스템 아키텍처

```
[APScheduler - 매일 09:30 KST]
          │
          ▼
   runScreening()
   FinanceDataReader → KOSPI/KOSDAQ 전체 종목
   PER ≤ 15 / PBR ≤ 1.5 / ROE ≥ 10% 필터
          │
          ▼
   Orchestrator (runOrchestration)
          │
    asyncio.gather ── 4개 에이전트 병렬 실행
    ┌─────┴──────────────────────────┐
    │           │           │        │
    ▼           ▼           ▼        ▼
screener    chartAgent  newsAgent  volumeAgent
Agent       (추세·       (뉴스       (거래량
(재무        모멘텀)      감성)       분석)
분석)
    └─────┬──────────────────────────┘
          │
          ▼
    dbAgent → PostgreSQL 저장
          │
          ▼
    reportAgent → 텔레그램 HTML 메시지 5개 생성
          │
          ▼
    Telegram Bot → 사용자 수신
```

### 오케스트레이터 패턴

`orchestrator.py`는 4개의 전문 에이전트를 `asyncio.gather()`로 **동시에 실행**합니다. 각 에이전트가 독립적으로 동작하기 때문에 순차 실행 대비 응답 시간을 크게 단축합니다.

```python
# 4개 에이전트 병렬 실행
financialComment, trendComment, newsComment, volumeComment = await asyncio.gather(
    screenerAgent.run(df),
    chartAgent.run(df),
    newsAgent.run(df),
    volumeAgent.run(df),
)
```

---

## 에이전트별 역할

### `screenerAgent` — 재무 지표 분석
- PER/PBR/ROE 필터를 통과한 종목의 재무 건전성 분석
- Claude API로 종목별 투자 관점 코멘트 및 종합 요약 생성

### `chartAgent` — 추세·모멘텀 분석
- 업종 특성, 금리·환율·수급 등 시장 환경 반영
- Claude API로 단기 모멘텀·리스크 및 시장 분위기 요약 생성

### `newsAgent` — 뉴스 감성 분석
- 네이버 증권 API에서 종목별 최신 뉴스 헤드라인 수집
- Claude API로 긍정/중립/부정 감성 분류 및 투자 시사점 도출

### `volumeAgent` — 거래량 이상 감지
- FinanceDataReader로 최근 거래량 데이터 수집
- 전일 대비 2배 이상 급등 종목 자동 감지 및 표시

### `reportAgent` — 리포트 포맷터
- 4개 에이전트 결과를 텔레그램 HTML 메시지 5개로 조립
- 4,096자 분량 제한 자동 처리

### `dbAgent` — 분석 이력 저장
- asyncpg 커넥션 풀로 PostgreSQL에 비동기 저장
- 종목코드·날짜 인덱스로 이력 조회 최적화

---

## 텔레그램 수신 예시

**메시지 1**
```
📊 주식 스크리너 결과 (23종목 통과)
필터: PER≤15 / PBR≤1.5 / ROE≥10%

    Name  PER   PBR   ROE Market
  삼성전자  12.3  1.2  15.4  KOSPI
    ...
```

**메시지 2**
```
📈 [재무 분석]
• 삼성전자: PER 12.3으로 업종 평균 대비 저평가 구간...
📝 종합 요약: 전반적으로 제조업 중심의 저PBR 종목이 다수 포함되어...
```

**메시지 3 · 4 생략 (추세·뉴스 분석)**

**메시지 5**
```
📊 [거래량 분석]
• 삼성전자 [➡ 보통]: 전일 대비 1.2배 (+20%)
• OO전자 [🔥 급등]: 전일 대비 3.1배 (+210%)
📊 거래량 요약: 5개 종목 중 1개 급등 감지
```

---

## 실행 방법

### 1. 환경변수 설정

`.env.example`을 복사하여 `.env` 파일을 생성합니다.

```bash
cp .env.example .env
```

| 키 | 설명 | 예시 |
|----|------|------|
| `ANTHROPIC_API_KEY` | Claude API 키 | `sk-ant-...` |
| `TELEGRAM_BOT_TOKEN` | 텔레그램 봇 토큰 | `123456:ABC...` |
| `TELEGRAM_CHAT_ID` | 수신 채팅 ID | `-1001234567890` |
| `DATABASE_URL` | PostgreSQL 접속 URL | `postgresql://user:pw@localhost/db` |
| `GEMINI_API_KEY` | Gemini API 키 (코드 리뷰용) | `AIza...` |
| `SCHEDULE_HOUR` | 실행 시각 (시, KST) | `9` |
| `SCHEDULE_MINUTE` | 실행 시각 (분) | `30` |
| `PER_MAX` | PER 상한 필터 | `15` |
| `PBR_MAX` | PBR 상한 필터 | `1.5` |
| `ROE_MIN` | ROE 하한 필터 (%) | `10` |

### 2. Docker로 DB 실행

```bash
# DB만 띄우고 앱은 로컬 실행 (개발 권장)
docker compose up db -d

# 앱 + DB 전체 Docker 실행
docker compose up --build
```

### 3. 가상환경 설치 및 서버 실행

```bash
# 가상환경 생성 및 활성화
python -m venv venv
source venv/bin/activate       # Linux/Mac
# venv\Scripts\activate        # Windows

# 패키지 설치
pip install -r requirements.txt

# 서버 실행
uvicorn app.main:app --reload --port 8000
```

### 4. 수동 실행 (테스트)

```bash
# 스케줄 대기 없이 즉시 스크리닝 실행
curl -X POST http://localhost:8000/run

# 헬스 체크
curl http://localhost:8000/health
```

---

## 개발 과정

### 1단계 — 단일 에이전트 MVP

FastAPI + APScheduler로 기본 골격을 잡고, 단일 에이전트가 스크리닝 결과를 Claude API에 전달해 코멘트를 생성하는 단순 구조로 시작했습니다.

- FinanceDataReader로 KOSPI/KOSDAQ 종목 수집
- PER/PBR/ROE 필터링
- Claude API 단일 호출 → 텔레그램 발송

### 2단계 — 오케스트레이터 + 멀티 에이전트

분석 관점을 재무/추세/뉴스/거래량으로 분리하고, 오케스트레이터가 4개 에이전트를 병렬로 지휘하는 구조로 리팩토링했습니다.

- `asyncio.gather()`로 4개 에이전트 동시 실행
- 네이버 증권 API 연동으로 실시간 뉴스 감성 분석 추가
- FinanceDataReader 거래량 이상 감지 로직 구현
- PostgreSQL 저장으로 분석 이력 관리

### 3단계 — 코드 품질 고도화

- asyncpg 커넥션 풀링으로 DB 성능 개선
- `pydantic-settings`로 환경변수 타입 안전 관리
- camelCase 컨벤션 통일 및 타입 힌트 전수 적용
- Gemini API 코드 리뷰 자동화 (`services/geminiReview.py`)

---

## 향후 계획

- **동적 필터 조정**: 오케스트레이터가 시장 상황에 따라 PER/PBR/ROE 기준을 자동으로 조정
- **에이전트 간 피드백 루프**: 뉴스 감성이 부정적인 종목을 재무 분석 에이전트가 재평가하는 상호 조율 구조 도입
- **서브에이전트 확장**: 섹터별 심층 분석, 해외 증시 연동, 공시 정보 수집 에이전트 추가
- **백테스팅**: 스크리닝 결과의 수익률 추적 및 필터 조건 최적화
- **웹 대시보드**: 분석 이력 조회 및 수익률 시각화 UI

---

## 프로젝트 구조

```
stockScreener/
├── Dockerfile
├── docker-compose.yml
├── app/
│   ├── main.py          # FastAPI 앱, APScheduler 등록
│   ├── screener.py      # FinanceDataReader 기반 종목 필터링
│   ├── notifier.py      # 텔레그램 메시지 발송
│   └── config.py        # pydantic-settings 환경변수 관리
├── agents/
│   ├── orchestrator.py  # 4개 에이전트 병렬 실행 조율
│   ├── screenerAgent.py # 재무 지표 분석 (Claude API)
│   ├── chartAgent.py    # 추세·모멘텀 분석 (Claude API)
│   ├── newsAgent.py     # 뉴스 감성 분석 (Claude API)
│   ├── volumeAgent.py   # 거래량 이상 감지
│   ├── reportAgent.py   # 텔레그램 메시지 포맷터
│   ├── dbAgent.py       # PostgreSQL 저장 (asyncpg)
│   └── stockUtils.py    # 종목코드 매핑 유틸리티
├── services/
│   └── geminiReview.py  # Gemini API 코드 리뷰 자동화
├── .env.example
└── requirements.txt
```

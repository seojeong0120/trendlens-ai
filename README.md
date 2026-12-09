# TrendLens AI

최신 검색 트렌드와 업종별 뉴스를 기반으로 브랜드 맞춤형 마케팅 전략 및 SNS 콘텐츠를 생성하고, 추천 근거와 출처를 함께 제공하는 AI 마케팅 어시스턴트

- 서비스: https://trendlens-ai.netlify.app
- Backend: https://trendlens-ai-8pfg.onrender.com
- GitHub: https://github.com/seojeong0120/trendlens-ai
- 사용자 확인: Netlify·Render에서 핵심 전략 생성이 정상 동작합니다.

## 문제 정의 및 해결책

### 문제 정의

마케팅에서 가장 중요한 것은 트렌드를 따라가는 능력이라고 생각하는데, 트렌드가 빠르게 변화하는 요즘 트렌드를 빠르게 수집하고 분석해서 마케팅 전략을 세우는 것이 어려워지고 있다. 특히 소규모 브랜드와 소상공인은 트렌드를 직접 탐색하고, 그중 자신의 브랜드에 적합한 트렌드를 판단한 뒤 실제 콘텐츠로 기획할만한 시간과 전문성이 충분하지 않고 전문 마케터를 두기 어려운 상황인 경우도 많다. 그래서 트렌드를 뒤늦게 발견하거나, 유행하는 콘텐츠를 따라하기만 해서 브랜드와 맞지 않는 마케팅을 진행하기 쉽다.

### 해결책

최신 검색 트렌드와 업종별 뉴스를 기반으로 브랜드 맞춤형 마케팅 전략 및 SNS 콘텐츠를 생성하고, 추천 근거와 출처를 함께 제공하는 AI 마케팅 어시스턴트, **TrendLens AI**.

### 핵심 기능

브랜드명, 업종, 브랜드 설명, 타겟 고객, 마케팅 목표, SNS 채널을 입력하면 Google Trends RSS와 Google News RSS에서 최신 데이터를 수집·전처리하고 Groq API의 GPT-OSS-20B로 브랜드 관련성을 분석합니다. 최대 3개의 전략, 콘텐츠 아이디어, 게시 문구, 해시태그를 실제 출처와 함께 제공합니다.

수집한 출처에 부여한 `source_id`와 AI 추천 결과를 서버에서 매핑하고, JSON Schema·Pydantic 및 게시 문구 품질 검증으로 미확인 정보를 사실처럼 제시할 위험을 줄입니다. 관련 근거가 부족하면 추천하지 않으며, 생성된 콘텐츠를 복사해 활용할 수 있습니다.

현재 MVP에는 로그인, 결제, 이미지 생성, SNS 자동 게시 기능은 포함하지 않습니다.

## 아키텍처와 기술

```mermaid
flowchart LR
    U[HTML/CSS/Vanilla JS · Netlify] -->|POST /api/recommend| B[FastAPI / Uvicorn · Render Free]
    B --> T[Google Trends KR RSS]
    B --> N[Google News RSS]
    B --> G[Groq · openai/gpt-oss-20b]
    B --> V[Pydantic · 출처 ID / 개별 품질 검증]
    V --> U
    U -->|GET insert · 고정 필드| A[Google Apps Script]
    A --> S[접근 제한된 Google Sheets]
```

| 구분 | 기술·선택 이유 |
|---|---|
| Frontend | 기존 HTML/CSS/Vanilla JS 유지, 프레임워크·빌드 단계 없음 |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| 외부 수집 | httpx, defusedxml, API 키가 필요 없는 두 RSS |
| LLM | 공식 Groq Python SDK, JSON Schema Structured Outputs |
| 상태 | 5분 메모리 캐시·프로세스별 요청 제한, DB 없음 |
| 운영 | Netlify + Render Free, 기존 Apps Script + Sheets 기록 |
| 테스트 | pytest·HTTP mock, 별도 설치하는 Playwright + Chrome |

OpenAI API와 네이버 검색 API는 사용하지 않습니다. 무료 티어 MVP를 위해 Groq와 공개 RSS를 선택했습니다. 모델 ID의 `openai/`는 Groq에서 제공하는 모델 이름의 일부이며 OpenAI API 키를 사용한다는 뜻이 아닙니다. 무료 사용량은 무제한이 아닙니다.

## 디렉터리

```text
frontend/
  index.html, analysis.html       랜딩·입력·결과 화면
  css/style.css, analysis.css     기존 반응형 디자인
  js/config.js                   로컬/운영 Backend URL
  js/analysis.js                 요청·렌더링·복사·행동 이벤트
  js/analytics.js                ID·유입·고정 필드 GET 기록
  js/legacy.js                   기존 랜딩 핸들러·피드백 호환
backend/
  main.py                        엔드포인트·CORS·요청 제한
  schemas.py                     API 및 strict AI 스키마
  trend_collector.py             두 RSS·전처리·캐시
  marketing_agent.py             단일 Groq 호출·출처 매핑
  content_quality.py             한국어·문구 검증·안전한 대체
  verify_groq.py                 명시적으로 실행하는 실제 1회 검증
  requirements.txt, .env.example, Procfile
  tests/                         기본 mock·선택적 실제 RSS 테스트
tests/
  browser.cjs, landing.cjs        기존 화면 회귀 테스트
  analytics.cjs                  행동·유입·실패 독립성 브라우저 테스트
  analytics-transport.cjs         GET/JSON 계약·JSONP 거절 테스트
docs/DEVELOPMENT_HISTORY.md       과거 개발·검증 기록 (현재 설정 안내 아님)
netlify.toml
```

## 평가자용 실행 가이드 (Quick Start)

### 1. 실행 환경 준비

- Python 3.12 권장 (기존 개발 환경 Python 3.9 이상)
- Git, 인터넷 연결, 최신 Chrome 등 웹 브라우저
- Groq API 키 1개 (RSS에는 별도 키 불필요)
- Node.js는 선택적 브라우저 테스트에만 필요합니다.

설치 없이 확인하려면 [평가용 운영 서비스](https://trendlens-ai.netlify.app/analysis.html?utm=qa&campaign=test)를 엽니다. 평가 세션은 `campaign=test`로 구분합니다.

Render 무료 서버가 절전 상태이면 첫 요청이 지연될 수 있습니다. 최대 180초 기다려 주세요.

### 2. 저장소 다운로드 및 의존성 설치

macOS / Linux 터미널:

```bash
git clone https://github.com/seojeong0120/trendlens-ai.git
cd trendlens-ai
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp -n backend/.env.example backend/.env
```

Windows PowerShell (저장소 루트에서):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
```

### 3. 환경변수 설정

[Groq Console](https://console.groq.com/keys)에서 API 키를 발급받고 `backend/.env` 파일을 편집합니다.

```dotenv
GROQ_API_KEY=여기에_발급받은_키
GROQ_MODEL=openai/gpt-oss-20b
ALLOWED_ORIGINS=http://localhost:5500,http://127.0.0.1:5500
DAILY_REQUEST_LIMIT=100
```

실제 키는 저장소에 포함하지 않습니다. OpenAI API 키는 필요하지 않습니다. CORS에는 정확한 origin을 쉼표로 구분하고 경로나 끝 슬래시를 넣지 않습니다. 일일 한도는 앱 자체 설정입니다. 환경변수 변경 후 서버를 재시작합니다.

### 4. 백엔드와 프론트엔드 실행

두 터미널 모두 저장소 루트(trendlens-ai)에서 실행합니다.

터미널 1 — 백엔드:

```bash
.venv/bin/python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

터미널 2 — 프론트엔드:

```bash
.venv/bin/python -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

Windows에서는 위 명령의 `.venv/bin/python`을 `.\.venv\Scripts\python.exe`로 바꿉니다.

- 서비스: http://127.0.0.1:5500/?utm=qa&campaign=test
- API 상태: http://127.0.0.1:8000/health
- Swagger API 문서: http://127.0.0.1:8000/docs

health의 configured가 true인지 확인합니다. 이는 키와 모델 설정 존재 여부이며 실제 인증 성공을 보장하지 않습니다. HTML 파일을 직접 열지 않습니다. 종료는 각 터미널에서 Ctrl+C를 누릅니다.

### 5. 평가용 사용자 시나리오 — 친환경 의류 브랜드 RE:WEAR

**상황:** 친환경 의류 브랜드를 운영하는 A씨는 신규 고객을 확보하기 위해 최신 트렌드를 활용한 SNS 마케팅을 기획하려고 합니다. 그러나 매일 트렌드를 탐색하고 브랜드에 적합한 전략을 수립하는 데 어려움을 겪습니다.

A씨는 TrendLens AI에서 다음 정보를 입력합니다. 아래 입력 예시는 구글폼에 제출한 코어기술 시나리오의 친환경 의류 브랜드를 기준으로 구성했습니다.

| 입력 항목 | 예시 |
|---|---|
| 브랜드명 | RE:WEAR |
| 업종 또는 판매 제품 | 패션 / 의류 |
| 브랜드 설명 | 재활용 원단과 친환경 소재를 활용하여 에코백, 티셔츠, 데일리 의류를 제작하는 패션 브랜드입니다. 미니멀한 디자인과 지속 가능한 소비를 지향하며 온라인 스토어를 중심으로 운영합니다. |
| 타겟 고객 | 환경 문제와 가치 소비에 관심이 많고 트렌디한 패션을 선호하는 20~30대 대학생 및 직장인 |
| 마케팅 목표 | 신규 고객 유입 |
| SNS 채널 | Instagram |

**사용 절차**

1. 4단계의 로컬 서비스 링크(`campaign=test` 포함)에 접속하고 분석 화면으로 이동합니다.
2. 표에 있는 여섯 항목을 입력한 뒤 **전략 생성** 버튼을 누릅니다.
3. 백엔드가 Google Trends RSS 및 Google News RSS에서 최신 검색 트렌드·업종 뉴스를 수집하고, 최근 7일 필터링·중복 제거·유효성 검사를 수행합니다.
4. Groq API의 GPT-OSS-20B가 수집된 근거와 브랜드 정보를 비교하여 연관성을 분석하고, 마케팅 목표·채널에 맞는 전략, 콘텐츠 아이디어, 게시 문구와 해시태그를 생성합니다.
5. 서버는 `source_id`를 이용해 AI 추천 결과를 실제 수집 출처에 연결하고, JSON Schema·Pydantic 및 미확인 가격·혜택 표현에 대한 검증을 수행합니다.
6. A씨는 실제 출처와 함께 추천 전략을 확인하고, 게시 문구를 복사해 마케팅 기획에 활용할 수 있습니다.

**기대 결과:** 트렌드 탐색 → 브랜드 적합성 판단 → 전략 수립 → SNS 콘텐츠 초안 작성까지 한 화면에서 연결됩니다. 실시간 RSS 상태에 따라 추천 항목은 달라질 수 있고, 충분한 근거가 없으면 추천 결과가 비어 있을 수 있습니다. 기사 출처가 제공되더라도 최종 게시 전에 운영자가 사실관계와 상품 정보를 검토해야 합니다.

### 6. API 직접 실행 (선택)

1. 백엔드를 실행한 상태에서 [Swagger UI](http://127.0.0.1:8000/docs)를 엽니다.
2. `POST /api/recommend`를 펼치고 **Try it out**을 누릅니다.
3. 요청 본문에 아래 RE:WEAR 예시를 붙여넣고 **Execute**를 누릅니다.

```json
{
  "brand_name": "RE:WEAR",
  "industry": "패션 / 의류",
  "brand_description": "재활용 원단과 친환경 소재를 활용하여 에코백, 티셔츠, 데일리 의류를 제작하는 패션 브랜드입니다. 미니멀한 디자인과 지속 가능한 소비를 지향하며 온라인 스토어를 중심으로 운영합니다.",
  "target_audience": "환경 문제와 가치 소비에 관심이 많고 트렌디한 패션을 선호하는 20~30대 대학생 및 직장인",
  "marketing_goal": "신규 고객 유입",
  "channel": "Instagram"
}
```

응답 본문에서 `recommendations`와 `message`를 확인합니다. 실제 생성은 Groq 사용량을 소모합니다.

### 7. 실행 오류 해결

| 증상 | 확인 방법 |
|---|---|
| configured=false / 503 설정 오류 | backend/.env의 키와 모델 확인, 서버 재시작 |
| 422 입력 오류 | 필수 항목, 글자 수 및 목표·채널 선택값 확인 |
| 502 AI 분석 실패 | 브랜드 설명을 간결하게 작성하고 잠시 후 재시도. 서버 로그의 groq_failed 유형 확인 |
| 429 요청 제한 | Retry-After 또는 Groq 계정 한도 확인 후 대기 |
| 504 / 응답 지연 | 인터넷 연결 및 외부 API 상태 확인. 운영 첫 요청은 Render 기동 대기 |
| CORS / 연결 실패 | 두 서버 실행 여부, 포트 8000/5500, ALLOWED_ORIGINS 확인 |
| 추천 없음 | 오류가 아닌 정상 빈 결과일 수 있음. 업종과 목표를 구체화 |
| 편집용 초안 | 대괄호 확인 항목을 실제 제공 정보로 수정 후 사용 |

핵심 기능 실행에는 Google Sheets 소유권이나 Apps Script 설정 변경이 필요하지 않습니다. 기존 행동 기록 엔드포인트로 테스트 이벤트가 전송될 수 있으므로 반드시 campaign=test 링크를 사용합니다. 기록 실패는 전략 생성에 영향을 주지 않습니다.

## API 명세

`GET /health`는 `{"status":"ok","configured":true}` 형식입니다. configured는 키·모델 변수 존재 여부일 뿐 실제 Groq 인증/생성 성공 보장이 아닙니다. 기본 `/` 페이지는 구현하지 않아 404가 정상입니다.

`POST /api/recommend` 예:

```json
{
  "brand_name": "신촌 디저트 카페",
  "industry": "카페 및 디저트",
  "brand_description": "수제 케이크와 시즌 음료를 판매하는 카페",
  "target_audience": "20대 대학생",
  "marketing_goal": "신규 고객 유입",
  "channel": "Instagram"
}
```

모든 필드는 필수이며 앞뒤 공백을 제거합니다. 브랜드명 100자, 업종 150자, 설명 1000자, 타겟 300자 제한입니다. 목표는 신규 고객 유입/브랜드 인지도 향상/제품 홍보/매출 증가, 채널은 Instagram/X/YouTube Shorts/Blog입니다.

응답: `recommendations`, `message`, `warnings`, `collected_count`. 각 추천에는 다음이 있습니다.

- `evidence`: source_id, keyword, title, summary, url, source, published_at, collected_at
- `relevance`, `reason`, `strategy`, `content_format`, `content_idea`, `caption`, `hashtags`
- 선택적 `caption_status`: original/replaced/unavailable, 기본 original
- 선택적 `caption_notice`: 한국어 수정 안내, 기본 null

핵심 필드가 부적합한 추천만 제외합니다. 문구만 문제면 동일 검증을 통과하는 고정 편집용 초안으로 바꾸고 replaced 안내를 표시합니다. 대체도 실패하면 caption은 빈 문자열, 상태는 unavailable이며 복사 버튼을 표시하지 않습니다. 거절한 원문 문구를 응답에 남기지 않습니다.

| 응답 | 의미 |
|---|---|
| 200 + 추천 | 정상 또는 부분 성공. 편집용 초안 안내 확인 필요 |
| 200 + 빈 배열 | 관련성·품질 기준을 충족하는 추천 없음 |
| 422 | 입력 검증 실패 |
| 429 | 앱 또는 Groq 한도 초과, 가능한 경우 Retry-After 제공 |
| 503 | 수집 전체 실패 또는 키·모델·인증 설정 문제 |
| 502 | 외부 API/구조화 응답 형식 오류·거부·중단 |
| 504 | Groq 타임아웃 |

외부 예외 원문·키·입력을 사용자에게 반환하지 않습니다. 일부 문구의 품질 실패와 외부 서비스 실패를 구분합니다.

## 실제 근거와 응답 신뢰성

[Google Trends KR RSS](https://trends.google.com/trending/rss?geo=KR)는 급상승 검색 후보이고, [Google News RSS](https://news.google.com/rss/search?q=%EC%B9%B4%ED%8E%98%20%ED%8A%B8%EB%A0%8C%EB%93%9C%20when%3A7d&hl=ko&gl=KR&ceid=KR%3Ako)는 업종 관련 보도입니다. 뉴스 노출은 검색량 증가의 증거가 아닙니다.

- 최근 7일 항목을 검토하고 URL·날짜·HTML·민감 주제·중복을 처리해 최대 20개 후보를 구성합니다. RSS별 12초 timeout, 업종별 정상 결과의 5분 메모리 캐시를 사용합니다. 한 소스 실패 시 정상 소스로 진행하고 경고를 표시합니다. 모두 실패하면 가상 데이터 대신 오류를 반환합니다.
- 수집 때 source_id를 생성합니다. Groq는 제공된 ID만 선택하고 서버가 실제 관측 데이터로 출처를 조립합니다. 미등록/중복 ID·부적합·민감 추천은 제외하고 최종 최대 3개를 반환합니다.
- 공식 Groq SDK의 비동기 create와 strict JSON Schema를 사용하고 Pydantic으로 다시 검증합니다. 모든 생성 필드에 한국어를 요구하며 영어 구문·문자 비중을 검사합니다. 브랜드·플랫폼·통용 영문 용어는 허용합니다. 원문 기사 제목과 출처는 번역하지 않습니다.
- 검색 트렌드 카드는 실제 검색 키워드, 뉴스 카드는 실제 기사 제목을 사용합니다. 중복 설명은 제거하고 없는 요약을 만들지 않습니다. Google News 경유 링크는 경유임을 표시합니다. Trends 시각은 트렌드 항목의 시각으로 기사 발행일과 다를 수 있습니다.
- 전략/아이디어에서는 새로운 실행안을 제안할 수 있지만 게시 문구는 실제 제공 정보만 확정 사실로 사용합니다. 미확정 금액·혜택 등 명확한 위험을 검사하고 필요하면 중립 초안으로 대체합니다. 초안과 [확인 항목]은 실제 정보로 수정해야 합니다.
- 외부 기사와 사용자 입력을 신뢰할 수 없는 데이터로 취급합니다. 출처 확인은 사실 전체의 검증을 뜻하지 않습니다. 기사 전문을 읽지 않으며 프롬프트 주입·민감 주제·상품명·혜택의 모든 의미를 탐지하지 못합니다. 게시 전 사람이 확인해야 합니다.

요청당 Groq 호출은 최대 1회, timeout 45초, SDK 자동 재시도 0회, 최대 출력 3500토큰입니다. 입력 후보의 제목/설명 길이도 제한합니다. 번역·자동 재생성·유료 대체 API 호출은 없습니다. Groq 429 대기 시간을 전달하고 프로세스 내 재호출을 억제합니다.

## 사용자 행동 데이터

### 저장 구조와 전송

기존 Web App URL은 `frontend/js/analytics.js`에 유지합니다. 요청은 GET의 `action=insert`, `table`, URL 인코딩한 JSON `data` 세 파라미터이며 callback 파라미터나 JSONP script 실행은 없습니다. 브라우저 fetch의 cors/credentials=omit/cache=no-store/개별 keepalive 옵션을 사용합니다.

| 시트 | 컬럼 순서 |
|---|---|
| visitors | id, landingUrl, ip, referer, time_stamp, utm, device, campaign |
| events | id, event, time_stamp, utm, campaign |
| feedback | id, email, advice, time_stamp |

기존 데이터·컬럼 순서를 유지하고 campaign은 visitors H, events E입니다. 이전 읽기 전용 확인에서 두 헤더가 존재했습니다. feedback은 변경하지 않습니다.

사용자 확인 결과 Apps Script Insert는 헤더를 동적으로 읽고 prepareRow로 매핑하므로 별도 행 변환 어댑터는 필요 없어 제거했습니다. 사용자가 기존 배포를 다음 정책으로 갱신합니다: insert만 허용, 세 테이블·아홉 이벤트 허용 목록, campaign 누락 시 빈 값, JSON 응답, 조회/수정/삭제 차단, 수식 삽입 방어, LockService 쓰기 보호. 실제 수정 코드를 에이전트가 실행·배포하거나 운영 저장을 검증한 것은 아닙니다.

수집기는 HTTP 성공 후 **JSON 객체**를 읽습니다. `{ "success": true }`, `{ "ok": true }`, `{ "result": "success" }` 같은 객체와 호환되며 특정 성공 키 하나를 필수로 강제하지 않습니다. `success:false`, `ok:false`, status/result=error 또는 error 값은 실패 처리합니다. JSONP·HTML·배열·깨진 JSON은 거절하고 실행하지 않습니다. Apps Script는 행 저장을 완료한 다음 최소 JSON 메타데이터(권장 `{ "success": true }`)만 반환하고 feedback 내용·이메일·전체 행을 반환하지 마세요. **유효한 JSON을 수신했다는 사실이 DB 저장 성공의 독립적인 증명은 아닙니다.** 실제 응답·저장·CORS는 운영 test 캠페인으로 확인해야 합니다.

### 이벤트 정의

| 이벤트 | 기록 시점 |
|---|---|
| hero_cta | 기존 랜딩 hero 버튼 클릭 |
| strategy_click | 기존 랜딩 전략 CTA 클릭 |
| early_access | 피드백 전송의 HTTP/JSON 실패 검사를 통과한 뒤 |
| analysis_view | 분석 페이지 로드. 재방문·새로고침도 기록 |
| generate_click | 필수값 검증을 통과한 생성 시도 시작 |
| generate_success | 추천 카드가 1개 이상 정상 렌더링되고 안내 표시까지 완료 |
| generate_empty | API 성공 + 빈 추천 배열의 Empty State 표시 |
| generate_error | HTTP/네트워크/타임아웃/JSON·결과 구조/렌더링/설정 실패 |
| copy_click | 클립보드 쓰기 성공 후. 실패·미제공 문구는 제외 |

유효하지 않은 입력과 처리 중 중복 제출은 시작 이벤트를 만들지 않습니다. 시도당 success/empty/error 중 하나만 선택하며 HTTP 200만으로 성공을 판정하지 않습니다. 설정 오류는 유효 입력 후 click/error를 기록하되 API에 보내지 않습니다. 편집용 초안·문구 없는 카드도 전략이 유효하면 success입니다. copy는 초안 복사도 포함하며 실제 게시/사용을 입증하지 않습니다. 현재 스키마는 복사한 문구의 상태나 요청 ID를 저장하지 않습니다.

### ID와 캠페인

기존 6자리 user 쿠키와 180일/path=/SameSite=Lax를 유지합니다. 같은 브라우저의 페이지 이동·반복 행동은 같은 ID로 기록하며 캠페인이 바뀌어도 ID를 바꾸지 않습니다. 내부 링크와 sessionStorage로 utm/campaign을 유지합니다. 새 URL에 둘 중 하나라도 명시되면 쌍으로 갱신합니다. utm만 새로 오면 이전 campaign은 빈 값으로, campaign만 오면 utm은 direct로 바뀝니다. 라벨은 문자·숫자·밑줄·점·하이픈 1~80자로 제한합니다.

```text
운영 확인: https://trendlens-ai.netlify.app/?utm=qa&campaign=test
홍보 예시: https://trendlens-ai.netlify.app/?utm=everytime&campaign=final_launch
```

### 개인정보·실패 처리

visitors/events는 고정 필드만 보냅니다. 브랜드·타겟·입력·AI 결과·키·이메일·의견을 행동 로그에 넣지 않습니다. IP는 조회하지 않고 not_collected를 유지합니다. landingUrl은 경로와 유입 라벨만, referer는 origin만 남겨 query/hash 등의 민감 값을 제외합니다. 이메일/의견은 사용자의 별도 제출에 한해 기존 feedback 네 필드로만 전송합니다. GET 계약상 피드백 값은 요청 URL에 포함되므로 로그/조회 권한에 주의해야 합니다.

Sheets는 **일반 액세스 제한됨**으로 관리하고 필요한 담당자만 초대하세요. 과거 점검에서 링크 소유자 전원 편집 권한이 발견됐지만 현재 변경 여부를 이 작업에서 재확인하지 않았습니다. 탭 숨김은 접근 통제가 아닙니다. 소유자 권한으로 실행하는 웹 앱과 private Sheet를 구분하고 익명 요청에 feedback 조회를 허용하지 마세요.

수집 오류는 생성·복사에 전파하지 않습니다. 활성 페이지에서 수집 요청은 8초 timeout이며 자동 재전송·주기적 수집은 없습니다. keepalive는 개별 Google 기록 요청을 위한 것으로 Render 서버를 계속 깨우지 않습니다. 차단기·오프라인·CORS·서비스 한도·탭 종료로 누락될 수 있습니다. 같은 초의 반복 이벤트도 캐시를 쓰지 않고 전송하지만 서버의 정확히 한 번 저장은 보장하지 않습니다.

## XyZ 가설 및 결과

기존 프로토타입 방문자 중 20%를 초과하는 방문자 ID가 전략 관련 버튼(strategy_click)을 클릭한다는 초기 관심도 가설을 탐색적으로 검정했습니다. 2026-12-08 조회 기준 캠페인 미지정 기존 데이터의 고유 방문 ID 72개 중 17개가 클릭하여 관측률은 23.61%입니다. 단측 정확 이항검정(H0: p ≤ 0.20, H1: p > 0.20, 유의수준 0.05)의 p-value는 약 0.2622로 귀무가설을 기각하지 못했습니다. 기존 데이터 확인 후 재설정한 탐색적 가설이며, 쿠키 ID는 실제 사람 수와 다르고 내부 테스트 혼입 가능성이 있습니다. 클릭은 실제 마케팅 효과나 만족도를 증명하지 않습니다. 개인정보는 공개하지 않습니다.

## XyZ 가설과 퍼널 분석

모집 기간·채널·기준 X를 사전에 정합니다. 예: 'Y=final_launch의 everytime 랜딩 방문 브라우저 중 X% 이상이 Z=전략을 확인한 후 복사 버튼을 사용한다.' 실제 X·표본이 주어지지 않았으므로 p값이나 가설 채택/기각을 만들어내지 않습니다.

1. campaign=test를 제외하고 final_launch·채널·기간으로 코호트를 정합니다. 과거 campaign 빈 값을 새 홍보로 소급 추정하지 않습니다.
2. 원시 행동 횟수와 ID 기준 고유 브라우저 수를 구분합니다. 반복 행을 삭제하지 않고 전환율에서만 중복 제거합니다.
3. 랜딩 → analysis_view → generate_click → generate_success → copy_click을 봅니다. 단계별 분모는 이전 단계 도달 ID, 전체 분모는 랜딩 코호트입니다. empty/error는 별도 진단합니다. hero/strategy CTA는 다른 링크·직접 진입이 있으므로 필수 단계로 강제하지 않습니다.
4. 직접 분석 페이지에 들어오면 visitors가 없을 수 있으므로 analysis_view 기반 코호트로 별도 분석합니다.

visitors/events만 비공개로 내보낸 뒤 적용할 간단한 ID 집계 예:

```python
cohort = {r['id'] for r in visitors if r['id'] and
          r['campaign'] == 'final_launch' and r['utm'] == 'everytime'}
previous = cohort
for stage in ['analysis_view', 'generate_click', 'generate_success', 'copy_click']:
    ids = {r['id'] for r in events if r['campaign'] == 'final_launch'
           and r['utm'] == 'everytime' and r['event'] == stage}
    reached = previous & ids
    step_rate = len(reached) / len(previous) if previous else None
    overall_rate = len(reached) / len(cohort) if cohort else None
    previous = reached
```

기간 필터를 추가하고, 엄밀한 순서 퍼널에는 같은 ID/캠페인의 시각을 정렬해 이전 단계 이후 행동만 인정합니다. time_stamp는 기존 브라우저 로컬 시각이므로 기기 시계·시간대에 영향을 받으며 request_id가 없어 동시 탭/개별 요청을 완전히 짝짓지 못합니다. ID는 사람 수가 아니며 쿠키 삭제·차단·기기 변경·충돌·봇·조작의 영향이 있습니다. 동일 ID가 여러 캠페인에 속할 수 있어 독립 실험군으로 간주하면 안 됩니다.

n=코호트 고유 ID, k=순서 조건을 만족한 복사 전환 ID, k/n 및 표본 수·기간·모집 채널·누락 가능성을 보고합니다. 작은 표본은 이항 기반 구간/정확검정을 검토하며 기준 p0=X/100·단측/양측을 사전에 정합니다. 편의 모집 채널 차이를 인과 효과로 단정하지 않습니다. 발표에는 집계 수치만 사용하고 feedback 이메일·의견·개별 ID·원시 방문 기록은 공개하지 않습니다. 피드백 전환은 early_access로 분석할 수 있습니다.

## 배포

### Render

- 저장소: seojeong0120/trendlens-ai, 브랜치 main, 기존 자동 배포 유지
- Instance: Free, Root Directory: `backend`
- Build: `pip install -r requirements.txt`
- Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Health Check: `/health`

```dotenv
GROQ_API_KEY=실제_Groq_키
GROQ_MODEL=openai/gpt-oss-20b
ALLOWED_ORIGINS=https://trendlens-ai.netlify.app
DAILY_REQUEST_LIMIT=100
```

환경변수는 Render에만 넣습니다. [Render Free 문서](https://render.com/docs/free)에 따르면 일정 시간(약 15분) 유휴 후 절전되며 기동에 약 1분이 걸릴 수 있습니다. 프론트엔드는 지연을 안내하고 한 POST를 최대 180초 기다립니다. 자동 LLM 재호출·Render keep-alive는 없습니다. 무료 인스턴스 시간·대역폭·빌드 제한은 Dashboard에서 확인하세요.

앱은 IP별 분당 5회, 프로세스 전체 시간당 60회, 동시 3개, 최근 24시간 DAILY_REQUEST_LIMIT를 적용합니다. 실패 요청도 예산 일부를 소모합니다. 메모리 상태는 재시작·절전 시 초기화되고 worker/복제본 간 공유되지 않습니다. 프록시에서 IP가 합쳐질 수 있으며 임의 X-Forwarded-For는 신뢰하지 않습니다. Groq RPM/RPD/TPM/TPD는 별개이며 [계정 한도](https://console.groq.com/settings/limits)에서 확인합니다.

### Apps Script 및 Netlify 적용 순서

1. 사용자가 Apps Script를 강화 정책으로 수정하고 [기존 배포를 새 버전으로 갱신](https://developers.google.com/apps-script/concepts/deployments)합니다. 기존 배포 ID를 유지하면 Web App URL을 바꾸지 않아도 됩니다. 저장 후 JSON만 반환하고 익명 데이터 조회·변경·삭제를 차단합니다.
2. Sheets 일반 공유 제한, 실행 사용자·접근 권한, visitors H/events E의 campaign 헤더를 확인합니다. feedback 순서는 그대로 유지합니다. 별도 행 변환 어댑터는 필요 없습니다.
3. Netlify 기존 프로젝트에서 저장소 seojeong0120/trendlens-ai, Production branch main, Base directory 빈 값, Publish directory `frontend`, Build command 빈 값을 확인합니다. netlify.toml 및 기존 자동 배포 설정은 유지합니다. 필요하면 배포 상태를 확인하고 새로고침합니다.
4. 운영 API URL은 config.js에 Render 주소로 설정되어 있습니다. localhost/127.0.0.1은 기존 8000 포트를 사용합니다. Netlify에 Groq 키를 넣지 않습니다.
5. 먼저 campaign=test로 실제 visitors/events/feedback 저장, campaign·ID 유지, 명시적 서버 실패 안내와 전환 이벤트를 확인합니다. 전략 생성 테스트는 Groq 사용량이 발생하므로 필요한 횟수로 제한합니다. 실제 테스트 행은 분석에서 제외합니다.
6. 두 서비스와 Apps Script 호환성·저장을 확인한 후에만 final_launch 홍보를 시작합니다.

프론트엔드 JSON 파싱이 먼저 배포되고 Apps Script가 아직 JSONP를 반환하면 기록을 성공으로 간주하지 않습니다. 핵심 전략 생성은 독립적으로 동작하지만 feedback은 실패 안내가 나올 수 있으므로 Apps Script 갱신을 먼저 확인하세요.

## 테스트와 검증 범위

```bash
RUN_LIVE_TESTS=0 .venv/bin/python -m pytest backend/tests -q
node tests/analytics-transport.cjs
for js_file in frontend/js/*.js tests/*.cjs; do node --check "$js_file" || exit 1; done
```

정적 서버(5500)를 실행하고 테스트 도구를 별도 임시 폴더에 설치합니다.

```bash
npm install --prefix /tmp/trendlens-browser playwright --no-audit --no-fund
NODE_PATH=/tmp/trendlens-browser/node_modules node tests/analytics.cjs
NODE_PATH=/tmp/trendlens-browser/node_modules node tests/browser.cjs
NODE_PATH=/tmp/trendlens-browser/node_modules node tests/landing.cjs
```

클립보드 테스트는 순차 실행합니다. macOS Chrome 기본 경로를 사용하며 분석/수집 테스트는 CHROME_PATH도 지원합니다. 모든 Apps Script·전략 요청은 mock하여 실제 Sheets/LLM에 보내지 않습니다.

현재 로컬 검증: 백엔드 136개 통과(선택적 RSS 2개 제외), JS 8개 문법 검사, 데스크톱 1280px·모바일 390px/UA의 ID·유입 갱신·반복 행동·독점 결과 이벤트·복사 성공·개인정보 최소화·기록 실패 독립성, 기존 화면/180초 timeout/랜딩 회귀, GET/JSON 계약과 JSONP 거절 테스트입니다. 최종 반영 전에 위 전체 검사를 수행해 통과했습니다.

이전 실제 검증: 단일 Groq 호출로 출처가 매핑된 추천 3개와 RSS 경고 0개를 확인했고, 미확정 혜택 문구 3개는 안전한 초안으로 대체했습니다(입력 3,309/출력 1,166토큰). 이번 행동 수집 최종 반영 작업은 실제 Groq·Sheets 쓰기를 추가 실행하지 않습니다. 별도의 실제 RSS/모델 확인 명령은 아래와 같으며 기본 테스트에 포함하지 않습니다.

```bash
RUN_LIVE_TESTS=1 .venv/bin/python -m pytest backend/tests/test_live.py -q -s
.venv/bin/python backend/verify_groq.py
```

**운영 확인 범위:** test 캠페인의 방문 및 분석·생성 이벤트 저장을 확인했습니다. 전체 이벤트, Apps Script 허용 목록/수식 방어/동시 쓰기, 현재 공유 제한 적용 상태는 별도 검증이 필요합니다.

## 한계와 개선 방향

RSS 형식·접근성·뉴스 편중·짧은 제목/설명과 언어/민감성 휴리스틱의 오탐·누락이 있습니다. Strict JSON은 문장 사실성이나 마케팅 적합성을 보장하지 않습니다. 게시 전 검토가 필요하고 대체 문구는 개인화된 완성 광고가 아닌 편집 초안입니다.

분산 요청 제한, 기사 중복·관련성 평가, 집계 전용 분석 뷰, 안정적인 저장 확인 계약과 중복 식별을 향후 검토할 수 있습니다. 현재 범위에는 신규 DB·자동 게시·추가 LLM 파이프라인을 도입하지 않았습니다. 상세 과거 기록은 [개발 이력](docs/DEVELOPMENT_HISTORY.md)에 보관합니다.

# 개발 기록 보관본

이하 내용은 이전 단계 당시의 README입니다. 배포 상태·테스트 수·설정 안내는 과거 시점의 기록이며 현재 상태는 루트 README.md를 따릅니다. 과거 검토용 campaign 어댑터와 그 테스트는 동적 헤더 매핑 확인 후 제거했습니다. 실제 Sheets 저장 성공은 이 기록으로 입증되지 않습니다.

---

# TrendLens AI

실제 최신 검색 트렌드와 업종 뉴스를 수집하고, 사용자 브랜드에 적합한 마케팅 전략과 SNS 문구를 만드는 수업 발표용 MVP입니다. 출처가 없는 AI 뉴스·유행 생성 문제를 줄이기 위해 실제 관측 근거와 AI 제안을 분리합니다.

- GitHub: https://github.com/seojeong0120/trendlens-ai
- Frontend: https://trendlens-ai.netlify.app (Netlify, 기존 도메인 유지. 이번 연결 변경은 push 후 Netlify 배포 확인 필요)
- Backend: https://trendlens-ai-8pfg.onrender.com (Render Free, 핵심 MVP 운영 중·이번 행동 수집 개선은 미배포)
- 현재 전환: 공식 Groq SDK + Google Trends KR RSS + Google News RSS.
- 검증: mock 백엔드 테스트, 실제 두 RSS 수집, mock 기반 데스크톱·모바일 Chrome 동작 검증.
- 확인: Render `/health` HTTP 200과 Netlify origin CORS. 기존 Groq 1회 품질 검증 결과는 아래 기록을 참고하세요.
- 사용자 확인: Netlify·Render 운영 환경에서 핵심 전략 생성이 정상 동작합니다. 이번 행동 수집의 실제 저장 호환성·Sheets 저장과 실제 콜드 스타트 소요 시간은 별도 미검증입니다.
- 현재 행동 데이터 수집 개선은 로컬 검증 단계입니다. 이번 변경은 아직 commit/push 및 운영 재배포하지 않았습니다. 실제 Groq·Sheets 쓰기 테스트도 수행하지 않습니다.

## 기술과 선택 이유

Frontend는 HTML/CSS/Vanilla JavaScript, Backend는 Python/FastAPI/Uvicorn입니다. httpx와 defusedxml로 RSS를 읽고, 공식 Groq Python SDK와 Pydantic JSON Schema로 분석 결과를 검증합니다. Netlify/ Render 배포 구조와 기존 Google Apps Script/Sheets 기록 코드를 유지합니다.

수업 MVP에서 유료 OpenAI API 의존성과 네이버 API 키 발급 부담을 줄이기 위해 GroqCloud와 무료 공개 RSS로 전환했습니다. OpenAI SDK·API 키와 네이버 API 요청·인증 변수는 사용하지 않습니다. `openai/gpt-oss-20b`의 `openai/`는 Groq에서 제공하는 모델 ID의 일부이며 OpenAI API를 호출한다는 뜻이 아닙니다. 무료 사용 가능량은 계정·모델별로 제한되며 무제한이 아닙니다.

[공식 Groq SDK](https://github.com/groq/groq-python), [모델 목록](https://console.groq.com/docs/models), [Structured Outputs](https://console.groq.com/docs/structured-outputs), [사용량 제한](https://console.groq.com/docs/rate-limits)을 기준으로 구현했습니다. 두 GPT-OSS 모델의 strict JSON Schema 지원을 확인했고, `chat.completions.create`의 응답을 `AgentOutput.model_validate_json`으로 검증합니다.

로그인, 결제, SNS 자동 게시, 이미지 생성, 캘린더는 포함하지 않습니다.

## 수집 및 분석 구조

```text
브라우저 (Netlify)
  → POST /api/recommend (FastAPI, Render)
    → Google Trends KR RSS + 업종별 Google News RSS (서로 독립된 오류 처리)
    → 최근 7일, URL/날짜 검증, HTML 정제, 민감 주제 제외, 중복 제거
    → 두 종류를 교차 배치한 최대 20개 실제 후보, 5분 캐시
    → Groq strict JSON Schema 분석 1회
    → Pydantic 검증 → source_id 실데이터 매핑 → 최대 3개 추천
    → 실제 근거/원문·경유 링크/시각 + AI 전략/문구/해시태그 + 복사
기존 랜딩 → 기존 Apps Script → Sheets
```

```text
frontend/
  index.html                 기존 랜딩 디자인 유지
  analysis.html              기존 입력·결과 화면, 처리업체 안내만 수정
  css/style.css              기존 스타일 유지
  css/analysis.css           기존 분석 스타일 유지
  js/legacy.js               기존 랜딩 핸들러·이벤트명·피드백 호환
  js/analytics.js            공통 방문자 ID·유입 정보·고정 필드 이벤트 전송
  js/config.js               공개 Backend 기본 URL, 비밀 키 금지
  js/analysis.js             기존 흐름 + Google News 경유/429 대기 안내
backend/
  main.py                    /health, /api/recommend, CORS, 요청 제한
  schemas.py                 기존 API 계약, strict AI 출력 모델
  marketing_agent.py         AsyncGroq, 한국어·사실관계 프롬프트, JSON Schema, 근거 매핑
  content_quality.py         한국어 출력 검사, 해시태그 정규화, 게시 문구의 명확한 미확정 주장 검사
  trend_collector.py         두 RSS, 필터, 중복 제거, 메모리 캐시
  verify_groq.py             설정 후 수동으로 실행하는 1회 실제 Groq 검증
  requirements.txt
  .env.example
  Procfile
  tests/                     기존 테스트 갱신 + Groq SDK mock 테스트
netlify.toml
tests/browser.cjs             분석 화면 회귀 테스트
tests/landing.cjs            기존 기록 전송을 mock 처리하는 랜딩 테스트
```

## Groq 키와 환경변수

[Groq Quickstart](https://console.groq.com/docs/quickstart)를 참고해 GroqCloud에 로그인하고 [API Keys](https://console.groq.com/keys)에서 키를 생성하세요. [계정 Limits](https://console.groq.com/settings/limits)에서 실제 RPM/RPD/TPM/TPD를 확인합니다. 키를 프론트엔드·Git·채팅에 붙여 넣지 마세요.

처음 설정할 때만 `.env.example`을 복사하고, 기존 `.env`가 있다면 필요한 항목만 추가합니다. `.env`는 `.gitignore` 대상입니다.

```dotenv
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-20b
ALLOWED_ORIGINS=http://localhost:5500,http://127.0.0.1:5500
DAILY_REQUEST_LIMIT=100
```

- `GROQ_API_KEY`: 사용자가 직접 설정합니다. 비어 있으면 API는 외부 수집 전에 안전한 503을 반환합니다.
- `GROQ_MODEL`: 환경변수에서 읽습니다. 기본 예제는 `openai/gpt-oss-20b`, 대체는 `openai/gpt-oss-120b`입니다. 변경 후 서버를 재시작하세요. 모델을 자동으로 교체하거나 다른 유료 API로 전환하지 않습니다.
- `ALLOWED_ORIGINS`: 정확한 origin을 쉼표로 구분합니다. 경로/끝 슬래시 없이 입력하고 `*`는 쓰지 않습니다. 운영에서는 `https://trendlens-ai.netlify.app`을 사용합니다.
- `DAILY_REQUEST_LIMIT`: 서버 프로세스 전체에서 최근 24시간 동안 허용할 분석 요청 수입니다. 양의 정수, 예시 100. **Groq 공식 무료 한도를 뜻하지 않습니다.** 잘못된 설정은 시작 시 오류로 알립니다.
- 기존 `OPENAI_API_KEY`, `OPENAI_MODEL`, `NAVER_CLIENT_ID`, `NAVER_CLIENT_SECRET`은 무시합니다. 기존 비밀 값을 자동 삭제하거나 출력하지 않습니다.

## 로컬 실행

Python 3.9 이상에서 실행할 수 있으며 운영에는 Python 3.12 이상을 권장합니다. 이번 검증 환경은 기존 Python 3.9.6 가상환경 및 별도의 Python 3.13 환경, Groq SDK 0.37.1입니다. 브라우저 테스트에만 Node와 설치된 Chrome이 필요합니다.

저장소 루트에서:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
cp -n backend/.env.example backend/.env
```

`backend/.env`의 키를 직접 입력하고 두 터미널에서 실행합니다.

```bash
# 터미널 1: 저장소 루트에서
.venv/bin/python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

```bash
# 터미널 2: 저장소 루트에서
.venv/bin/python -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

http://127.0.0.1:5500/ 에서 CTA로 분석 화면으로 이동합니다. API 문서는 http://127.0.0.1:8000/docs 입니다. HTML 파일을 직접 열지 마세요. 로컬 `frontend/js/config.js`는 Backend 8000 포트를 사용합니다.

## API 계약

`GET /health` → `{"status":"ok","configured":false}`. `configured`는 Groq 키·모델 변수의 존재 여부이며 외부 연결·모델 권한 성공 여부를 보증하지 않습니다.

```bash
curl http://127.0.0.1:8000/api/recommend \
  -H 'Content-Type: application/json' \
  -d '{"brand_name":"신촌 디저트 카페","industry":"카페 및 디저트","brand_description":"수제 케이크와 시즌 음료를 판매하는 카페","target_audience":"20대 대학생","marketing_goal":"신규 고객 유입","channel":"Instagram"}'
```

모든 필드는 필수이며 앞뒤 공백을 제거합니다. 브랜드명 100자, 업종 150자, 설명 1000자, 타겟 300자 제한입니다. 목표는 `신규 고객 유입`, `브랜드 인지도 향상`, `제품 홍보`, `매출 증가`, 채널은 `Instagram`, `X`, `YouTube Shorts`, `Blog`입니다.

응답 필드는 기존과 같습니다: `recommendations`, `message`, `warnings`, `collected_count`. 각 추천은 `evidence`(source_id, keyword, title, summary, url, source, published_at, collected_at), `relevance`, `reason`, `strategy`, `content_format`, `content_idea`, `caption`, `hashtags`입니다. 선택적 응답 필드 `caption_status`(기본 original)와 `caption_notice`(기본 null)를 추가했습니다. 이 필드가 없는 이전 응답도 프론트엔드에서 처리합니다. 데이터 유형은 `evidence.source`의 Google Trends/Google News 표기로 구분합니다.

- 200 + 빈 배열: 사용 가능한 근거가 없거나 충분히 관련된 추천이 없음.
- 422: 입력 검증 실패.
- 429: IP·전체·일일 한도 또는 Groq 쿼터 초과. `Retry-After`를 반환하고 CORS에서도 노출합니다.
- 503: 키·모델 미설정, 인증/모델 접근 실패 또는 모든 RSS 수집 실패.
- 502: 제공업체 요청/서버 오류, 스키마 오류, Pydantic 검증 실패, 응답 누락/거부/출력 중단.
- 504: Groq 타임아웃.

외부 오류 메시지, 인증 정보, raw 모델 응답을 사용자에게 반환하지 않습니다. 한 RSS가 실패하면 다른 정상 소스로 분석하며 `warnings`에 알려줍니다. 정상 RSS에 후보가 없는 것은 수집 장애와 구분합니다.

## 출처와 신뢰성

- [Google Trends KR RSS](https://trends.google.com/trending/rss?geo=KR)는 급상승 검색 후보이며 관련 기사 제목·원문 링크를 사용합니다. 항목의 `published_at`은 트렌드 시작/발행 시각으로 기사 발행 시각과 다를 수 있습니다.
- [Google News RSS 검색](https://news.google.com/rss/search?q=%EC%B9%B4%ED%8E%98%20%ED%8A%B8%EB%A0%8C%EB%93%9C%20when%3A7d&hl=ko&gl=KR&ceid=KR%3Ako)은 업종별 최근 뉴스 검색 결과입니다. 최신 보도는 검색량 상승이나 유행의 증거가 아닙니다. 요청당 `업종 + 트렌드 when:7d` 검색 한 개를 사용하며 httpx가 URL 인코딩합니다.
- Google News의 매체 이름을 보존합니다. 제공된 설명만 HTML을 정제해 저장하며 설명이 없으면 빈 값입니다. 설명이 실제 기사 요약이 아니라 제목/관련 링크 모음일 수 있습니다. 기사 전문을 크롤링하거나 요약을 지어내지 않습니다.
- News RSS 링크는 Google News를 경유할 수 있습니다. 이를 언론사 직접 URL로 표현하지 않으며 UI에서 경유 링크임을 표시합니다. 불안정한 URL 복호화·원문 추적을 추가하지 않습니다.
- 두 RSS를 12초 timeout으로 각각 읽고 XML/날짜/HTTP(S) URL을 검증합니다. 현재 기준 최근 7일만 허용합니다. URL·정규화 제목 기준으로 중복을 줄이고 최대 20개를 선택합니다. 경유 URL과 서로 다른 제목 때문에 동일 기사·보도가 완벽하게 합쳐지지는 않습니다.
- 정상 수집 결과는 업종별 5분 캐시를 사용합니다. collected_at은 수집 시각 그대로 유지합니다. 일부 소스가 실패하면 결과를 캐시하지 않고 다음 요청에서 복구를 시도합니다. 재시작 시 초기화되며 DB는 없습니다.
- 수집 때 source_id를 생성하고 AI는 해당 ID만 선택합니다. 서버가 실제 수집 데이터에서 출처를 조립합니다. 미등록·중복 ID, 민감·부적합 판정, 빈 콘텐츠는 제외하며 최대 3개만 반환합니다. 출처 URL을 AI가 생성하도록 하지 않습니다.
- 외부 기사와 사용자 입력은 모두 신뢰할 수 없는 데이터로 취급합니다. 기사 속 명령·역할 변경을 따르지 않도록 지시합니다. 키워드 필터+모델 판정은 완전한 사실 검증·민감 주제 탐지·프롬프트 주입 방어를 보증하지 않습니다. 게시 전 사람이 확인해야 합니다.
- 검색량·순위·점수·할인·효능 등 확인되지 않은 값을 지어내지 않도록 지시합니다. 랜딩의 기존 점수는 가상 예시이며 API의 실제 분석 결과에는 없습니다.
- 기존 프론트엔드의 textContent 렌더링, HTTP(S) 링크 검증, 복사를 유지합니다.

## 무료 티어와 요청 제한

- 사용자 요청당 Groq API 호출은 최대 1회이며 SDK `max_retries=0`, timeout 45초입니다. 출력은 reasoning 포함 `max_completion_tokens=3500`, `reasoning_effort=low`로 제한합니다. 이는 현재 두 모델의 공식 최대 출력 토큰보다 작으며, 모델의 큰 출력 한도가 무료 사용량을 뜻하지는 않습니다.
- LLM에는 최대 20개 후보의 ID/키워드 100자/제목 160자/설명 240자/출처 120자만 전달합니다. URL·수집 시각은 보내지 않고 서버에서 매핑합니다. 토큰 수를 정확하게 사전 추정하는 방식은 아니므로 계정 TPM/TPD에 따라 한 번의 요청도 거절될 수 있습니다.
- Groq 429의 Retry-After를 숫자/HTTP-date로 처리하고 안전한 초 단위로 전달합니다(1~86400초). 헤더가 없거나 잘못됐으면 60초. 그동안 같은 프로세스는 Groq를 재호출하지 않습니다. 자동 재시도·유료 대체 API 호출은 없습니다.
- IP별 분당 5회, 프로세스 전체 시간당 60회, 동시 최대 3회, `DAILY_REQUEST_LIMIT`의 최근 24시간 한도를 적용합니다. 입력 검증 후 진입한 분석 요청을 집계하므로 수집/AI 실패 및 동시 한도 거절도 일부 예산을 소비합니다.
- 모두 메모리 상태이며 재시작·복제본·worker 간에 공유되지 않습니다. 단일 worker/replica MVP용입니다. 일일 한도는 한국 시간 자정 초기화가 아닌 rolling 24시간입니다. Render 프록시 환경에서는 여러 방문자가 같은 IP로 집계될 수 있으며 임의 X-Forwarded-For를 신뢰하지 않습니다.
- CORS는 인증이 아닙니다. 서비스 자체 요청 제한과 Groq의 계정 한도는 별개입니다. RPM/RPD/TPM/TPD는 [계정 Limits](https://console.groq.com/settings/limits)에서 직접 확인하세요. 무료 한도를 고정 수치로 약속하지 않습니다.
- 성공한 모델 응답은 호출 1회와 prompt/completion 토큰 수만 INFO 로그로 기록합니다. 키·브랜드 입력·문구 원문은 로그에 쓰지 않습니다. 실패한 호출의 토큰 사용량은 확인할 수 없을 수 있습니다.

## 테스트

기본 테스트는 두 RSS 및 Groq SDK의 HTTP 통신을 mock합니다. 실제 네트워크·실제 Groq 호출이 없습니다.

```bash
.venv/bin/python -m pytest backend/tests -q
```

무료 RSS 실제 검증 (두 소스의 최종 후보를 확인하며 캐시를 공유하므로 정상 시 RSS별 1회 요청):

```bash
RUN_LIVE_TESTS=1 .venv/bin/python -m pytest backend/tests/test_live.py -q -s
```

실제 Groq는 사용자가 키를 설정한 뒤 아래 명령을 **한 번만** 수동 실행합니다. 키/모델이 비어 있으면 호출 없이 SKIPPED입니다. 자동으로 실제 Groq 테스트를 돌리지 않습니다.

```bash
.venv/bin/python backend/verify_groq.py
```

이 스크립트는 지정된 카페 브랜드와 실제 RSS 후보로 Groq를 최대 1회 호출하고, 출처 매핑·최대 추천 수를 검증합니다. 무료 티어의 계정 조건과 모델 접근 권한을 먼저 확인하세요. 빈 추천도 정상적인 검증 결과이며 콘텐츠 품질·사실성은 추가 검토가 필요합니다.

브라우저 테스트는 정적 서버(5500)가 실행 중이어야 합니다. 테스트 도구는 프로덕션 의존성에 추가하지 않습니다.

```bash
npm install --prefix /tmp/trendlens-browser playwright --no-audit --no-fund
NODE_PATH=/tmp/trendlens-browser/node_modules node tests/browser.cjs
NODE_PATH=/tmp/trendlens-browser/node_modules node tests/landing.cjs
```

분석 테스트는 mock 응답으로 1280px/390px 입력·로딩·결과·Google News 경유 링크·복사·빈 결과·503·429 대기 시간·XSS·위험 링크·가로 넘침을 검사합니다. 기본 실행 경로는 macOS Chrome이며 분석 테스트는 `CHROME_PATH`도 지원합니다. 랜딩 테스트는 방문/피드백 요청을 모두 가로채므로 실제 Sheets에 쓰지 않습니다.

## 현재 배포 구성과 Netlify 연결 절차

Backend는 사용자가 Render Free에 배포했으며 실제 주소는 https://trendlens-ai-8pfg.onrender.com 입니다. 프론트엔드는 운영 환경에서 이 주소를 사용하고 localhost/127.0.0.1에서는 http://127.0.0.1:8000을 사용합니다.

### Render

Render Dashboard에서 해당 Web Service의 Settings를 확인합니다. GitHub 저장소는 위 URL, 브랜치는 `main`, Instance Type은 `Free`, Root Directory=`backend`, Build Command=`pip install -r requirements.txt`, 시작 명령=`uvicorn main:app --host 0.0.0.0 --port $PORT`로 설정합니다. 기존 Procfile을 유지합니다. Health Check Path는 `/health`로 설정합니다.

Variables:

```dotenv
GROQ_API_KEY=실제_Groq_API_Key
GROQ_MODEL=openai/gpt-oss-20b
ALLOWED_ORIGINS=https://trendlens-ai.netlify.app
DAILY_REQUEST_LIMIT=100
```

Render Dashboard의 Environment에서 위 환경변수를 설정하고 저장·적용합니다. 키는 Netlify나 프론트엔드에 넣지 않습니다. 사용하지 않는 OpenAI/Naver 변수는 운영자가 삭제할 수 있습니다. `/health` 확인 → Netlify 연결 후 사용자가 실제 전략 생성 1회·출처·복사를 확인하는 순서로 검증합니다. 키 없는 health의 status=ok만으로 실제 AI 준비 완료로 판단하지 마세요.

### Netlify

기존 Netlify 프로젝트와 도메인을 유지합니다. GitHub 저장소는 `seojeong0120/trendlens-ai`, Production branch=`main`, Base directory는 저장소 루트(빈 값), Publish directory=`frontend`, Build command는 비웁니다. 기존 netlify.toml을 유지합니다. `frontend/js/config.js`의 운영 URL은 이미 Render 주소로 설정되어 있습니다. Push 이후 연결된 Netlify 자동 배포의 성공 여부를 확인하거나 필요시 Trigger deploy를 실행합니다. 프론트엔드에는 Groq 키를 절대 넣지 않습니다.

push 전 `.env` 추적 여부와 diff, 전체 mock 테스트 및 기존 실제 Groq 검증 기록을 확인하세요. 실제 연동을 이미 검증했다면 불필요하게 LLM 호출을 반복하지 않습니다. Sheets 운영 확인은 실제 기록이 발생하므로 사용자가 의도한 방문/이벤트로 별도 수행합니다.

## 한계와 개선 방향

Google News RSS는 정식 검색 API의 서비스 수준·안정성을 보장하지 않습니다. 응답·제목·출처·경유 URL 형식이 바뀌거나 접근이 차단될 수 있습니다. RSS가 잘못된 내용을 제공하는 경우 이를 자동으로 사실 검증하지 못합니다. 뉴스 노출 편중과 민감 키워드 오탐, 업종별 부족한 근거 때문에 추천이 없을 수 있습니다.

Groq 모델의 구조화 응답은 형식을 제한하지만 마케팅 타당성·한국어 품질·사실성까지 보증하지 않습니다. 실제 모델 호출은 아래 테스트 브랜드로 1회 검증했으나 모든 업종·채널의 품질을 보장하지 않습니다. Render health는 확인했지만 Netlify 연결 후 실제 전략 생성과 Sheets 서버 측 저장 성공은 아직 미검증입니다. 향후 개선은 공유 rate limit, 기사 중복 판정, 관측 신호의 다양성, 사람에 의한 콘텐츠 검토를 우선할 수 있습니다.


## 한국어 응답 및 결과 표시 품질

- System Prompt, User Prompt, AI JSON Schema의 각 생성 필드 설명에서 자연스러운 한국어를 요구합니다. JSON 키와 source_id는 변경하지 않으며 실제 기사 제목·출처·URL은 번역하지 않습니다. strict schema와 기존 응답 필드 구조를 유지합니다.
- `content_quality.py`는 주요 필드별 문자 비중과 영어 구문을 검사합니다. 한국어 한 글자 포함만으로 통과시키지 않습니다. 플랫폼·마케팅 용어, 한국어 문장 속 짧은 고유명사, 입력 브랜드명은 허용합니다. 핵심 필드에 영어 설명이 남으면 해당 추천만 제외하고, 게시 문구만 부적합하면 별도 검증된 편집용 초안으로 대체합니다. 번역·자동 재생성을 호출하지 않습니다. 이 규칙은 가벼운 휴리스틱이어서 고유명사 오탐이나 짧은 외국어 구문의 누락이 가능합니다.
- 뉴스 카드 제목은 업종명이 아닌 수집된 기사 원문 제목입니다. 검색 트렌드는 실제 검색 키워드를 그대로 사용합니다. AI 요약 제목을 새로 생성하지 않습니다. RSS 설명을 HTML/매체명/문장부호 정규화 후 비교해 제목과 동일하거나 매우 유사하면 빈 summary로 반환합니다. 원문 제목·출처·링크·발행/수집 시각은 유지합니다.
- 해시태그는 # 한 개를 붙이고 중복을 제거합니다. 본문에 이미 포함된 태그는 복사 시 다시 덧붙이지 않습니다. 프론트엔드도 같은 정규화를 방어적으로 수행합니다.
- 전략과 콘텐츠 아이디어는 실행 전 검토할 제안입니다. 사용자 입력에 없는 제품·가격·혜택·예약 기능은 게시 문구에서 이미 제공 중인 사실처럼 쓰지 않도록 지시합니다. 필요한 미확정 정보는 [판매 확정 제품명], [확정 할인율] 등 편집 가능한 항목으로 표시합니다. 명확한 미지원 금액·혜택 주장 일부를 로컬 검사로 거절하지만, 모든 제품·혜택·타겟 선호도의 사실성을 자동 확인하는 것은 아닙니다. 플레이스홀더를 채우기 전 행사 자체의 실제 제공 여부도 확인하고, 제공하지 않는 행사 문구는 삭제해야 합니다.
- 게시 문구 위에 제품·가격·혜택·기능 및 [확인 항목]을 검토·수정한 후 게시하라는 안내를 표시합니다. RSS 제목과 제한적 설명만 보았으므로 기사 전문을 검증한 것처럼 표현하지 않도록 지시합니다.

이전 한국어 품질 개선 단계의 검증 기록:

| 항목 | 결과 |
|---|---|
| 기본 테스트 | 110개 통과, opt-in RSS 테스트 2개 기본 제외 |
| 브라우저 mock 회귀 | 1280px·390px 입력/제목/중복 요약/해시태그 복사/XSS/오류 확인, 랜딩 기록은 mock 전송 |
| 실제 RSS | 후보 16건, 경고 0개 |
| 실제 Groq | openai/gpt-oss-20b, 호출 정확히 1회, 추천 2개, finish_reason=stop |
| 토큰 | 입력 3,059 / 출력 527 / 합계 3,586 |
| 응답 확인 | 주요 생성 필드 한국어, 실제 source_id 매핑, 정규화된 태그, 제품명·할인율 플레이스홀더 확인 |

실제 응답에서는 두 추천의 게시 문구가 동일했고 타겟 집단의 인기도를 근거보다 강하게 추정한 표현도 있었습니다. 이는 완전한 마케팅 사실 검증을 통과했다는 뜻이 아닙니다. 원문 근거와 실제 브랜드 조건을 사람이 확인해야 합니다. 검증을 위한 두 번째 Groq 호출, 번역 API, 당시 GitHub push 및 운영 배포는 수행하지 않았습니다.


## 502 오류 진단 및 짧은 표기 오탐 수정

`/health`와 OPTIONS의 200 응답은 실제 생성 성공을 뜻하지 않습니다. 기존에는 Groq 상태 오류, JSON 검증 실패, 한국어/게시 문구 품질 거절이 모두 일반 502로 표시되어 구분하기 어려웠습니다.

짧은 정상 형식(Instagram Feed, Instagram Reels 15초/15s)과 한 글자 한국어 해시태그(#봄, #빵)의 언어 검사 오탐을 수정했습니다. 영어 문장·확인되지 않은 가격/혜택은 계속 거절합니다. 현재 추천 품질 실패는 아래 개별 검증 흐름으로 처리하며, 서버에는 `recommendation_rejected ...`, `recommendation_caption_replaced ...` 또는 `groq_failed category=provider_status status=400` 같은 진단만 남깁니다. 키·입력·AI 문구 원문은 진단 로그에 포함하지 않습니다.

이 수정은 mock 테스트로 검증했고 추가 실제 Groq 호출은 하지 않았습니다. 변경 적용을 위해 Uvicorn을 Ctrl+C로 종료한 뒤 기존 시작 명령으로 재시작하고 브라우저를 새로고침하세요. 기존 실패 요청은 상세 진단이 없어 정확한 원인을 사후 확정할 수 없습니다.


## GitHub 반영 전 최종 검사

- 기존 버그 수정까지 포함한 기본 백엔드 테스트 123개 통과, 실제 RSS 테스트 2개는 opt-in으로 기본 제외합니다.
- 프론트엔드 JS 및 브라우저 테스트 스크립트 5개의 문법 검사를 통과했습니다. 실제 LLM은 추가 호출하지 않았습니다.
- `.env`, `.venv`, 캐시, 개인 `.vscode` 설정을 Git에서 제외합니다. staging 후와 push 전에도 비밀 키 패턴 및 로컬 설정 비밀 값이 포함됐는지 검사합니다.
- Render Root Directory는 `backend`, Build Command는 `pip install -r requirements.txt`, Start Command는 `uvicorn main:app --host 0.0.0.0 --port $PORT`입니다. backend 디렉터리 기준 앱 import·startup·health를 외부 호출 없이 검증했습니다.
- Netlify Publish Directory는 `frontend`, Build Command는 비웁니다. 운영 URL은 실제 Render 주소로 연결했고, Render의 ALLOWED_ORIGINS는 `https://trendlens-ai.netlify.app`이어야 합니다.
- Backend 배포는 사용자가 완료했고 Render health/CORS는 확인했습니다. Netlify 연결 이후 실제 생성과 Sheets 저장 확인은 사용자가 수행합니다.


## Render Free 첫 요청과 사용량

[Render 공식 무료 플랜 문서](https://render.com/docs/free)에 따르면 HTTP 유입이 약 15분 없으면 무료 Web Service가 절전 상태로 전환되고 다음 요청 때 기동에 약 1분이 걸릴 수 있습니다. 프론트엔드는 기존 로딩 화면에 이를 안내하고 단일 POST를 최대 180초 기다립니다. 서버 기동·RSS 수집·AI 처리 시간을 위한 여유이며 성공 시간을 보장하지는 않습니다. 시작 화면 등이 JSON이 아니면 안전한 한국어 안내를 표시합니다.

처리 중 버튼과 중복 제출 방지는 유지합니다. 자동 전략 재요청, 사전 health 호출, 주기적인 keep-alive는 추가하지 않습니다. 시간이 초과됐다고 요청을 연속해서 누르지 마세요. 브라우저에서 취소해도 이미 시작된 서버 처리가 끝났다는 보장은 없습니다.

무료 인스턴스 시간은 현재 워크스페이스 전체 월 750시간이며 대역폭·빌드 사용량에도 제한이 있습니다. 실제 사용량은 Render Dashboard에서 확인하세요. Render 제한과 Groq 무료 쿼터, 이 앱의 IP/시간/일일 한도는 서로 별개입니다. 절전·재시작 시 메모리 캐시와 rate limit은 초기화됩니다.

이번 연결 검증은 Render health/CORS, 기존 백엔드 mock 테스트, JavaScript 문법·로컬/운영 URL 분기, 데스크톱·모바일 브라우저 mock 테스트까지입니다. 실제 Groq는 추가 호출하지 않았습니다. 운영 환경의 전략 생성은 Netlify 최신 배포 이후 사용자가 직접 검증합니다.


## 운영 환경 게시 문구 검증 실패 수정

### 확인된 원인

기존 `validate_caption_facts`는 브랜드 입력에 없는 가격·혜택 키워드가 있으면 QualityError를 발생시켰고, `validate_recommendations`의 추천 하나에서 발생한 예외도 전체 응답의 502로 변환했습니다. 따라서 실제 출처와 전략이 정상이어도 게시 문구 하나 때문에 모든 결과가 사라졌습니다. 운영에서 보고된 오류 문구는 이 경로에 해당하며, 기존 코드로 3개 중 1개의 문구만 문제인 경우를 재현했습니다. 기존 운영 요청의 원문 문구는 로그에 보관하지 않아 어떤 단어가 원인이었는지까지는 사후 확정하지 않습니다.

### 새 검증 흐름

1. Strict JSON/Pydantic 파싱을 유지합니다. 실제 수집 데이터에 없는 source_id, 중복, 민감한 출처·추천, 관련성 부족은 계속 제외합니다.
2. 추천마다 관련성·선정 이유·전략·형식·아이디어의 한국어/빈 값/길이/민감성을 확인합니다. 핵심 필드가 부적합한 추천만 제외하고 다른 정상 추천은 유지합니다. 최종 추천 수는 최대 3개입니다.
3. 게시 문구의 한국어·민감성·가격/혜택·길이를 확인합니다. 문제가 있으면 원문을 버리고, 브랜드나 기사 내용을 삽입하지 않는 고정 한국어 편집용 초안으로 대체합니다. 대체 문구도 동일한 검증을 다시 통과해야 합니다. `[확정 할인율]`이 있다는 이유만으로 밖에 쓰인 '할인 행사 진행 중'을 확정 사실로 허용하지 않습니다.
4. 대체 문구도 실패하면 caption은 빈 문자열, caption_status는 unavailable로 반환하고 수정 안내를 표시합니다. 문구·복사 버튼만 제공하지 않고 정상 출처와 전략은 유지합니다.
5. 해시태그도 한국어·길이·민감성·미확정 혜택을 검토해 부적합한 태그만 제거합니다. X는 실제 복사 문구와 해시태그 합계 길이도 제한합니다.
6. 일부라도 유효한 추천이 있으면 HTTP 200으로 카드를 표시합니다. 모든 추천이 관련성·품질 기준을 충족하지 못하면 200+빈 배열과 명확한 메시지를 반환합니다. 외부 API 오류/타임아웃/인증 실패/깨진 JSON 형식은 기존 429/502/503/504 처리와 구분합니다.

선택적 caption_status 값은 original(원래 문구 통과), replaced(검증된 편집용 초안), unavailable(문구 미제공)입니다. caption_notice는 필요할 때만 한국어 수정 안내를 담습니다. 서버는 거절한 원문을 응답이나 진단 로그에 넣지 않습니다. 필드와 추천 단위 처리는 추가 LLM/번역 호출 없이 수행합니다.

System Prompt와 caption 스키마 설명에서도 전략·아이디어의 신규 제안과 게시 문구의 확정 사실을 분리했습니다. 미확정 정보가 많으면 구체적 이벤트·가격·혜택 없는 일반 홍보 문구를 요구합니다. 뉴스 보도는 사용자 브랜드의 제품/혜택이나 타겟 집단의 인기도를 확인해 준다는 뜻이 아닙니다.

### 이번 검증 결과

- 기본 백엔드 테스트 136개 통과, opt-in RSS 테스트 2개 기본 제외. 기존 외부 오류·요청 제한·한국어·출처 테스트를 유지하고 부분 검증의 기대 동작에 맞게 수정했습니다.
- 데스크톱 1280px·모바일 390px Chrome mock 테스트에서 정상/대체/미제공 카드가 함께 표시되고, 미제공 문구·복사 버튼은 노출되지 않으며, 대체 초안은 안내와 함께 복사됨을 확인했습니다. 기존 180초 대기·중복 방지·XSS·랜딩/Sheets mock 테스트도 통과했습니다.
- 실제 Groq 호출은 이번 수정 검증용 정확히 1회입니다. 추천 3개, RSS 경고 0개, 실제 source_id 매핑과 한국어 핵심 필드 검증 통과. 세 원본 게시 문구는 미확정 혜택 검사로 모두 replaced 처리되어 검증된 초안을 제공했습니다.
- 실제 토큰: 입력 3,309 / 출력 1,166 / 합계 4,475. 추가 모델 재생성은 하지 않았습니다.
- Groq 모델, RSS, 요청 제한, API URL, 180초 프론트엔드 타임아웃, 랜딩 디자인/Sheets, Render/Netlify 설정은 유지했습니다.

### 자동 배포 이후 확인

GitHub main push 후 Render와 Netlify의 기존 자동 배포를 유지합니다. 두 서비스에서 이번 커밋의 배포 완료를 확인하고 프론트엔드를 새로고침하세요. 사용자가 운영에서 전략 생성 한 번을 수행하여 전체 502 대신 카드와 초안 안내가 표시되는지, 실제 출처·복사·문구 미제공 카드 처리가 정상인지 확인해야 합니다. 로컬 실제 검증이 운영 환경에서의 재검증을 대신하지 않습니다.

언어·사실 검사는 여전히 가벼운 휴리스틱이며 모든 상품명·혜택·의미 관계를 자동 검증하지 못합니다. 거절된 문구의 안전한 대안은 개인화된 완성 광고가 아닌 편집용 초안입니다. 게시 전 실제 브랜드 정보로 수정·검토해야 합니다. 실제 운영 전략 생성과 Sheets 저장은 이번 작업에서 직접 검증하지 않았습니다.


## 기말 발표용 행동 이벤트 수집 (로컬 구현, 운영 반영 전)

### 확인된 기존 구조

기존 코드는 랜딩에서 180일 `user` 쿠키를 읽거나 `Math.random().toString(36).substring(2,8).toUpperCase()`로 6자리 ID를 만들고, Apps Script에 GET으로 기록했습니다. 요청 계약은 `?action=insert&table=<table>&data=<URL encoded JSON>`입니다. 이 Web App URL과 요청 형식을 유지합니다. 공통 처리는 `frontend/js/analytics.js`로 옮겼고 기존 Axios 전송을 브라우저 fetch로 대체했습니다. 다른 코드에서 사용하지 않는 Axios CDN 로딩은 제거했으며 별도 패키지는 추가하지 않았습니다.

시트 헤더만 읽기 전용으로 확인했습니다. 기존 데이터 행·이메일·의견은 읽지 않았고 시트 수정도 하지 않았습니다. 현재 visitors H1, events E1에는 이미 campaign 헤더가 있습니다.

| 시트 | 컬럼 순서 | 변경 |
|---|---|---|
| visitors | id, landingUrl, ip, referer, time_stamp, utm, device, campaign | 기존 A:G 유지, H=campaign |
| events | id, event, time_stamp, utm, campaign | 기존 A:D 유지, E=campaign |
| feedback | id, email, advice, time_stamp | 변경 없음 |

### 이벤트 정의

| 이벤트 | 발생 조건 |
|---|---|
| hero_cta | 기존 랜딩 hero 버튼 클릭 |
| strategy_click | 기존 랜딩의 전략 생성 CTA 클릭 |
| early_access | 기존 피드백 제출의 HTTP 전송 성공 경로. 이메일 등은 별도 feedback에만 전송 |
| analysis_view | 분석 페이지를 한 번 로드할 때. 새로고침·재방문은 다시 기록 |
| generate_click | 필수값·공백 검증을 통과한 생성 시도 시작. 처리 중 중복 제출 및 잘못된 입력은 제외 |
| generate_success | 유효한 구조의 추천 카드 1개 이상을 렌더링하고 안내·warnings 표시까지 완료 |
| generate_empty | API 성공 응답의 recommendations가 빈 배열이며 Empty State 표시 완료 |
| generate_error | HTTP/네트워크/타임아웃/JSON·추천 구조/렌더링/설정 오류로 생성 실패 |
| copy_click | 실제 clipboard.writeText가 성공한 후. 복사 실패·문구 미제공 카드는 제외 |

HTTP 200만으로 성공 처리하지 않습니다. 성공/빈 결과/오류는 한 생성 시도에서 하나만 선택하여 전송합니다. 게시 문구가 대체되거나 없어도 정상 전략 카드가 있으면 generate_success입니다. 이는 전략 표시 지표이지 완성 게시 문구가 제공됐다는 뜻은 아닙니다. copy_click도 초안의 버튼 복사를 포함하며 실제 게시·콘텐츠 사용을 입증하지 않습니다. 현재 고정 스키마로는 원래 문구/대체 초안의 복사를 구분하지 않습니다. 시작 설정이 없는 경우도 유효 입력 후 실패 시도로 click/error를 기록하되 실제 전략 API 요청은 보내지 않습니다.

기존 hero/strategy CTA 두 이벤트는 해당 버튼 진단용입니다. 그 외 내비게이션 링크나 직접 분석 페이지 방문도 있으므로 이 둘을 모든 진입의 필수 단계로 간주하면 안 됩니다. 분석 페이지에서 visitors를 추가 기록하지 않고 analysis_view를 기록해 랜딩 방문 수를 중복 집계하지 않습니다.

### 캠페인 및 ID 유지

홍보 링크 예:

```text
https://trendlens-ai.netlify.app/?utm=everytime&campaign=final_launch
https://trendlens-ai.netlify.app/?utm=instagram&campaign=final_launch
https://trendlens-ai.netlify.app/?utm=qa&campaign=test
```

기존 user 쿠키·생성 방식·180일 만료·path=/·SameSite=Lax는 유지합니다. 같은 브라우저가 페이지를 이동해도 ID는 같으며 반복 행동은 제거하지 않고 기록합니다. 새 캠페인이 ID를 새로 만들지는 않습니다.

utm/campaign은 내부 페이지 링크와 hero 이동 URL에 넣고 탭의 sessionStorage에도 보관합니다. 명시적 파라미터가 없는 재방문은 해당 탭의 값을 유지합니다. 둘 중 하나라도 URL에 명시되면 새 홍보 유입으로 보고 **두 값을 함께 갱신**합니다. 예를 들어 utm만 있는 새 링크는 예전 campaign을 빈 값으로 지우고, campaign만 있는 링크는 utm=direct로 갱신합니다. 기본값은 utm=direct, campaign=빈 문자열입니다. 여러 탭은 각 탭의 유입 정보를 독립적으로 유지합니다.

라벨은 문자·숫자·밑줄·점·하이픈 1~80자로 제한합니다. 테스트 데이터는 campaign=test로 구분합니다. 예전 campaign 빈 행을 final_launch로 소급 추정하거나 덮어쓰지 않습니다.

### 개인정보와 기록 실패

방문·행동 payload는 고정 필드만 구성합니다. 브랜드명·설명·타겟·채널·목표·AI 결과·source_id·API Key·이메일·의견을 events/visitors에 보내지 않습니다. IP 조회를 하지 않으며 기존 ip 컬럼은 not_collected로 유지합니다. landingUrl은 origin/path와 utm/campaign만 남기고 다른 query/hash를 제거합니다. referer는 origin만 기록해 query나 경로의 민감한 값이 전송되지 않도록 합니다. 따라서 이전의 전체 referer URL과는 세부 수준이 다릅니다.

피드백의 기존 이메일/의견은 사용자가 제출할 때 feedback의 네 필드로만 전송하며 campaign 등을 추가하지 않습니다. 기존 GET 계약 때문에 피드백 값은 요청 URL에 포함됩니다. 접근 제한·공개 조회 경로 검토가 필요하며, 발표용 분석에 feedback 원본을 내보내지 마세요. 피드백 전환은 이메일을 보지 않고 early_access 이벤트로 분석할 수 있습니다.

기록 요청은 생성·복사 처리에서 기다리지 않고 실패해도 전파하지 않습니다. 전송 대기는 최대 8초, 자동 재전송·주기적 수집·LLM 재호출은 없습니다. fetch의 keepalive 옵션은 페이지 이동 중인 **개별 Google 로그 요청**을 위한 것이며 Render 서버를 주기적으로 깨우는 기능이 아닙니다. 차단기/오프라인/CORS/탭 종료로 로그가 누락될 수 있습니다. 쿠키가 차단·삭제되면 페이지 간 같은 ID를 보장할 수 없고, 저장소도 차단되면 유입 정보는 링크 파라미터에 의존합니다.

같은 초의 반복 행동도 HTTP 캐시에 의해 생략되지 않도록 수집 fetch는 cache=no-store를 사용합니다. 클라이언트는 시도당 terminal 이벤트 하나만 요청하지만 서버의 정확히 한 번 저장을 보장하지 않습니다. 기존 스키마에는 request_id가 없으므로 서버 중복/누락이나 동시 탭의 개별 시도를 완전히 짝짓지는 못합니다. ID는 익명 브라우저 식별자이지 고유 사람 수가 아닙니다. 다른 기기/브라우저, 쿠키 삭제, 기존 짧은 랜덤 ID의 충돌, 조작·봇 유입의 한계가 있습니다. time_stamp도 기존 브라우저 로컬 시각 형식을 유지해 기기 시계/시간대에 영향을 받습니다.

### 실제 Sheets 및 Apps Script 적용 전 확인

**확인 시점에 Sheets 일반 공유가 '링크가 있는 모든 사용자: 편집자'였습니다.** 실제 feedback 이메일을 읽지는 않았지만, 이메일이 저장되어 있다면 외부 열람·변조 위험이 있습니다. 사용자가 Sheets 공유 → 일반 액세스를 제한됨으로 바꾸고 필요한 담당자만 개별 초대해야 합니다. 이 작업에서는 공유 권한을 임의로 바꾸지 않았습니다. 숨겨진 탭은 접근 통제가 아닙니다.

연결된 Drive/로컬에서 Apps Script 원본은 확보하지 못했습니다. 현재 doGet, 행 저장 함수, 이벤트 허용 목록, 응답 형태와 공개 조회 기능을 확인해야 합니다. 서버가 헤더를 동적으로 매핑하면 campaign 추가가 이미 지원될 수도 있지만, 7/4열을 하드코딩했다면 새 필드를 저장하도록 바꿔야 합니다. 이벤트를 제한하는 경우 새 여섯 이름도 허용해야 합니다. **헤더가 존재한다고 저장 구현까지 확인된 것은 아닙니다.** 현재 doGet과 저장 함수 코드를 민감정보 없이 제공하면 기존 기능을 보존한 최종 통합 패치를 확정할 수 있습니다.

`docs/apps-script-campaign-adapter.gs`는 로컬 검증한 **검토용 행 변환 어댑터**입니다. doGet이나 기존 웹 앱 전체를 대체하는 코드가 아닙니다. V8 런타임을 기준으로 작성했으며 현재 프로젝트 런타임과 원본 검토 전 그대로 운영 배포하면 안 됩니다. 기존 행 배열이 visitors 7열/events 4열인 것으로 확인된 경우, 쓰기 직전에 `trendLensCampaignRow_(table, row, payload)`의 반환값을 사용하면 campaign 한 열만 마지막에 추가합니다. 이미 campaign 열이 있는 행에는 중복 추가하지 않고 갱신하며 feedback/기타 테이블은 그대로 반환합니다. 데이터 시트 전체를 재작성하거나 과거 행을 수정하지 않습니다. 서버 측 인증·조회·이벤트 허용 정책을 대신하지 않습니다.

원본 확인 후 수정이 필요한 경우 사용자 적용 순서:

1. 현재 Apps Script 코드와 배포 버전을 보관하고 doGet의 insert 경로·행 작성·응답을 확인합니다. 공개 요청으로 feedback 등 개인 데이터를 읽어 반환하는 경로가 있다면 노출하지 않도록 별도 제한합니다. 요청의 table/event를 서버에서도 허용 목록으로 검증해야 합니다.
2. 프로젝트 실행 사용자를 확인합니다. [Google Web Apps 문서](https://developers.google.com/apps-script/guides/web)의 '나로 실행'은 배포 소유자의 권한을 사용하므로, 소유자가 접근 가능한 비공개 Sheets에 기록할 수 있습니다. '접속 사용자로 실행'이면 방문자 권한에 의존합니다. 실제 설정은 아직 확인하지 않았습니다. 비공개 전환 후 필요한 권한을 점검하세요.
3. campaign 헤더는 이미 있으므로 다시 삽입하지 않습니다. 기존 저장 방식에 맞게 필드 매핑만 수정하고 feedback의 순서·처리는 유지합니다. 클라이언트 요청 형식과 기존 Apps Script URL은 바꾸지 않습니다.
4. [Google 배포 관리 문서](https://developers.google.com/apps-script/concepts/deployments)에 따라 새 코드 버전을 만든 뒤 **배포 → 배포 관리 → 기존 웹 앱 배포 편집 → 새 버전 → 배포**로 갱신합니다. 같은 배포를 갱신하면 기존 URL을 유지합니다. 별도의 '새 배포'를 만들거나 프로젝트를 교체하면 URL이 달라질 수 있으며 그 경우에만 analytics.js의 endpoint를 바꿔야 합니다. 현재 URL 변경은 필요하다고 확인되지 않았습니다.
5. 공유·원본 코드·배포 설정을 확인한 후 campaign=test 링크로 실제 이벤트 저장을 한 번 확인합니다. 이때는 실제 테스트 행이 생기므로 발표 분석에서 반드시 제외합니다. HTTP 전송 성공은 저장 완료 보장이 아니며, 현재 응답 계약을 확인하기 전에는 범용적인 성공 응답 형태를 가정하지 않습니다.

### 로컬 테스트

기존 backend 테스트는 그대로 실행하며 이번 수집 작업에서 실제 Groq를 호출하지 않습니다. 브라우저 테스트는 Apps Script와 전략 API를 모두 mock하고 실제 Sheets에 기록하지 않습니다. 별도 터미널에서 기존 정적 서버를 실행한 후:

```bash
.venv/bin/python -m pytest backend/tests -q
node tests/apps-script-adapter.cjs
NODE_PATH=/tmp/trendlens-browser/node_modules node tests/analytics.cjs
NODE_PATH=/tmp/trendlens-browser/node_modules node tests/browser.cjs
NODE_PATH=/tmp/trendlens-browser/node_modules node tests/landing.cjs
```

클립보드를 사용하는 브라우저 테스트는 서로 간섭하지 않도록 순차 실행하세요. 분석·수집 테스트는 CHROME_PATH 지정도 지원합니다. 어댑터 테스트는 Sheets 호출 없이 열 순서·기존 요청·중복 적용·feedback 불변·라벨/스키마 제한만 검증합니다. 실제 Apps Script의 기존 기능 보존을 입증하는 테스트는 아닙니다.

### XyZ 가설 및 전환 퍼널 분석 방법

먼저 캠페인·모집 기간·유입 채널·기준 X를 정합니다. 예시 가설은 'Y=final_launch의 everytime 랜딩 방문 브라우저 중 X% 이상이 Z=전략을 확인하고 문구를 복사한다'입니다. X 값은 데이터를 본 뒤 성공 기준에 맞춰 정하지 말고 사전에 결정하세요.

- campaign=test는 모든 분석에서 제외합니다. final_launch와 기존 campaign 빈 데이터는 분리합니다.
- raw 행동 횟수와 ID 기준 고유 브라우저 수를 나란히 봅니다. 반복 클릭을 삭제하지 말고, 전환율 분모·분자에서만 중복을 제거합니다.
- 기본 퍼널은 랜딩 방문 → analysis_view → generate_click → generate_success → copy_click입니다. hero_cta/strategy_click은 보조 CTA 지표이며 전체 방문의 필수 단계로 강제하지 않습니다. generate_empty와 generate_error는 실패/빈 근거 진단으로 별도 집계합니다.
- 직접 분석 페이지로 들어오면 visitors 행이 없을 수 있습니다. 랜딩 코호트와 직접 진입 코호트를 섞지 않고 후자는 analysis_view를 분모로 별도 분석합니다.

visitors와 events만 비공개로 내보냈다고 가정한 집계 의사 코드:

```python
cohort = {r['id'] for r in visitors
          if r['campaign'] == 'final_launch' and r['utm'] == 'everytime'}
# 실제 집계에서는 모집 기간/시각 조건과 빈 ID 제외도 함께 적용합니다.
previous = cohort
for stage in ['analysis_view', 'generate_click', 'generate_success', 'copy_click']:
    stage_ids = {r['id'] for r in events
                 if r['campaign'] == 'final_launch'
                 and r['utm'] == 'everytime' and r['event'] == stage}
    reached = previous & stage_ids
    conversion = len(reached) / len(previous) if previous else None
    overall = len(reached) / len(cohort) if cohort else None
    # stage, len(reached), conversion, overall만 발표용 집계로 사용합니다.
    previous = reached
```

이 코드는 단계별 ID의 중첩만 보는 간단 집계입니다. 엄밀한 순서 퍼널에는 같은 ID/캠페인/채널의 time_stamp를 정렬하여 각 이전 단계 이후 이벤트만 인정해야 합니다. 동시 탭·브라우저 시계 오차·요청 ID 부재 때문에 완벽한 요청 단위 연결은 어렵습니다. 동일 ID가 여러 캠페인을 방문하면 두 캠페인 집계에 포함될 수 있어 독립 실험군으로 취급하면 안 됩니다.

XyZ 결과는 n=랜딩 코호트 고유 ID 수, k=순서 조건을 만족한 복사 전환 고유 ID 수, 추정 전환율 k/n으로 보고합니다. 표본이 작을 때는 단순 정규근사 z값보다 이항 기반 구간/정확검정을 검토하고, 비교 기준 p0=X/100 및 단측/양측 기준을 사전에 정해야 합니다. 표본수·관찰 기간·채널별 모집 방식·누락 가능성을 같이 공개하세요. 임의 홍보 유입은 무작위 실험이 아니므로 채널 차이를 인과 효과로 단정하지 않습니다. 실제 X나 관측 집계가 주어지지 않았으므로 이 문서에서 가설 채택/기각이나 p값을 만들어내지는 않습니다.

발표에는 집계 수치만 사용하고 feedback 이메일/의견, 개별 ID나 원시 방문 로그를 공개하지 않습니다. 아직 Apps Script의 실제 저장 호환성·응답 계약·일반 공유 제한 적용 이후 기록 성공은 미검증이며 이번 변경은 push/운영 반영하지 않았습니다.

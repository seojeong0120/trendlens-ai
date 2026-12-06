# TrendLens AI

실제 최신 검색 트렌드와 업종 뉴스를 수집하고, 사용자 브랜드에 적합한 마케팅 전략과 SNS 문구를 만드는 수업 발표용 MVP입니다. 출처가 없는 AI 뉴스·유행 생성 문제를 줄이기 위해 실제 관측 근거와 AI 제안을 분리합니다.

- GitHub: https://github.com/seojeong0120/trendlens-ai
- Frontend: https://trendlens-ai.netlify.app (Netlify, 기존 도메인 유지. 이번 연결 변경은 push 후 Netlify 배포 확인 필요)
- Backend: https://trendlens-ai-8pfg.onrender.com (Render Free, 이번 수정 전 배포 기준 185667c)
- 현재 전환: 공식 Groq SDK + Google Trends KR RSS + Google News RSS.
- 검증: mock 백엔드 테스트, 실제 두 RSS 수집, mock 기반 데스크톱·모바일 Chrome 동작 검증.
- 확인: Render `/health` HTTP 200과 Netlify origin CORS. 기존 Groq 1회 품질 검증 결과는 아래 기록을 참고하세요.
- 미검증: Netlify 배포 후 운영 환경의 실제 전략 생성·복사·Sheets 저장 및 실제 절전 상태의 콜드 스타트 소요 시간.
- 이번 변경은 프론트엔드의 Render 연결과 첫 요청 안내이며 GitHub main에 반영합니다. 실제 Groq 호출과 대시보드를 통한 운영 배포 작업은 추가 수행하지 않습니다.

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
  js/legacy.js               기존 방문/이벤트/피드백 코드 유지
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

# TrendLens AI

실제 최신 검색 트렌드와 뉴스 근거를 브랜드별 마케팅 전략 및 SNS 문구로 연결하는 수업 발표용 MVP입니다. 출처가 없는 AI 유행·뉴스 생성 문제를 줄이기 위해 수집 데이터와 AI 제안을 분리합니다.

## 현재 상태

- 기존 서비스: https://trendlens-ai.netlify.app/ (기존 프로토타입 주소이며 이번 변경은 아직 배포되지 않았습니다.)
- 새 Backend URL: 미발급. 실제 Railway 배포 후 설정해야 합니다.
- 원본: 사용자가 제공한 `trendlens.zip`의 HTML/CSS/JS. 원본 CSS를 유지했고 JS는 CTA 이동만 변경했습니다.
- 구현: 브랜드 입력 → 무료 Google Trends KR RSS / 선택적 네이버 뉴스 검색 → OpenAI 구조화 분석 → 검증된 출처와 최대 3개 전략 → 복사.
- 미검증: 실제 OpenAI 모델 호출, 실제 Sheets 저장, Netlify/Railway 운영 배포. API 키 없이 가상의 결과를 실제 결과처럼 제공하지 않습니다.
- 로그인, 결제, 이미지 생성, 자동 게시, SNS 계정 연동, 캘린더는 포함하지 않습니다.

## 구조와 기술

```text
브라우저 (Netlify: HTML/CSS/Vanilla JS)
  └─ POST /api/recommend (Railway: FastAPI / Uvicorn)
       ├─ Google Trends RSS + 선택적 네이버 뉴스 검색 (httpx)
       ├─ 최근 7일 / 민감 주제 / 중복 필터, 5분 메모리 캐시
       ├─ OpenAI SDK → Pydantic Structured Outputs
       └─ 실제 source_id 매핑 → 추천 0~3개 + 원문/시각
기존 랜딩 페이지 → 기존 Google Apps Script → Sheets
```

```text
frontend/
  index.html             기존 랜딩, CTA 및 서비스 문구 수정
  analysis.html          입력 및 결과 화면
  css/style.css          ZIP 원본 스타일
  css/analysis.css       분석 화면 반응형 스타일
  js/legacy.js           기존 방문/이벤트/피드백 코드 및 예시 데이터
  js/config.js           공개 API 기본 URL (비밀 키 금지)
  js/analysis.js         API 요청, 안전한 렌더링, 복사
backend/
  main.py                /health, /api/recommend, CORS, 요청 제한
  schemas.py             Request/Response/AI 응답 모델
  trend_collector.py     RSS/뉴스 수집 및 필터/캐시
  marketing_agent.py     LLM 지시문, Structured Outputs, 출처 검증
  requirements.txt
  .env.example
  Procfile
  tests/                 mock 테스트와 opt-in 실제 RSS 테스트
netlify.toml
tests/browser.cjs        mock API 응답 기반 Chrome UI 검증
```

## 로컬 실행

Python 3.9 이상이 필요합니다. 운영에서는 지원 중인 Python 3.12 이상을 권장합니다. Node는 선택적 브라우저 테스트에만 필요합니다.

저장소 루트에서:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
```

`backend/.env`를 편집합니다. 키는 채팅·Git·프론트엔드에 넣지 마세요.

```dotenv
OPENAI_API_KEY=본인의_키
OPENAI_MODEL=본인_계정에서_Structured_Outputs를_지원하는_모델_ID
NAVER_CLIENT_ID=
NAVER_CLIENT_SECRET=
ALLOWED_ORIGINS=http://localhost:5500,http://127.0.0.1:5500
```

- OpenAI 두 변수: 실제 생성에 필수. 비어 있으면 안전한 503 안내를 반환합니다. 모델 ID는 계정에서 사용 가능하고 Chat Completions Structured Outputs를 지원하는 값을 직접 지정합니다.
- 네이버 두 변수: 선택 사항. 둘 다 설정할 때만 관련 업종의 최신 뉴스 10건을 추가 조회합니다. 미설정이면 RSS만 사용하며 화면에 표시합니다.
- CORS: 쉼표로 구분된 정확한 프론트엔드 origin. 경로/끝 슬래시 없이 입력합니다. `*`는 허용하지 않습니다. `.env`를 복사해 빈 값으로 두면 로컬 origin도 허용되지 않으므로 반드시 입력하세요.

터미널 1:

```bash
cd backend
../.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
```

터미널 2 (저장소 루트):

```bash
.venv/bin/python -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

http://127.0.0.1:5500/ 에 접속해 CTA를 선택합니다. API 문서는 http://127.0.0.1:8000/docs 입니다. HTML을 파일로 직접 열지 마세요.

## API

`GET /health`는 `{"status":"ok","configured":false}` 형식입니다. `configured`는 환경변수 존재 여부이며 실제 외부 서비스 연결 성공을 뜻하지 않습니다.

```bash
curl http://127.0.0.1:8000/api/recommend \
  -H 'Content-Type: application/json' \
  -d '{"brand_name":"신촌 디저트 카페","industry":"카페 및 디저트","brand_description":"수제 디저트를 판매하는 감성 카페","target_audience":"20대 대학생","marketing_goal":"신규 고객 유입","channel":"Instagram"}'
```

모든 입력은 필수이며 앞뒤 공백을 제거합니다. 브랜드명 100자, 업종 150자, 설명 1000자, 타겟 300자 제한입니다. 목표는 `신규 고객 유입`, `브랜드 인지도 향상`, `제품 홍보`, `매출 증가`, 채널은 `Instagram`, `X`, `YouTube Shorts`, `Blog`입니다.

응답에는 `recommendations`, `message`, `warnings`, `collected_count`가 있습니다. 각 추천은 `evidence`(source_id, keyword, title, summary, url, source, published_at, collected_at), `relevance`, `reason`, `strategy`, `content_format`, `content_idea`, `caption`, `hashtags`를 포함합니다.

- 200 + 빈 배열: 정상 분석이나 사용 가능한 데이터 중 적합한 결과가 없음.
- 422: 입력 오류. 429: 반복/동시 요청 한도 초과.
- 503: 수집 실패 또는 AI 설정 누락. 502: 모델 호출·거부·구조화 응답 실패.
- 외부 API 오류의 원문/키를 사용자에게 반환하지 않습니다.

## 검증

기본 테스트는 외부 API를 mock하며 유료 호출이 없습니다.

```bash
.venv/bin/python -m pytest backend/tests -q
RUN_LIVE_TESTS=1 .venv/bin/python -m pytest backend/tests/test_live.py -q
node --check frontend/js/analysis.js
```

두 번째 명령만 실제 무료 RSS를 읽습니다. 실제 OpenAI 테스트는 자동 실행하지 않습니다. 운영자가 키/모델을 설정한 뒤 분석 페이지에서 한 번 요청하여 원문·관련성·문구를 확인하세요. 해당 호출은 OpenAI 비용이 발생할 수 있습니다.

브라우저 테스트 (별도 터미널에서 위 정적 서버 실행):

```bash
npm install --prefix /tmp/trendlens-browser playwright --no-audit --no-fund
NODE_PATH=/tmp/trendlens-browser/node_modules node tests/browser.cjs
NODE_PATH=/tmp/trendlens-browser/node_modules node tests/landing.cjs
```

기본 Chrome 경로는 macOS입니다. 분석 페이지 테스트는 다른 환경에서 `CHROME_PATH`를 지정할 수 있습니다. 랜딩 테스트는 macOS Chrome 경로를 사용합니다. 성공/빈 결과/503을 mock하고, 1280px와 390px에서 필수값 검증·중복 방지·복사·XSS·위험 링크 차단·가로 넘침을 검사합니다. 이것은 실제 유료 AI 연동 완료를 뜻하지 않습니다. 랜딩 테스트는 방문·피드백 기록 요청을 모두 가로채 mock 응답을 주므로 실제 Sheets에 쓰지 않습니다.

## Netlify 배포

1. 이 디렉터리를 GitHub 저장소에 push합니다. 현재 원격 저장소는 설정되어 있지 않습니다. `.env`가 추적되지 않는지 `git status`로 먼저 확인하세요.
2. 기존 Netlify 프로젝트 설정에서 연결된 GitHub 저장소와 배포 브랜치를 지정합니다. 기존 프로젝트를 유지해야 현재 도메인을 유지할 수 있습니다.
3. Build command는 비우고 Publish directory는 `frontend`로 설정합니다. 루트 `netlify.toml`에도 같은 경로가 지정되어 있습니다.
4. Railway URL 발급 후 `frontend/js/config.js`의 배포용 빈 문자열을 실제 `https://...` 기본 URL(끝 `/` 없이)로 수정해 push합니다. API 키는 넣지 않습니다.
5. 배포 후 랜딩 → 분석 페이지 이동과 모바일 화면을 확인합니다.

## Railway 배포

1. 동일한 GitHub 저장소를 연결하고 서비스 Root Directory를 `backend`로 지정합니다.
2. Python 런타임과 `pip install -r requirements.txt` 설치를 사용합니다.
3. Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT` (`Procfile`에도 정의).
4. 서비스 Variables에 `OPENAI_API_KEY`, `OPENAI_MODEL`, `ALLOWED_ORIGINS`와 선택적 네이버 키를 설정합니다. `ALLOWED_ORIGINS=https://trendlens-ai.netlify.app`처럼 정확한 주소를 사용합니다. 프리뷰 도메인은 필요할 때 명시적으로 추가합니다.
5. Public Networking에서 HTTPS 도메인을 발급하고 `/health`를 확인합니다. 발급 URL을 프론트엔드 설정에 반영합니다.
6. 실제 프론트엔드에서 전략 생성 1회와 원문 링크/복사를 확인합니다. Sheets는 실제로 기록을 생성하므로 운영자가 의도한 방문으로 1회 검증합니다.

계정 연결·배포는 사용자가 수행해야 합니다. 실제 발급 전 Railway URL을 임의로 작성하지 않습니다.

## 출처와 한계

- [Google Trends 한국 RSS](https://trends.google.com/trending/rss?geo=KR): API 키 없이 접근 가능한 급상승 검색 후보. RSS의 관련 기사 제목·원문 링크를 사용합니다. `published_at`은 트렌드 항목의 시작/발행 시각이며 기사 발행일과 다를 수 있습니다. 기사 전문은 크롤링하지 않습니다.
- [네이버 뉴스 검색 API 문서](https://developers.naver.com/docs/serviceapi/search/news/news.md): 개발자 애플리케이션의 Client ID/Secret 필요. 업종 뉴스는 최신 보도 근거이며 검색 상승이나 인기도의 증거가 아닙니다.
- 최대 20건, 최근 7일 항목만 검토하며 실시간 스트리밍이 아닙니다. 외부 데이터 장애, 편중, 제목 오류, 관련 업종 부족으로 추천이 없을 수 있습니다. 키가 없는 RSS 단독 모드는 업종 관련성이 특히 제한됩니다.
- 수집 때 서버 생성 source_id를 부여하고, LLM에는 출처 ID만 선택하도록 지시합니다. 서버가 실제 수집 데이터로 출처를 조립하며 미등록 ID·중복·민감 판정·관련성 부족 항목은 제외합니다.
- 외부 기사와 사용자 입력은 신뢰할 수 없는 데이터로 프롬프트에서 분리합니다. 도구 실행이나 기사 속 지시를 따르지 않도록 합니다. 키워드 필터와 모델 판정을 함께 사용하지만 모든 민감 주제나 프롬프트 주입을 완벽하게 탐지하지는 못합니다.
- 관측 데이터와 AI 제안을 UI에서 구분합니다. 검색량·순위·신뢰도 점수는 생성하지 않습니다. 랜딩의 기존 점수는 가상 예시로 표시하며 실제 API 결과에는 없습니다. 자동 사실 검증 서비스는 아니므로 게시 전 제품 정보와 표현을 검토하세요.
- 프론트엔드는 외부 텍스트를 HTML로 삽입하지 않고 HTTP(S) 링크만 허용합니다.
- 기존 Google Apps Script의 방문/이벤트/피드백 URL, 데이터 필드, 방문 쿠키 방식을 보존합니다. 서버 측 Apps Script/Sheets 권한과 저장 성공은 저장소에서 검증할 수 없습니다. 분석 페이지는 별도의 방문 로깅을 추가하지 않습니다.
- 인메모리 rate limit: IP별 분당 5회, 서버 프로세스 전체 시간당 60회, 동시 분석 최대 3개. 재시작 시 초기화되며 복제본 사이에 공유되지 않습니다. Railway 프록시 환경에서 여러 방문자가 같은 IP로 집계될 수 있습니다. 임의 `X-Forwarded-For`는 신뢰하지 않습니다. 단일 worker/replica MVP용이며 CORS 자체는 인증 수단이 아닙니다. OpenAI 프로젝트 예산 제한도 계정에서 설정하세요.

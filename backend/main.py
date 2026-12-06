import asyncio
import os
import time
from collections import defaultdict, deque
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from marketing_agent import generate, AgentError, ConfigurationError, AgentRateLimitError, AgentTimeoutError, AgentQualityError
from schemas import BrandRequest, RecommendResponse
from trend_collector import collect_trends, CollectionError

load_dotenv(Path(__file__).with_name('.env'))
app = FastAPI(title='TrendLens AI', version='0.1.0')
origins = [v.strip() for v in os.getenv('ALLOWED_ORIGINS', 'http://localhost:5500,http://127.0.0.1:5500').split(',') if v.strip() and v.strip() != '*']
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=['GET','POST'], allow_headers=['Content-Type'], expose_headers=['Retry-After'])
visits = defaultdict(deque)
global_visits = deque()
slots = asyncio.Semaphore(3)
daily_visits = deque()
DAILY_REQUEST_LIMIT = int(os.getenv("DAILY_REQUEST_LIMIT", "100"))
if DAILY_REQUEST_LIMIT < 1:
    raise ValueError("DAILY_REQUEST_LIMIT must be a positive integer")


@app.get('/health')
async def health():
    return {'status':'ok', 'configured':bool(os.getenv('GROQ_API_KEY', '').strip() and os.getenv('GROQ_MODEL', '').strip())}


@app.post('/api/recommend', response_model=RecommendResponse)
async def recommend(brand: BrandRequest, request: Request):
    now = time.monotonic()
    # Do not trust arbitrary client-supplied X-Forwarded-For values.
    ip = request.client.host if request.client else 'unknown'
    for key in list(visits):
        while visits[key] and now - visits[key][0] >= 60:
            visits[key].popleft()
        if not visits[key]:
            del visits[key]
    while global_visits and now - global_visits[0] >= 3600:
        global_visits.popleft()
    while daily_visits and now - daily_visits[0] >= 86400:
        daily_visits.popleft()
    if len(daily_visits) >= DAILY_REQUEST_LIMIT:
        delay = max(1, int(86400 - (now-daily_visits[0])) + 1)
        raise HTTPException(429, '오늘의 분석 요청 한도에 도달했습니다. 나중에 다시 시도해주세요.', headers={'Retry-After':str(delay)})
    if len(visits[ip]) >= 5 or len(global_visits) >= 60:
        raise HTTPException(429, '요청이 많습니다. 잠시 후 다시 시도해주세요.', headers={'Retry-After':'60'})
    visits[ip].append(now)
    global_visits.append(now)
    daily_visits.append(now)
    if slots.locked():
        raise HTTPException(429, '분석 요청을 처리 중입니다. 잠시 후 다시 시도해주세요.')
    async with slots:
        try:
            if not os.getenv('GROQ_API_KEY', '').strip() or not os.getenv('GROQ_MODEL', '').strip():
                raise ConfigurationError()
            sources, warnings = await collect_trends(brand.industry)
            recommendations = await generate(brand, sources)
        except CollectionError:
            raise HTTPException(503, '최신 트렌드를 수집하지 못했습니다. 잠시 후 다시 시도해주세요.') from None
        except ConfigurationError:
            raise HTTPException(503, 'AI 서비스 설정이 준비되지 않았습니다. 운영자에게 문의해주세요.') from None
        except AgentRateLimitError as exc:
            raise HTTPException(429, 'AI 서비스 사용량 한도에 도달했습니다. 잠시 후 다시 시도해주세요.', headers={'Retry-After':str(exc.retry_after)}) from None
        except AgentTimeoutError:
            raise HTTPException(504, 'AI 분석 응답 시간이 초과되었습니다. 잠시 후 다시 시도해주세요.') from None
        except AgentQualityError as exc:
            message = ('AI 응답 일부가 한국어 기준을 충족하지 못했습니다.' if exc.code == 'non_korean'
                       else 'AI 게시 문구에 확인되지 않은 가격·혜택이 포함되어 결과를 표시하지 않았습니다. 브랜드 설명에 실제 제공 정보를 입력해주세요.')
            raise HTTPException(502, message) from None
        except AgentError:
            raise HTTPException(502, 'AI 분석을 완료하지 못했습니다. 잠시 후 다시 시도해주세요.') from None
        except Exception:
            raise HTTPException(500, '요청을 처리하지 못했습니다. 잠시 후 다시 시도해주세요.') from None
    if any(item.caption_status != 'original' for item in recommendations):
        warnings = [*warnings, '일부 게시 문구를 편집용 초안으로 대체하거나 제공하지 않았습니다. 카드의 안내를 확인해주세요.']
    return RecommendResponse(recommendations=recommendations,
        message='전략이 생성되었습니다.' if recommendations else '수집한 근거와 생성 결과를 검토했으나 관련성·품질 기준을 충족하는 추천을 찾지 못했습니다.',
        warnings=warnings, collected_count=len(sources))

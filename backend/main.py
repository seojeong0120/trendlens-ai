import asyncio
import os
import time
from collections import defaultdict, deque
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from marketing_agent import generate, AgentError, ConfigurationError
from schemas import BrandRequest, RecommendResponse
from trend_collector import collect_trends, CollectionError

load_dotenv(Path(__file__).with_name('.env'))
app = FastAPI(title='TrendLens AI', version='0.1.0')
origins = [v.strip() for v in os.getenv('ALLOWED_ORIGINS', 'http://localhost:5500,http://127.0.0.1:5500').split(',') if v.strip() and v.strip() != '*']
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=['GET','POST'], allow_headers=['Content-Type'])
visits = defaultdict(deque)
global_visits = deque()
slots = asyncio.Semaphore(3)


@app.get('/health')
async def health():
    return {'status':'ok', 'configured':bool(os.getenv('OPENAI_API_KEY') and os.getenv('OPENAI_MODEL'))}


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
    if len(visits[ip]) >= 5 or len(global_visits) >= 60:
        raise HTTPException(429, '요청이 많습니다. 잠시 후 다시 시도해주세요.', headers={'Retry-After':'60'})
    visits[ip].append(now)
    global_visits.append(now)
    if slots.locked():
        raise HTTPException(429, '분석 요청을 처리 중입니다. 잠시 후 다시 시도해주세요.')
    async with slots:
        try:
            sources, warnings = await collect_trends(brand.industry)
            recommendations = await generate(brand, sources)
        except CollectionError:
            raise HTTPException(503, '최신 트렌드를 수집하지 못했습니다. 잠시 후 다시 시도해주세요.') from None
        except ConfigurationError:
            raise HTTPException(503, 'AI 서비스 설정이 준비되지 않았습니다. 운영자에게 문의해주세요.') from None
        except AgentError:
            raise HTTPException(502, 'AI 분석을 완료하지 못했습니다. 잠시 후 다시 시도해주세요.') from None
        except Exception:
            raise HTTPException(500, '요청을 처리하지 못했습니다. 잠시 후 다시 시도해주세요.') from None
    return RecommendResponse(recommendations=recommendations,
        message='전략이 생성되었습니다.' if recommendations else '현재 수집한 최신 데이터 중 브랜드에 적합한 트렌드를 찾지 못했습니다.',
        warnings=warnings, collected_count=len(sources))

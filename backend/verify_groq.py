"""Explicit one-call verification after the user configures a Groq key."""
import asyncio
import logging
import os
from pathlib import Path
from dotenv import load_dotenv
from marketing_agent import generate, AgentError, ConfigurationError
from schemas import BrandRequest
from trend_collector import collect_trends, CollectionError


async def run():
    load_dotenv(Path(__file__).with_name('.env'))
    if not os.getenv('GROQ_API_KEY', '').strip() or not os.getenv('GROQ_MODEL', '').strip():
        print('SKIPPED: configure GROQ_API_KEY and GROQ_MODEL locally. No Groq call made.')
        return
    brand = BrandRequest(brand_name='신촌 디저트 카페',industry='카페 및 디저트',
        brand_description='수제 케이크와 시즌 음료를 판매하는 카페',target_audience='20대 대학생',
        marketing_goal='신규 고객 유입',channel='Instagram')
    try:
        sources, warnings = await collect_trends(brand.industry)
        if not sources:
            print('SKIPPED: no eligible RSS candidates. No Groq call made.')
            return
        results = await generate(brand, sources)
        assert len(results)<=3
        assert all(r.evidence.source_id in {s.source_id for s in sources} for r in results)
        print(f'PASS: one Groq call; validated recommendations={len(results)}; RSS warnings={len(warnings)}')
    except (AgentError, ConfigurationError, CollectionError):
        print('FAILED: external service or structured response verification failed. No automatic retry.')
        raise SystemExit(1) from None


if __name__ == '__main__':
    logging.basicConfig(level=logging.WARNING)
    logging.getLogger('marketing_agent').setLevel(logging.INFO)
    asyncio.run(run())

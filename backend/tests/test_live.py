"""Opt-in free RSS integration checks. These never invoke Groq."""
import asyncio
import os
import pytest
from trend_collector import collect_trends

pytestmark = pytest.mark.skipif(os.getenv('RUN_LIVE_TESTS') != '1', reason='Explicit opt-in required for live RSS')


def test_live_google_rss():
    entries,warnings=asyncio.run(collect_trends('카페 및 디저트'))
    assert len(entries)<=20
    assert not any('Google Trends RSS' in warning for warning in warnings)
    trends=[e for e in entries if e.source.startswith('Google Trends RSS')]
    print(f'Google Trends eligible retained records: {len(trends)}')
    assert trends
    for entry in entries:
        assert str(entry.url).startswith(('http://','https://'))
        assert entry.source_id and entry.collected_at and entry.published_at


def test_live_google_news_rss():
    entries,warnings=asyncio.run(collect_trends('카페 및 디저트'))
    assert not any('Google News RSS' in warning for warning in warnings)
    news=[e for e in entries if e.source.startswith('Google News RSS')]
    print(f'Google News eligible retained records: {len(news)}')
    assert news
    assert all('경유' in item.source for item in news)

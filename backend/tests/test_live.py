"""Opt-in free RSS integration check; never invokes the paid LLM."""
import asyncio
import os
import pytest
from trend_collector import collect_trends, _cache


@pytest.mark.skipif(os.getenv('RUN_LIVE_TESTS') != '1', reason='Explicit opt-in required for live network test')
def test_live_google_rss(monkeypatch):
    monkeypatch.delenv('NAVER_CLIENT_ID',raising=False)
    monkeypatch.delenv('NAVER_CLIENT_SECRET',raising=False)
    _cache.clear()
    entries,warnings=asyncio.run(collect_trends('카페'))
    assert len(entries) <= 20
    assert not any('실패' in warning for warning in warnings)
    for entry in entries:
        assert str(entry.url).startswith(('http://','https://'))
        assert entry.source_id and entry.collected_at and entry.published_at

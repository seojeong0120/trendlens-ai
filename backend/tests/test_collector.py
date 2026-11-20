import asyncio
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
import httpx
import pytest
import trend_collector as tc


def rss(title='말차 디저트', age=0):
    date = format_datetime(datetime.now(timezone.utc)-timedelta(days=age))
    return f'''<rss xmlns:ht="https://trends.google.com/trending/rss"><channel><item>
    <title>{title}</title><pubDate>{date}</pubDate><ht:news_item>
    <ht:news_item_title>{title} 신메뉴 출시</ht:news_item_title>
    <ht:news_item_url>https://example.com/news</ht:news_item_url>
    <ht:news_item_source>테스트 매체</ht:news_item_source>
    </ht:news_item></item></channel></rss>'''.encode()


def test_parse_and_safety():
    now = datetime.now(timezone.utc)
    entries = tc.parse_google(rss(), now)
    assert len(entries) == 1 and entries[0].keyword == '말차 디저트'
    assert str(entries[0].url) == 'https://example.com/news'
    assert not tc.parse_google(rss('정치 선거'), now)
    assert not tc.parse_google(rss(age=10), now)
    assert tc.source('x','x','','javascript:alert(1)','x',format_datetime(now),now) is None


def install_transport(monkeypatch, handler):
    original = httpx.AsyncClient
    monkeypatch.setattr(tc.httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handler), **kw))
    monkeypatch.delenv('NAVER_CLIENT_ID', raising=False)
    monkeypatch.delenv('NAVER_CLIENT_SECRET', raising=False)
    tc._cache.clear()


def test_collection_cache(monkeypatch):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(200, content=rss())
    install_transport(monkeypatch, handler)
    async def run():
        first, warnings = await tc.collect_trends('카페')
        second, _ = await tc.collect_trends('카페')
        assert len(first) == 1 and first == second and warnings
    asyncio.run(run())
    assert len(calls) == 1


def test_collection_failure(monkeypatch):
    install_transport(monkeypatch, lambda request: httpx.Response(503))
    with pytest.raises(tc.CollectionError):
        asyncio.run(tc.collect_trends('카페'))


def test_empty_is_not_failure(monkeypatch):
    install_transport(monkeypatch, lambda request: httpx.Response(200, content=b'<rss><channel/></rss>'))
    assert asyncio.run(tc.collect_trends('카페'))[0] == []

import asyncio
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
import httpx
import pytest
import trend_collector as tc


def rss(title='말차 디저트', age=0):
    stamp = format_datetime(datetime.now(timezone.utc)-timedelta(days=age))
    return f'''<rss xmlns:ht="https://trends.google.com/trending/rss"><channel><item>
    <title>{title}</title><pubDate>{stamp}</pubDate><ht:news_item>
    <ht:news_item_title>{title} 신메뉴 출시</ht:news_item_title>
    <ht:news_item_url>https://example.com/news</ht:news_item_url>
    <ht:news_item_source>테스트 매체</ht:news_item_source>
    </ht:news_item></item></channel></rss>'''.encode()


def news_rss(title='디저트 신제품', age=0, url='https://news.google.com/rss/articles/fixture', stamp=None):
    stamp = stamp or format_datetime(datetime.now(timezone.utc)-timedelta(days=age))
    return f'''<rss><channel><item><title>{title}</title><link>{url}</link>
    <pubDate>{stamp}</pubDate><source url="https://example.com">테스트 언론</source>
    <description>&lt;a href="https://example.com"&gt;제공된 설명&lt;/a&gt;</description>
    </item></channel></rss>'''.encode()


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
    tc._cache.clear()


def test_collection_cache(monkeypatch):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(200, content=news_rss() if request.url.host=='news.google.com' else rss())
    install_transport(monkeypatch, handler)
    async def run():
        first, warnings = await tc.collect_trends('카페 및 디저트')
        second, _ = await tc.collect_trends('카페 및 디저트')
        assert len(first) == 2 and first == second and not warnings
    asyncio.run(run())
    assert len(calls) == 2
    query = next(r.url.params for r in calls if r.url.host=='news.google.com')
    assert query['q']=='카페 및 디저트 트렌드 when:7d'
    assert query['ceid']=='KR:ko' and query['hl']=='ko' and query['gl']=='KR'


def test_collection_failure(monkeypatch):
    install_transport(monkeypatch, lambda request: httpx.Response(503))
    with pytest.raises(tc.CollectionError):
        asyncio.run(tc.collect_trends('카페'))


def test_empty_is_not_failure(monkeypatch):
    install_transport(monkeypatch, lambda request: httpx.Response(200, content=b'<rss><channel/></rss>'))
    assert asyncio.run(tc.collect_trends('카페'))[0] == []


def test_news_parse():
    now = datetime.now(timezone.utc)
    entries = tc.parse_news(news_rss(),now,'카페')
    assert len(entries)==1
    item=entries[0]
    assert item.summary=='제공된 설명' and item.keyword=='카페'
    assert '테스트 언론' in item.source and '경유' in item.source
    assert str(item.url).startswith('https://news.google.com/')
    assert tc.parse_news(news_rss().replace(b'<description>',b'<unused>').replace(b'</description>',b'</unused>'),now,'카페')[0].summary==''


@pytest.mark.parametrize('kwargs', [{'age':8},{'age':-1},{'stamp':'bad date'},{'url':'javascript:alert(1)'},{'url':'https://[invalid'},{'url':'https://user:pass@example.com'},{'title':'재난 피해자'}])
def test_news_invalid(kwargs):
    assert not tc.parse_news(news_rss(**kwargs),datetime.now(timezone.utc),'카페')


@pytest.mark.parametrize('failed_host',['news.google.com','trends.google.com'])
def test_partial_failure(monkeypatch,failed_host):
    def handler(request):
        if request.url.host==failed_host:
            return httpx.Response(500)
        return httpx.Response(200,content=news_rss() if request.url.host=='news.google.com' else rss())
    install_transport(monkeypatch,handler)
    entries,warnings=asyncio.run(tc.collect_trends('카페'))
    assert len(entries)==1 and len(warnings)==1
    assert not tc._cache


@pytest.mark.parametrize('body',[b'<html/>',b'<rss>',b'<!DOCTYPE rss [<!ENTITY x SYSTEM "file:///etc/passwd">]><rss><channel>&x;</channel></rss>'])
def test_invalid_xml(monkeypatch,body):
    install_transport(monkeypatch,lambda request:httpx.Response(200,content=body))
    with pytest.raises(tc.CollectionError):
        asyncio.run(tc.collect_trends('카페'))


def test_dedup_and_budget():
    now=datetime.now(timezone.utc)
    base=tc.parse_news(news_rss(),now,'카페')[0]
    duplicate_url=base.model_copy(update={'title':'다른 제목'})
    duplicate_title=base.model_copy(update={'url':'https://example.com/another'})
    assert len(tc.deduplicate([base,duplicate_url,duplicate_title]))==1
    with_publisher=base.model_copy(update={'title':base.title+' - 테스트 언론','url':'https://example.com/publisher'})
    assert len(tc.deduplicate([base,with_publisher]))==1
    entries=[base.model_copy(update={'title':f'기사 {n}','url':f'https://example.com/{n}'}) for n in range(30)]
    assert len(tc.deduplicate(entries))==20


def test_html_clean():
    assert tc.clean('&lt;script&gt;bad()&lt;/script&gt;<b>제목</b>')=='제목'


@pytest.mark.parametrize('summary',[
    '<b>딸기 시즌 막 올랐다…음료·디저트 쏟아진다</b> 테스트 언론',
    '딸기 시즌 막 올랐다 음료 디저트 쏟아진다',
    '딸기 시즌 막 올랐다…음료·디저트 쏟아진다! - 테스트 언론'])
def test_repeated_news_summary_removed(summary):
    from xml.sax.saxutils import escape
    title='딸기 시즌 막 올랐다…음료·디저트 쏟아진다 - 테스트 언론'
    xml=news_rss(title=title).replace('제공된 설명'.encode(),escape(summary).encode())
    item=tc.parse_news(xml,datetime.now(timezone.utc),'카페')[0]
    assert item.title==title and item.summary==''
    assert item.source.endswith('테스트 언론')
    assert str(item.url)=='https://news.google.com/rss/articles/fixture'
    assert item.published_at and item.collected_at and item.source_id


def test_distinct_news_description_preserved():
    assert not tc.redundant_summary('딸기 시즌 신제품 출시','겨울 과일 원재료와 지역 고객 특성을 살펴보는 내용입니다.','테스트 언론')

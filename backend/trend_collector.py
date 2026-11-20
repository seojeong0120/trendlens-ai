"""Read-only external collectors. No generated fallback data."""
import asyncio
import hashlib
import html
import os
import re
import time
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

import httpx
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException
from schemas import Source

RSS_URL = 'https://trends.google.com/trending/rss?geo=KR'
NS = {'ht': 'https://trends.google.com/trending/rss'}
SENSITIVE = re.compile(r'정치|대통령|국회|선거|정당|탄핵|전쟁|테러|재난|지진|홍수|참사|사망|살인|범죄|성폭|성범죄|자살|마약|폭행|구속|기소|비보|추모|사고|학대|혐오|총격|폭발|산불|화재|태풍|피해자|장례|별세|검찰|수사|성추행|도박|불륜', re.I)
_cache = {}
_lock = asyncio.Lock()


class CollectionError(Exception):
    pass


def clean(value):
    return html.unescape(re.sub(r'<[^>]*>', '', value or '')).strip()[:1500]


def date(value):
    try:
        result = parsedate_to_datetime(value)
        return result.replace(tzinfo=result.tzinfo or timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def source(keyword, title, summary, url, publisher, published, now):
    parts = urlsplit(url or '')
    if parts.scheme not in ('http', 'https') or not parts.hostname or parts.username:
        return None
    published = date(published)
    if published is None or not now - timedelta(days=7) <= published <= now + timedelta(minutes=10):
        return None
    fields = [clean(keyword), clean(title), clean(summary)]
    if not fields[0] or SENSITIVE.search(' '.join(fields)):
        return None
    return Source(source_id=hashlib.sha256((fields[0]+'|'+url).encode()).hexdigest()[:24],
                  keyword=fields[0], title=fields[1], summary=fields[2], url=url,
                  source=clean(publisher), published_at=published, collected_at=now)


def parse_google(xml, now):
    root = ElementTree.fromstring(xml)
    results = []
    for item in root.findall('./channel/item')[:40]:
        keyword = item.findtext('title', '')
        if SENSITIVE.search(' '.join(item.itertext())):
            continue
        # Keep article titles so model can judge what the search interest concerns.
        news = item.find('ht:news_item', NS)
        title = news.findtext('ht:news_item_title', '', NS) if news is not None else keyword
        summary = news.findtext('ht:news_item_snippet', '', NS) if news is not None else ''
        url = news.findtext('ht:news_item_url', '', NS) if news is not None else item.findtext('link', '')
        publisher = news.findtext('ht:news_item_source', '', NS) if news is not None else ''
        entry = source(keyword, title, summary, url, 'Google Trends RSS / '+publisher,
                       item.findtext('pubDate'), now)
        if entry:
            results.append(entry)
    return results


async def collect_trends(industry):
    key = industry.casefold()
    async with _lock:
        cached = _cache.get(key)
        if cached and time.monotonic() - cached[0] < 300:
            return cached[1], cached[2]
        now = datetime.now(timezone.utc)
        results, warnings, succeeded = [], [], 0
        async with httpx.AsyncClient(timeout=12, follow_redirects=False) as client:
            try:
                response = await client.get(RSS_URL)
                response.raise_for_status()
                results.extend(parse_google(response.content, now))
                succeeded += 1
            except (httpx.HTTPError, ValueError, ElementTree.ParseError, DefusedXmlException):
                warnings.append('Google Trends RSS 수집에 실패했습니다.')
            if os.getenv('NAVER_CLIENT_ID') and os.getenv('NAVER_CLIENT_SECRET'):
                try:
                    response = await client.get('https://openapi.naver.com/v1/search/news.json',
                        params={'query': industry, 'display': 10, 'sort': 'date'},
                        headers={'X-Naver-Client-Id': os.environ['NAVER_CLIENT_ID'],
                                 'X-Naver-Client-Secret': os.environ['NAVER_CLIENT_SECRET']})
                    response.raise_for_status()
                    for item in response.json().get('items', []):
                        entry = source(industry, item.get('title'), item.get('description'),
                            item.get('originallink') or item.get('link'), '네이버 뉴스 검색', item.get('pubDate'), now)
                        if entry:
                            results.append(entry)
                    succeeded += 1
                except (httpx.HTTPError, ValueError, TypeError):
                    warnings.append('네이버 뉴스 검색 수집에 실패했습니다.')
            else:
                warnings.append('네이버 API 미설정: Google Trends RSS만 사용했습니다.')
        if not succeeded:
            raise CollectionError()
        unique, urls, keywords = [], set(), set()
        # Reserve space for industry news if available. News exposure is not search growth.
        results = results[-10:] + results[:-10] if len(results) > 20 else results
        for entry in results:
            url, keyword = str(entry.url), entry.title.casefold()
            if url not in urls and keyword not in keywords:
                unique.append(entry)
                urls.add(url)
                keywords.add(keyword)
            if len(unique) == 20:
                break
        if len(_cache) >= 128:
            _cache.pop(next(iter(_cache)))
        _cache[key] = time.monotonic(), unique, warnings
        return unique, warnings

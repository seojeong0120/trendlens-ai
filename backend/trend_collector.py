"""Two independent, read-only RSS sources. Never invent fallback observations."""
import asyncio
import hashlib
import html
import re
import time
import unicodedata
from difflib import SequenceMatcher
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import urlsplit

import httpx
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException
from pydantic import ValidationError
from schemas import Source

RSS_URL = 'https://trends.google.com/trending/rss?geo=KR'
NEWS_RSS_URL = 'https://news.google.com/rss/search'
NS = {'ht': 'https://trends.google.com/trending/rss'}
SENSITIVE = re.compile(r'정치|대통령|국회|선거|정당|탄핵|전쟁|테러|재난|지진|홍수|참사|사망|살인|범죄|성폭|성범죄|자살|마약|폭행|구속|기소|비보|추모|사고|학대|혐오|총격|폭발|산불|화재|태풍|피해자|장례|별세|검찰|수사|성추행|도박|불륜', re.I)
_cache = {}
_lock = asyncio.Lock()


class CollectionError(Exception):
    pass


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def clean(value, limit=1500):
    parser = PlainText()
    parser.feed(html.unescape(value or ''))
    return ' '.join(' '.join(parser.parts).split())[:limit]


def date(value):
    try:
        result = parsedate_to_datetime(value)
        return result.replace(tzinfo=result.tzinfo or timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def source(keyword, title, summary, url, publisher, published, now):
    try:
        parts = urlsplit(url or '')
        if parts.scheme not in ('http', 'https') or not parts.hostname or parts.username:
            return None
        published = date(published)
        if published is None or not now - timedelta(days=7) <= published <= now + timedelta(minutes=10):
            return None
        fields = [clean(keyword,150), clean(title,300), clean(summary,500)]
        if not fields[0] or not fields[1] or SENSITIVE.search(' '.join(fields)):
            return None
        return Source(source_id=hashlib.sha256((fields[0]+'|'+url).encode()).hexdigest()[:24],
                      keyword=fields[0], title=fields[1], summary=fields[2], url=url,
                      source=clean(publisher,200), published_at=published, collected_at=now)
    except (ValueError, ValidationError):
        return None


def rss_items(xml):
    root = ElementTree.fromstring(xml)
    # An HTML error page is a source failure, unlike a legitimate empty RSS feed.
    if root.tag != 'rss' or root.find('channel') is None:
        raise ValueError('Not RSS')
    return root.findall('./channel/item')[:40]


def parse_google(xml, now):
    results = []
    for item in rss_items(xml):
        keyword = item.findtext('title', '')
        if SENSITIVE.search(clean(' '.join(item.itertext()))):
            continue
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


def redundant_summary(title, summary, publisher=''):
    def normalized(value):
        value = unicodedata.normalize('NFKC', clean(value)).casefold()
        name = clean(publisher).casefold()
        if name and value.endswith(name):
            value = value[:-len(name)].rstrip(' -|·–—')
        return re.sub(r'\W+', '', value)
    headline, description = normalized(title), normalized(summary)
    if not description:
        return True
    if not headline:
        return False
    return (headline == description or
            (min(len(headline),len(description))/max(len(headline),len(description)) >= .85 and
             SequenceMatcher(None, headline, description, autojunk=False).ratio() >= .92))


def parse_news(xml, now, industry):
    results = []
    for item in rss_items(xml):
        # Google News descriptions often repeat the headline as an HTML link;
        # retain only supplied text, never generate a summary or decode article URLs.
        publisher = item.findtext('source', '')
        entry = source(industry, item.findtext('title', ''), item.findtext('description', ''),
                       item.findtext('link', ''),
                       'Google News RSS (경유 링크·검색 증가 증거 아님) / '+publisher,
                       item.findtext('pubDate'), now)
        if entry:
            if redundant_summary(entry.title, entry.summary, publisher):
                entry = entry.model_copy(update={'summary':''})
            results.append(entry)
    return results


def deduplicate(entries, limit=20):
    unique, urls, titles = [], set(), set()
    for entry in entries:
        url, title = str(entry.url), entry.title.casefold()
        publisher = entry.source.rsplit(' / ', 1)[-1].casefold()
        if publisher and title.endswith(' - '+publisher):
            title = title[:-(len(publisher)+3)]
        title = re.sub(r'\W+', '', title)
        if url not in urls and title not in titles:
            unique.append(entry)
            urls.add(url)
            titles.add(title)
        if len(unique) == limit:
            break
    return unique


async def fetch_source(client, url, parser, label, **kwargs):
    try:
        response = await client.get(url, **kwargs)
        response.raise_for_status()
        if len(response.content) > 2_000_000:
            raise ValueError('RSS too large')
        return parser(response.content), None
    except (httpx.HTTPError, ValueError, ElementTree.ParseError, DefusedXmlException):
        return None, label+' 수집에 실패했습니다.'


async def collect_trends(industry):
    key = industry.strip().casefold()
    async with _lock:
        now = datetime.now(timezone.utc)
        cached = _cache.get(key)
        if cached and time.monotonic() - cached[0] < 300:
            # Do not extend collected_at or retain records that have aged past seven days.
            return [s for s in cached[1] if s.published_at >= now-timedelta(days=7)], list(cached[2])
        async with httpx.AsyncClient(timeout=12, follow_redirects=False) as client:
            trends, news = await asyncio.gather(
                fetch_source(client, RSS_URL, lambda xml:parse_google(xml, now), 'Google Trends RSS'),
                fetch_source(client, NEWS_RSS_URL, lambda xml:parse_news(xml, now, industry), 'Google News RSS',
                             params={'q':industry+' 트렌드 when:7d','hl':'ko','gl':'KR','ceid':'KR:ko'}))
        if trends[0] is None and news[0] is None:
            raise CollectionError()
        warnings = [warning for _, warning in (trends, news) if warning]
        # Interleave so both observation types have space in the twenty-candidate budget.
        merged = []
        for index in range(max(len(trends[0] or []), len(news[0] or []))):
            for entries, _ in (trends, news):
                if entries is not None and index < len(entries):
                    merged.append(entries[index])
        unique = deduplicate(merged)
        if len(_cache) >= 128:
            _cache.pop(next(iter(_cache)))
        # Do not cache transient failures: retry the missing source on a later request.
        if not warnings:
            _cache[key] = time.monotonic(), unique, warnings
        return unique, warnings

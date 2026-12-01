from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
import asyncio
import pytest
from fastapi.testclient import TestClient
import main
import marketing_agent as ma
from schemas import Source, Selection, AgentOutput, BrandRequest
from trend_collector import CollectionError

BRAND = dict(brand_name='신촌 카페', industry='카페', brand_description='수제 디저트',
             target_audience='20대', marketing_goal='신규 고객 유입', channel='Instagram')
SOURCE = Source(source_id='real-id',keyword='말차',title='말차 신메뉴',summary='새 디저트 출시',
                url='https://example.com/article',source='테스트 출처',
                published_at=datetime.now(timezone.utc), collected_at=datetime.now(timezone.utc))
ITEM = dict(source_id='real-id', suitable=True, sensitive=False,relevance='디저트와 관련',
            reason='제품 주제와 관련',strategy='제품 소개',content_format='릴스',
            content_idea='디저트 만드는 과정',caption='오늘의 수제 디저트를 만나보세요.',hashtags=['#디저트'])


@pytest.fixture
def client(monkeypatch):
    main.visits.clear()
    main.global_visits.clear()
    main.daily_visits.clear()
    monkeypatch.setenv("GROQ_API_KEY", "test-not-real")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setattr(main, 'collect_trends', AsyncMock(return_value=([SOURCE], [])))
    monkeypatch.setattr(main, 'generate', AsyncMock(return_value=ma.map_sources(AgentOutput(recommendations=[Selection(**ITEM)]),[SOURCE])))
    with TestClient(main.app) as client:
        yield client


def test_success(client):
    assert client.get('/health').status_code == 200
    response = client.post('/api/recommend', json=BRAND)
    assert response.status_code == 200
    assert response.json()['recommendations'][0]['evidence']['source_id'] == 'real-id'


@pytest.mark.parametrize('payload',[{}, {**BRAND,'brand_name':' '},{**BRAND,'channel':'TikTok'}, {**BRAND,'industry':'x'*151}])
def test_invalid(client,payload):
    assert client.post('/api/recommend',json=payload).status_code == 422


def test_empty(client,monkeypatch):
    monkeypatch.setattr(main,'generate',AsyncMock(return_value=[]))
    assert client.post('/api/recommend',json=BRAND).json()['recommendations'] == []


@pytest.mark.parametrize('name,error,status', [('collect_trends',CollectionError(),503),('generate',ma.AgentError('secret-key'),502),('generate',ma.ConfigurationError(),503)])
def test_failures(client,monkeypatch,name,error,status):
    monkeypatch.setattr(main,name,AsyncMock(side_effect=error))
    response=client.post('/api/recommend',json=BRAND)
    assert response.status_code == status
    assert 'secret-key' not in response.text


def test_source_validation():
    for change in [{'source_id':'invented'}, {'sensitive':True},{'suitable':False}]:
        assert not ma.map_sources(AgentOutput(recommendations=[Selection(**{**ITEM,**change})]),[SOURCE])
    result=ma.map_sources(AgentOutput(recommendations=[Selection(**ITEM)]*4),[SOURCE])
    assert len(result)==1 and result[0].evidence.url==SOURCE.url


def test_sdk_pipeline(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','test-not-real')
    monkeypatch.setenv('GROQ_MODEL','test-model')
    parsed=AgentOutput(recommendations=[Selection(**ITEM)])
    sdk=MagicMock()
    parse=AsyncMock(return_value=SimpleNamespace(usage=None,choices=[SimpleNamespace(finish_reason='stop',message=SimpleNamespace(content=parsed.model_dump_json()))]))
    sdk.chat.completions.create=parse
    context=MagicMock()
    context.__aenter__=AsyncMock(return_value=sdk)
    context.__aexit__=AsyncMock(return_value=False)
    monkeypatch.setattr(ma,'AsyncGroq',lambda **kwargs:context)
    result=asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))
    assert len(result)==1
    assert parse.call_args.kwargs['response_format']['json_schema']['strict'] is True
    assert parse.await_count == 1
    parse.side_effect=RuntimeError('secret')
    with pytest.raises(ma.AgentError):
        asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))


def test_rate_limit(client):
    for _ in range(5):
        assert client.post('/api/recommend',json=BRAND).status_code==200
    assert client.post('/api/recommend',json=BRAND).status_code==429


def test_missing_groq_key(client,monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY')
    assert client.get('/health').json()['configured'] is False
    assert client.post('/api/recommend',json=BRAND).status_code==503
    main.collect_trends.assert_not_awaited()


def test_daily_limit(client,monkeypatch):
    monkeypatch.setattr(main,'DAILY_REQUEST_LIMIT',1)
    assert client.post('/api/recommend',json=BRAND).status_code==200
    response=client.post('/api/recommend',json=BRAND)
    assert response.status_code==429 and int(response.headers['retry-after'])>60


def test_daily_window_expires(client,monkeypatch):
    import time
    monkeypatch.setattr(main,'DAILY_REQUEST_LIMIT',1)
    main.daily_visits.append(time.monotonic()-86401)
    assert client.post('/api/recommend',json=BRAND).status_code==200


@pytest.mark.parametrize('error,status,delay',[(ma.AgentRateLimitError(17),429,'17'),(ma.AgentTimeoutError(),504,None)])
def test_provider_limits(client,monkeypatch,error,status,delay):
    monkeypatch.setattr(main,'generate',AsyncMock(side_effect=error))
    response=client.post('/api/recommend',json=BRAND)
    assert response.status_code==status
    if delay:
        assert response.headers['retry-after']==delay


def test_cors_retry_header(client):
    response=client.get('/health',headers={'Origin':'http://localhost:5500'})
    assert response.headers['access-control-allow-origin']=='http://localhost:5500'
    assert 'Retry-After' in response.headers['access-control-expose-headers']

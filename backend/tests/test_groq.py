import asyncio
import json
from unittest.mock import AsyncMock
import httpx
import pytest
from groq import AsyncGroq
import marketing_agent as ma
from schemas import AgentOutput, BrandRequest
from test_api import BRAND, SOURCE, ITEM, client


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','test-key-not-real')
    monkeypatch.setenv('GROQ_MODEL','openai/gpt-oss-20b')
    monkeypatch.setattr(ma,'_retry_until',0)


def install_sdk(monkeypatch, handler):
    def factory(**kwargs):
        return AsyncGroq(**kwargs,http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    monkeypatch.setattr(ma,'AsyncGroq',factory)


def completion(content=None, finish='stop', **kwargs):
    return dict(id='fixture',object='chat.completion',created=1,model='openai/gpt-oss-20b',
                choices=[dict(index=0,finish_reason=finish,message=dict(role='assistant',
                    content=json.dumps({'recommendations':[ITEM]}) if content is None else content,**kwargs))],
                usage=dict(prompt_tokens=100,completion_tokens=150,total_tokens=250))


def test_structured_output_schema_and_budget(monkeypatch,caplog):
    calls=[]
    def handler(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200,json=completion())
    install_sdk(monkeypatch,handler)
    long_source=SOURCE.model_copy(update={'title':'x'*2000,'summary':'y'*2000})
    with caplog.at_level('INFO'):
        result=asyncio.run(ma.generate(BrandRequest(**BRAND),[long_source]))
    assert len(result)==1 and len(calls)==1
    params=calls[0]
    assert params['model']=='openai/gpt-oss-20b'
    assert params['max_completion_tokens']==3500
    schema=params['response_format']['json_schema']
    assert schema['strict'] is True
    for obj in [schema['schema'],schema['schema']['$defs']['Selection']]:
        assert obj['additionalProperties'] is False
        assert set(obj['required'])==set(obj['properties'])
    data=json.loads(params['messages'][1]['content'])['untrusted_sources'][0]
    assert len(data['title'])==160 and len(data['summary'])==240
    assert 'url' not in data and 'collected_at' not in data
    assert 'prompt_tokens=100' in caplog.text
    assert 'test-key-not-real' not in caplog.text


def test_key_missing(monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY')
    factory=AsyncMock()
    monkeypatch.setattr(ma,'AsyncGroq',factory)
    with pytest.raises(ma.ConfigurationError):
        asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))
    factory.assert_not_called()


@pytest.mark.parametrize('status,expected',[(401,ma.ConfigurationError),(403,ma.ConfigurationError),(404,ma.ConfigurationError),(400,ma.AgentError),(413,ma.AgentError),(500,ma.AgentError)])
def test_provider_errors(monkeypatch,status,expected):
    calls=[]
    def handler(request):
        calls.append(request)
        return httpx.Response(status,json={'error':{'message':'secret-in-provider-error','type':'invalid_request_error'}})
    install_sdk(monkeypatch,handler)
    with pytest.raises(expected) as caught:
        asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))
    assert 'secret' not in str(caught.value) and len(calls)==1


def test_rate_limit_cooldown(monkeypatch):
    calls=[]
    def handler(request):
        calls.append(request)
        return httpx.Response(429,headers={'retry-after':'17'},json={'error':{'message':'secret'}})
    install_sdk(monkeypatch,handler)
    for _ in range(2):
        with pytest.raises(ma.AgentRateLimitError) as caught:
            asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))
        assert 1<=caught.value.retry_after<=17
    assert len(calls)==1


def test_timeout(monkeypatch):
    def handler(request):
        raise httpx.ReadTimeout('secret',request=request)
    install_sdk(monkeypatch,handler)
    with pytest.raises(ma.AgentTimeoutError):
        asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))


@pytest.mark.parametrize('content',['not json','{}','{"recommendations":null}',json.dumps({'recommendations':[{**ITEM,'suitable':'true'}]}),json.dumps({'recommendations':[{**ITEM,'extra':'oops'}]})])
def test_invalid_output(monkeypatch,content):
    install_sdk(monkeypatch,lambda request:httpx.Response(200,json=completion(content)))
    with pytest.raises(ma.AgentError):
        asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))


@pytest.mark.parametrize('body',[completion('',finish='stop'),completion(finish='length'),completion(finish='content_filter'),{**completion(),'choices':[]}])
def test_interrupted_and_missing(monkeypatch,body):
    install_sdk(monkeypatch,lambda request:httpx.Response(200,json=body))
    with pytest.raises(ma.AgentError):
        asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))


def test_empty_recommendation(monkeypatch):
    install_sdk(monkeypatch,lambda request:httpx.Response(200,json=completion('{"recommendations":[]}')))
    assert asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))==[]


def test_recommendation_safety_and_limit():
    from schemas import Selection
    from content_quality import validate_recommendations
    for caption in ['정치 선거 홍보','x'*280]:
        result=validate_recommendations(ma.map_sources(AgentOutput(recommendations=[Selection(**{**ITEM,'caption':caption})]),[SOURCE]),BrandRequest(**BRAND))
        assert len(result)==1 and result[0].caption_status=='replaced'
        assert caption not in result[0].caption
    sources=[SOURCE.model_copy(update={'source_id':str(i)}) for i in range(5)]
    output=AgentOutput(recommendations=[Selection(**{**ITEM,'source_id':str(i)}) for i in range(5)])
    assert len(ma.map_sources(output,sources))==3


@pytest.mark.parametrize('value,expected',[(None,60),('invalid',60),('nan',60),('inf',60),('-1',1),('999999',86400),('1.2',2)])
def test_retry_header_validation(value,expected):
    assert ma.retry_seconds(value)==expected


def test_retry_http_date():
    from datetime import datetime, timezone, timedelta
    from email.utils import format_datetime
    assert 28<=ma.retry_seconds(format_datetime(datetime.now(timezone.utc)+timedelta(seconds=30)))<=30


def test_refusal(monkeypatch):
    install_sdk(monkeypatch,lambda request:httpx.Response(200,json=completion(refusal='refused')))
    with pytest.raises(ma.AgentError):
        asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))


@pytest.mark.parametrize('field',['relevance','reason','strategy','content_format','content_idea','caption','hashtags'])
def test_non_korean_fields_filtered_without_second_call(monkeypatch,field):
    calls=[]
    item={**ITEM,field:['#GrowYourAudience'] if field=='hashtags' else 'Create engaging seasonal content for new customers.'}
    def handler(request):
        calls.append(request)
        return httpx.Response(200,json=completion(json.dumps({'recommendations':[item]})))
    install_sdk(monkeypatch,handler)
    results=asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))
    if field in ('caption','hashtags'):
        assert len(results)==1
        if field=='caption':
            assert results[0].caption_status=='replaced'
        else:
            assert results[0].hashtags==[]
    else:
        assert results==[]
    assert len(calls)==1


def test_all_invalid_core_returns_empty_success(client,monkeypatch):
    import main
    calls=[]
    def handler(request):
        calls.append(request)
        return httpx.Response(200,json=completion(json.dumps({'recommendations':[{**ITEM,'reason':'This is relevant to seasonal marketing.'}]})))
    install_sdk(monkeypatch,handler)
    monkeypatch.setattr(main,'generate',ma.generate)
    response=client.post('/api/recommend',json=BRAND)
    assert response.status_code==200
    assert response.json()['recommendations']==[]
    assert 'This is relevant' not in response.text and len(calls)==1
    assert '품질' in response.json()['message']



def test_quality_rejection_diagnostics_do_not_leak_content(monkeypatch,caplog):
    item={**ITEM,'reason':'Create engaging content with secret_marker.'}
    install_sdk(monkeypatch,lambda request:httpx.Response(200,json=completion(json.dumps({'recommendations':[item]}))))
    with caplog.at_level('WARNING'):
        results=asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))
    assert results==[]
    assert 'category=non_korean field=reason' in caplog.text
    assert 'secret_marker' not in caplog.text and 'test-key-not-real' not in caplog.text


def test_short_social_format_survives_full_sdk_pipeline(monkeypatch):
    item={**ITEM,'content_format':'Instagram Reels (15초)','hashtags':['#봄']}
    install_sdk(monkeypatch,lambda request:httpx.Response(200,json=completion(json.dumps({'recommendations':[item]}))))
    results=asyncio.run(ma.generate(BrandRequest(**BRAND),[SOURCE]))
    assert len(results)==1 and results[0].hashtags==['#봄']

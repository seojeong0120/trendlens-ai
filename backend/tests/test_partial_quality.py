import asyncio
import json
from unittest.mock import AsyncMock
import httpx
import pytest
import main
import marketing_agent as ma
import content_quality as cq
from schemas import AgentOutput, Selection, BrandRequest, Recommendation
from test_api import BRAND, SOURCE, ITEM, client
from test_groq import install_sdk, completion


def mapped(items):
    sources=[SOURCE.model_copy(update={'source_id':str(i)}) for i in range(len(items))]
    output=AgentOutput(recommendations=[Selection(**{**ITEM,'source_id':str(i),**changes}) for i,changes in enumerate(items)])
    return ma.map_sources(output,sources,limit=20)


def test_one_bad_caption_keeps_all_three_strategies():
    original=mapped([{}, {'caption':'오늘만 20% 할인! 신메뉴 케이크 3,000원'}, {}])
    results=cq.validate_recommendations(original,BrandRequest(**BRAND))
    assert len(results)==3
    assert [r.caption_status for r in results]==['original','replaced','original']
    for before,after in zip(original,results):
        for field in ['evidence',*cq.CORE_FIELDS]:
            assert getattr(before,field)==getattr(after,field)
    assert '20%' not in results[1].caption and '3,000원' not in results[1].caption
    cq.validate_caption(results[1].caption,BrandRequest(**BRAND))
    assert results[1].caption_notice and '[' in results[1].caption
    assert results[0].caption==original[0].caption


def test_invalid_core_excluded_without_losing_valid_sibling():
    results=cq.validate_recommendations(mapped([{'reason':'Create content for your audience.'},{}]),BrandRequest(**BRAND))
    assert len(results)==1 and results[0].evidence.source_id=='1'
    assert cq.validate_recommendations(mapped([{'strategy':'Create campaigns for more customers.'}]*3),BrandRequest(**BRAND))==[]


def test_failed_safe_replacement_keeps_strategy_but_no_caption(monkeypatch):
    monkeypatch.setattr(cq,'build_safe_caption',lambda:'미확정 90% 할인 혜택을 받으세요.')
    results=cq.validate_recommendations(mapped([{'caption':'신메뉴를 1,000원에 판매합니다.'}]),BrandRequest(**BRAND))
    assert len(results)==1 and results[0].strategy==ITEM['strategy']
    assert results[0].caption=='' and results[0].caption_status=='unavailable'
    assert results[0].caption_notice and '90%' not in results[0].model_dump_json()


def test_provided_price_offer_and_caption_remain_original():
    brand=BrandRequest(**{**BRAND,'brand_description':'예약 가능. 케이크 5,000원, 10% 할인 행사 운영'})
    results=cq.validate_recommendations(mapped([{'caption':'케이크 5000원, 10% 할인 행사와 예약을 확인하세요.'}]),brand)
    assert results[0].caption_status=='original' and results[0].caption_notice is None
    assert '10%' in results[0].caption


def test_offer_with_rate_placeholder_still_cannot_assert_active_event():
    results=cq.validate_recommendations(mapped([{'caption':'[판매 확정 제품명]을 소개합니다. [확정 할인율] 할인 행사 진행 중!'}]),BrandRequest(**BRAND))
    assert results[0].caption_status=='replaced'
    assert '행사 진행 중' not in results[0].caption


def test_unknown_source_never_gets_replacement():
    output=AgentOutput(recommendations=[Selection(**{**ITEM,'source_id':'invented','caption':'오늘 90% 할인!'})])
    assert cq.validate_recommendations(ma.map_sources(output,[SOURCE]),BrandRequest(**BRAND))==[]


def test_only_safe_tags_retained():
    results=cq.validate_recommendations(mapped([{'hashtags':['#디저트','GrowYourAudience','#무료쿠폰','#예약가능']}]),BrandRequest(**BRAND))
    assert results[0].hashtags==['#디저트']


def test_x_caption_replaced_and_final_copy_fits():
    brand=BrandRequest(**{**BRAND,'channel':'X'})
    results=cq.validate_recommendations(mapped([{'caption':'디저트를 소개합니다. '*50,'hashtags':['#디저트'*10,'#카페'*10]}]),brand)
    assert results[0].caption_status=='replaced'
    assert len(cq.combined_post(results[0].caption,results[0].hashtags))<=280


def test_empty_caption_preserves_strategy():
    result=cq.validate_recommendations(mapped([{'caption':''}]),BrandRequest(**BRAND))[0]
    assert result.caption_status=='replaced' and result.strategy==ITEM['strategy']


def test_sensitive_source_or_strategy_still_excluded():
    badsource=SOURCE.model_copy(update={'title':'정치 선거 기사'})
    assert not ma.map_sources(AgentOutput(recommendations=[Selection(**ITEM)]),[badsource])
    assert not mapped([{'strategy':'정치 선거 홍보 전략'}])


def test_valid_fourth_candidate_survives_first_three_bad_cores(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','test-not-real')
    monkeypatch.setenv('GROQ_MODEL','openai/gpt-oss-20b')
    monkeypatch.setattr(ma,'_retry_until',0)
    sources=[SOURCE.model_copy(update={'source_id':str(i)}) for i in range(4)]
    items=[{**ITEM,'source_id':str(i),'reason':'Invalid English explanation for this brand.' if i<3 else ITEM['reason']} for i in range(4)]
    calls=[]
    def handler(request):
        calls.append(request)
        return httpx.Response(200,json=completion(json.dumps({'recommendations':items})))
    install_sdk(monkeypatch,handler)
    result=asyncio.run(ma.generate(BrandRequest(**BRAND),sources))
    assert len(result)==1 and result[0].evidence.source_id=='3' and len(calls)==1


def test_partial_success_api_uses_one_sdk_call(client,monkeypatch):
    sources=[SOURCE.model_copy(update={'source_id':str(i)}) for i in range(3)]
    items=[{**ITEM,'source_id':str(i),'caption':'오늘 10% 할인, 케이크 1000원!' if i==1 else ITEM['caption']} for i in range(3)]
    calls=[]
    def handler(request):
        calls.append(request)
        return httpx.Response(200,json=completion(json.dumps({'recommendations':items})))
    install_sdk(monkeypatch,handler)
    monkeypatch.setattr(ma,'_retry_until',0)
    monkeypatch.setattr(main,'collect_trends',AsyncMock(return_value=(sources,[])))
    monkeypatch.setattr(main,'generate',ma.generate)
    response=client.post('/api/recommend',json=BRAND)
    assert response.status_code==200 and len(calls)==1
    data=response.json()
    assert len(data['recommendations'])==3 and data['warnings']
    assert data['recommendations'][1]['caption_status']=='replaced'
    assert '10%' not in response.text and '1000원' not in response.text
    assert {r['evidence']['source_id'] for r in data['recommendations']}=={'0','1','2'}


def test_optional_caption_metadata_is_backwards_compatible():
    old=dict(evidence=SOURCE,**{k:v for k,v in ITEM.items() if k not in ('source_id','suitable','sensitive')})
    item=Recommendation(**old)
    assert item.caption_status=='original' and item.caption_notice is None

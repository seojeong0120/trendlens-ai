import pytest
from content_quality import (korean_text, normalize_hashtags, normalize_caption,
    combined_post, validate_recommendations, validate_caption_facts, QualityError)
from schemas import AgentOutput, BrandRequest, Selection
from marketing_agent import map_sources, SYSTEM
from test_api import BRAND, SOURCE, ITEM


@pytest.mark.parametrize('field',['relevance','reason','strategy','content_format','content_idea','caption','hashtags'])
def test_english_prose_rejected(field):
    assert not korean_text('Create engaging seasonal content for your audience.',field)
    assert not korean_text('한 Create engaging seasonal content for your audience.',field)


def test_english_sentence_inside_korean_paragraph_rejected():
    assert not korean_text('브랜드의 제품과 고객 특성을 고려한 콘텐츠를 제안합니다. '*5+'Create new seasonal campaigns for your followers.', 'reason')


@pytest.mark.parametrize('text,field,brand',[
    ('Instagram Reels로 브랜드 이야기를 전하고 CTA를 제시하세요.','strategy','신촌 카페'),
    ('SNS 콘텐츠에 자연스러운 참여 문구를 추가하세요.','content_idea','신촌 카페'),
    ('Instagram Reels','content_format','신촌 카페'),
    ('Blue Bottle의 시즌 메뉴를 소개하는 콘텐츠를 검토하세요.','strategy','신촌 카페'),
    ('#BlueBottle','hashtags','BlueBottle'),('#SNS','hashtags','신촌 카페'),
    ('Starbucks Instagram Reels 콘텐츠','content_format','신촌 카페'),
    ('Apple iPhone Pro 콘텐츠','content_idea','신촌 카페'),
    ('#카페스타그램','hashtags','신촌 카페')])
def test_marketing_terms_and_brand_names_allowed(text,field,brand):
    assert korean_text(text,field,brand)


def test_normalized_tags_and_copy():
    tags=normalize_hashtags(['신촌디저트카페','##딸기시즌','#딸기시즌','＃SNS','#sns','카페스타그램'])
    assert tags==['#신촌디저트카페','#딸기시즌','#SNS','#카페스타그램']
    caption=normalize_caption('오늘의 디저트 #딸기시즌 ##딸기시즌 ＃SNS')
    post=combined_post(caption,tags)
    assert post.count('#딸기시즌')==1 and post.count('#SNS')==1
    assert post.endswith('#신촌디저트카페 #카페스타그램')


def test_mapping_normalizes_without_modifying_evidence():
    item=Selection(**{**ITEM,'hashtags':['디저트','##디저트','#SNS']})
    result=map_sources(AgentOutput(recommendations=[item]),[SOURCE])[0]
    assert result.hashtags==['#디저트','#SNS']
    assert result.evidence.model_dump()==SOURCE.model_dump()


@pytest.mark.parametrize('caption',['오늘만 10% 할인받으세요.','케이크는 5,000원입니다.','신메뉴 딸기 케이크를 판매합니다.','무료 쿠폰을 받으세요.','예약으로 주문하세요.','10% 할인! [예약 기능 확인]'])
def test_unconfirmed_caption_claims_rejected(caption):
    with pytest.raises(QualityError):
        validate_caption_facts(caption,BrandRequest(**BRAND))


def test_placeholder_and_strategy_proposals_allowed():
    item=Selection(**{**ITEM,'strategy':'시즌 한정 신메뉴와 할인 이벤트 도입을 검토하세요.',
        'caption':'[판매 확정 제품명]을 소개합니다. [확정 가격 및 할인 정보]를 확인해주세요.'})
    results=map_sources(AgentOutput(recommendations=[item]),[SOURCE])
    validate_recommendations(results,BrandRequest(**BRAND))


def test_supplied_price_and_feature_allowed():
    brand=BrandRequest(**{**BRAND,'brand_description':'케이크 5,000원, 10% 할인과 예약 서비스를 제공합니다.'})
    validate_caption_facts('케이크는 5000원입니다. 10% 할인과 예약 서비스를 확인하세요.',brand)


def test_prompt_and_schema_language_rules():
    schema=AgentOutput.model_json_schema()
    fields=schema['$defs']['Selection']['properties']
    for field in ['relevance','reason','strategy','content_format','content_idea','caption','hashtags']:
        assert '한국어' in fields[field]['description']
    assert 'OUTPUT LANGUAGE REQUIREMENTS' in SYSTEM
    assert '기사 전문을 읽거나 검증했다고 표현하지 마세요' in SYSTEM
    assert '[판매 확정 제품명]' in SYSTEM
    assert schema['additionalProperties'] is False


@pytest.mark.parametrize('phrase',['Buy now!','Grow your audience.','This works.'])
def test_short_english_sentences_inside_korean_rejected(phrase):
    assert not korean_text('브랜드의 이야기를 한국어로 자연스럽게 전달하세요. '+phrase, 'caption')


@pytest.mark.parametrize('text,field',[
    ('Instagram Reels (15초)','content_format'),
    ('Instagram Reels (15s)','content_format'),
    ('YouTube Shorts (30 sec)','content_format'),
    ('Instagram Feed','content_format'),('Instagram Stories','content_format'),
    ('YouTube Shorts (30초)','content_format'),('#봄','hashtags'),('#빵','hashtags')])
def test_short_valid_social_labels_not_rejected(text,field):
    assert korean_text(text,field,'신촌 카페')


@pytest.mark.parametrize('text,field',[
    ('Instagram Reels create more sales','content_format'),
    ('한 Create content for customers','reason'),('#봄GrowYourAudience','hashtags')])
def test_short_label_fix_keeps_english_prose_rejection(text,field):
    assert not korean_text(text,field,'신촌 카페')

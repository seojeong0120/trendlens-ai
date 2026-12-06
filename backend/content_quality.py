"""Local output checks and social-text normalization; no additional API calls."""
import re
import logging
from trend_collector import SENSITIVE
import unicodedata

TEXT_FIELDS = ('relevance', 'reason', 'strategy', 'content_format', 'content_idea', 'caption')
# Labels/terms are allowed, but do not exempt surrounding English explanations.
TERMS = ('YouTube Shorts', 'Instagram Reels', 'Call To Action', 'Content Marketing',
         'Instagram', 'YouTube', 'Shorts', 'Reels', 'TikTok', 'Facebook', 'Google',
         'SNS', 'CTA', 'UGC', 'SEO', 'ROAS', 'ROI', 'KPI', 'CPC', 'CPM', 'CRM',
         'DM', 'B2B', 'B2C', 'AI', 'API', 'Blog', 'X',
         'Feed', 'Story', 'Stories', 'Carousel', 'Reel')
HASHTAG = re.compile(r'#+(\w+)', re.UNICODE)


class QualityError(ValueError):
    def __init__(self, message, code='invalid_quality', field=None):
        super().__init__(message)
        self.code = code
        self.field = field


def normalize_hashtags(values):
    result, used = [], set()
    for value in values:
        value = unicodedata.normalize('NFKC', value)
        for token in re.findall(r'\w+', value, re.UNICODE):
            key = token.casefold()
            if key not in used:
                used.add(key)
                result.append('#'+token)
    return result


def normalize_caption(caption):
    used = set()
    def replace(match):
        token = unicodedata.normalize('NFKC', match.group(1))
        if token.casefold() in used:
            return ''
        used.add(token.casefold())
        return '#'+token
    return HASHTAG.sub(replace, caption.replace('＃', '#')).strip()


def combined_post(caption, hashtags):
    caption = normalize_caption(caption)
    present = {m.casefold() for m in HASHTAG.findall(caption.replace('＃','#'))}
    extras = [tag for tag in normalize_hashtags(hashtags) if tag[1:].casefold() not in present]
    return caption + ('\n\n'+' '.join(extras) if extras else '')


def korean_text(text, field, brand_name=''):
    """A conservative script/phrase heuristic, not a full language classifier.

    Ignore common labels and the supplied brand; require substantive Hangul in
    prose, reject long Latin-only phrases even inside otherwise Korean text.
    Short format labels and proper-noun hashtags may consist only of known terms.
    """
    value = unicodedata.normalize('NFKC', text).strip()
    for term in sorted((*TERMS, brand_name), key=len, reverse=True):
        if term:
            value = re.sub(r'(?<![A-Za-z0-9])'+re.escape(term)+r'(?![A-Za-z0-9])', '', value, flags=re.I)
    if field == 'content_format':
        value = re.sub(r'(?<=\d)\s*(?:seconds?|secs?|s|minutes?|mins?|fps)\b', '', value, flags=re.I)
    # Distinguish short proper-name mentions from English commands/sentences.
    english_clues = {'use','create','boost','grow','increase','promote','engage',
                     'discover','buy','shop','get','try','enjoy','drive','build',
                     'attract','reach','this','your','our','we','is','are'}
    for phrase in re.findall(r'[A-Za-z]+(?:[\s,;:\'"-]+[A-Za-z]+)+', value):
        words = re.findall(r'[A-Za-z]+', phrase.lower())
        if len(words) >= 4 or any(word in english_clues for word in words):
            return False
    hangul = len(re.findall(r'[가-힣]', value))
    # Short proper-name mentions such as Starbucks or Apple iPhone Pro are
    # acceptable inside Korean prose; never exempt English-only prose this way.
    names = re.findall(r'\b[A-Z][a-zA-Z0-9]*\b|\b[a-z]+[A-Z][a-zA-Z0-9]*\b', value)
    if hangul >= 2 and len(names) <= 3:
        for name in names:
            value = re.sub(r'(?<![A-Za-z0-9])'+re.escape(name)+r'(?![A-Za-z0-9])', '', value)
    latin = len(re.findall(r'[A-Za-z]', value))
    if not hangul and not latin:
        return field in ('content_format', 'hashtags') and bool(re.search(r'[A-Za-z가-힣]', text))
    if field == 'hashtags' and hangul >= 1 and latin == 0:
        return True
    if field == 'content_format' and latin == 0 and any(
            re.search(r'(?<![A-Za-z0-9])'+re.escape(term)+r'(?![A-Za-z0-9])', text, re.I)
            for term in TERMS):
        return True
    if hangul < 2 or hangul/(hangul+latin) < .4:
        return False
    return True


logger = logging.getLogger(__name__)
CORE_FIELDS = tuple(field for field in TEXT_FIELDS if field != 'caption')
REPLACED_NOTICE = '게시 문구가 품질 기준을 충족하지 않아 편집용 초안으로 대체했습니다. [확인 항목]을 실제 제공 정보로 수정한 후 게시하세요.'
UNAVAILABLE_NOTICE = '안전한 게시 문구를 제공하지 못했습니다. 위 전략을 참고하여 실제 제공 정보로 직접 작성해주세요.'


def build_safe_caption():
    # No brand/article text is interpolated; an untrusted brand name cannot
    # introduce products, offers, instructions or numbers into the replacement.
    return '우리 브랜드의 이야기를 소개합니다.\n[실제 제공 중인 제품·서비스의 특징을 확인해 작성해주세요.]'


def validate_caption(caption, brand):
    if not caption.strip() or len(caption) > 10000 or not korean_text(caption, 'caption', brand.brand_name):
        raise QualityError('Invalid caption language', 'non_korean', 'caption')
    if SENSITIVE.search(caption):
        raise QualityError('Sensitive caption', 'sensitive', 'caption')
    validate_caption_facts(caption, brand)
    if brand.channel == 'X' and len(caption) > 280:
        raise QualityError('Caption too long', 'too_long', 'caption')


def validate_recommendations(recommendations, brand):
    accepted = []
    for index, item in enumerate(recommendations):
        try:
            for field in CORE_FIELDS:
                value = getattr(item, field)
                if not value.strip() or len(value) > 10000 or not korean_text(value, field, brand.brand_name):
                    raise QualityError('Invalid core language', 'non_korean', field)
                if SENSITIVE.search(value):
                    raise QualityError('Sensitive core field', 'sensitive', field)
        except QualityError as exc:
            logger.warning('recommendation_rejected index=%s category=%s field=%s', index, exc.code, exc.field)
            continue
        tags = []
        for tag in normalize_hashtags(item.hashtags):
            try:
                if len(tag)>100 or not korean_text(tag, 'hashtags', brand.brand_name) or SENSITIVE.search(tag):
                    raise QualityError('Invalid hashtag', 'invalid_tag', 'hashtags')
                validate_caption_facts(tag, brand)
            except QualityError:
                logger.warning('recommendation_tag_removed index=%s', index)
                continue
            tags.append(tag)
        caption, status, notice = normalize_caption(item.caption), 'original', None
        try:
            validate_caption(caption, brand)
        except QualityError as exc:
            logger.warning('recommendation_caption_replaced index=%s category=%s field=caption', index, exc.code)
            caption = build_safe_caption()
            try:
                validate_caption(caption, brand)
                status, notice = 'replaced', REPLACED_NOTICE
            except QualityError:
                caption, status, notice = '', 'unavailable', UNAVAILABLE_NOTICE
                logger.warning('recommendation_caption_unavailable index=%s', index)
        if brand.channel == 'X' and caption:
            while tags and len(combined_post(caption,tags)) > 280:
                tags.pop()
        accepted.append(item.model_copy(update={'caption':caption, 'hashtags':tags,
                        'caption_status':status, 'caption_notice':notice}))
        if len(accepted)==3:
            break
    return accepted


def validate_caption_facts(caption, brand):
    """Reject obvious unsupported offers, not infer truth from news.

    Broader product/semantic verification remains a prompt + human-review task.
    Bracketed editable placeholders are permitted; fixed numbers never become
    supported merely because an unrelated placeholder exists elsewhere.
    """
    supplied = brand.brand_name+' '+brand.industry+' '+brand.brand_description
    fixed = re.sub(r'\[[^\]\n]+\]', '', caption)
    amount_pattern = r'\d[\d,.]*\s*(?:%|퍼센트|원)'
    def amount(value):
        return re.sub(r'[\s,]', '', value).replace('퍼센트', '%')
    supplied_amounts = {amount(value) for value in re.findall(amount_pattern, supplied)}
    for claim in re.findall(amount_pattern, fixed):
        if amount(claim) not in supplied_amounts:
            raise QualityError('Unconfirmed price or discount in caption', 'unconfirmed_caption', 'caption')
    for feature in ('할인', '쿠폰', '무료', '증정', '예약', '한정', '신메뉴', '신제품', '출시'):
        if feature in fixed and feature not in supplied:
            raise QualityError('Unconfirmed offer or feature in caption', 'unconfirmed_caption', 'caption')

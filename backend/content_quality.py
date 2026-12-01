"""Local output checks and social-text normalization; no additional API calls."""
import re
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


def validate_recommendations(recommendations, brand):
    for item in recommendations:
        for field in TEXT_FIELDS:
            if not korean_text(getattr(item, field), field, brand.brand_name):
                raise QualityError('Generated text must follow Korean language rules', 'non_korean', field)
        for hashtag in item.hashtags:
            if not korean_text(hashtag, 'hashtags', brand.brand_name):
                raise QualityError('Generated hashtags must follow Korean language rules', 'non_korean', 'hashtags')
        validate_caption_facts(item.caption, brand)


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
    placeholders = ' '.join(re.findall(r'\[([^\]\n]+)\]', caption))
    for feature in ('할인', '쿠폰', '무료', '증정', '예약', '한정', '신메뉴', '신제품', '출시'):
        if feature in fixed and feature not in supplied and feature not in placeholders:
            raise QualityError('Unconfirmed offer or feature in caption', 'unconfirmed_caption', 'caption')

'use strict';
const form = document.getElementById('brand-form');
const generateButton = document.getElementById('generate');
const statusBox = document.getElementById('status');
const results = document.getElementById('results');
const panel = document.querySelector('.results-panel');
let pending = false;
function trackAnalysisEvent(event) {
  try { Promise.resolve(window.TrendLensAnalytics?.trackEvent(event)).catch(() => {}); }
  catch { /* Analytics must never affect strategy generation or copying. */ }
}
trackAnalysisEvent('analysis_view');
function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}
function field(parent, title, value) {
  parent.append(node('h4', title), node('p', value));
}
function safeURL(value) {
  try { const url = new URL(value); return ['https:', 'http:'].includes(url.protocol) ? url.href : null; }
  catch { return null; }
}
function timestamp(value) {
  const date = new Date(value);
  return value && !Number.isNaN(date.getTime()) ? date.toLocaleString('ko-KR', {timeZone: 'Asia/Seoul'}) + ' KST' : '제공되지 않음';
}
function normalizedTags(values) {
  const used = new Set();
  const tags = [];
  for (const value of values) {
    for (const token of value.normalize('NFKC').match(/[\p{L}\p{N}_]+/gu) || []) {
      const key = token.toLowerCase();
      if (!used.has(key)) { used.add(key); tags.push('#' + token); }
    }
  }
  return tags;
}
function socialPost(caption, values) {
  const used = new Set();
  const text = caption.replace(/＃/g, '#').replace(/#+([\p{L}\p{N}_]+)/gu, (_, token) => {
    token = token.normalize('NFKC');
    const key = token.toLowerCase();
    if (used.has(key)) return '';
    used.add(key); return '#' + token;
  }).trim();
  const extra = normalizedTags(values).filter(tag => !used.has(tag.slice(1).toLowerCase()));
  return text + (extra.length ? '\n\n' + extra.join(' ') : '');
}
function duplicateSummary(source) {
  const publisher = source.source.split(' / ').at(-1).trim().toLowerCase();
  const normalize = text => {
    let value = text.normalize('NFKC').toLowerCase().trim();
    if (publisher && value.endsWith(publisher)) value = value.slice(0, -publisher.length);
    return value.replace(/[^\p{L}\p{N}_]/gu, '');
  };
  return normalize(source.summary) === normalize(source.title);
}
function renderCard(item) {
  const card = node('article', undefined, 'trend-card');
  if (!item || !item.evidence || !['relevance','reason','strategy','content_format','content_idea'].every(key => typeof item[key] === 'string' && item[key].trim()) || !Array.isArray(item.hashtags)) {
    throw new Error('분석 결과 형식이 올바르지 않습니다. 잠시 후 다시 시도해주세요.');
  }
  const source = item.evidence;
  const news = source.source.startsWith('Google News RSS');
  const tags = normalizedTags(item.hashtags);
  card.append(node('span', news ? '관측 데이터 · 기사 원문 제목' : '관측 데이터 · 검색 키워드', 'source-badge'), node('h3', news ? source.title : source.keyword));
  const evidence = node('div', undefined, 'evidence-box');
  if (!news) evidence.append(node('p', source.title));
  if (source.summary && !duplicateSummary(source)) evidence.append(node('p', source.summary));
  else evidence.append(node('p', '출처에서 별도 요약을 제공하지 않았습니다.', 'fine'));
  const url = safeURL(source.url);
  if (url) {
    const googleNews = new URL(url).hostname === 'news.google.com';
    const link = node('a', (googleNews ? '기사 확인 (Google News 경유) · ' : '원문 확인 · ') + source.source);
    link.href = url; link.target = '_blank'; link.rel = 'noopener noreferrer'; evidence.append(link);
  }
  evidence.append(node('p', '발행/트렌드 시작: ' + timestamp(source.published_at), 'fine'),
    node('p', '수집: ' + timestamp(source.collected_at), 'fine'));
  card.append(evidence, node('p', 'AI 생성 제안 · 게시 전 사실관계를 확인하세요', 'ai-label'));
  field(card, '브랜드와의 관련성', item.relevance);
  field(card, '선정 이유', item.reason);
  field(card, '추천 마케팅 전략 · 실행 전 검토할 제안', item.strategy);
  field(card, '콘텐츠 형식 · 아이디어', item.content_format + '\n' + item.content_idea);
  card.append(node('h4', '게시용 문구'));
  if (item.caption_notice) card.append(node('p', item.caption_notice, 'fine'));
  const hasCaption = item.caption_status !== 'unavailable' && typeof item.caption === 'string' && item.caption.trim();
  if (!hasCaption) {
    if (!item.caption_notice) card.append(node('p', '게시 문구를 제공하지 못했습니다. 실제 제공 정보로 직접 작성해주세요.', 'fine'));
    if (tags.length) card.append(node('p', tags.join(' '), 'hashtags'));
    return card;
  }
  card.append(node('p', '제품·가격·혜택·기능의 실제 제공 여부와 [확인 항목]을 검토·수정한 후 게시하세요.', 'fine'), node('p', socialPost(item.caption, []), 'caption'), node('p', tags.join(' '), 'hashtags'));
  const copy = node('button', '문구와 해시태그 복사', 'copy-button'); copy.type = 'button';
  copy.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(socialPost(item.caption, tags));
      document.getElementById('copy-status').textContent = '클립보드에 복사했습니다.';
      trackAnalysisEvent('copy_click');
    } catch {
      document.getElementById('copy-status').textContent = '복사하지 못했습니다. 문구를 직접 선택해 복사해주세요.';
    }
  });
  card.append(copy); return card;
}
form.addEventListener('submit', async event => {
  event.preventDefault();
  if (pending || !form.reportValidity()) return;
  const payload = Object.fromEntries(new FormData(form));
  for (const key of Object.keys(payload)) {
    payload[key] = payload[key].trim();
    if (!payload[key]) { form.elements[key].focus(); statusBox.hidden = false; statusBox.className = 'state-box error'; statusBox.textContent = '모든 항목을 입력해주세요.'; return; }
  }
  const base = (window.TRENDLENS_API_URL || '').replace(/\/$/, '');
  if (!base) { trackAnalysisEvent('generate_click'); trackAnalysisEvent('generate_error'); statusBox.hidden = false; statusBox.className = 'state-box error'; statusBox.textContent = '분석 서비스 연결을 준비 중입니다. 잠시 후 다시 방문해주세요.'; return; }
  pending = true; trackAnalysisEvent('generate_click'); let outcome = 'generate_error'; generateButton.disabled = true; generateButton.textContent = '전략 생성 중…'; panel.setAttribute('aria-busy', 'true');
  results.replaceChildren(); document.getElementById('warnings').textContent = ''; document.getElementById('copy-status').textContent = '';
  statusBox.hidden = false; statusBox.className = 'state-box loading'; statusBox.textContent = '최신 트렌드를 수집하고 브랜드와의 관련성을 분석하고 있습니다. 첫 요청이나 오랜만의 접속은 무료 서버를 시작하느라 1분 이상 걸릴 수 있습니다. 요청을 다시 누르지 말고 잠시 기다려주세요.';
  const controller = new AbortController(); const timer = setTimeout(() => controller.abort(), 180000);
  try {
    const response = await fetch(base + '/api/recommend', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),signal:controller.signal});
    if (!(response.headers.get('Content-Type') || '').includes('application/json')) {
      throw new Error('서버가 시작 중이거나 일시적으로 응답하지 않습니다. 잠시 후 다시 시도해주세요.');
    }
    const data = await response.json();
    if (!response.ok) {
      const messages = {422:'입력 내용을 확인해주세요.',429:'요청이 많습니다. 잠시 후 다시 시도해주세요.',502:'AI 분석을 완료하지 못했습니다.',503:'분석 서비스를 이용할 수 없습니다. 잠시 후 다시 시도해주세요.',504:'AI 분석 응답 시간이 초과되었습니다. 잠시 후 다시 시도해주세요.'};
      const qualityMessages = ['AI 응답 일부가 한국어 기준을 충족하지 못했습니다.', 'AI 게시 문구에 확인되지 않은 가격·혜택이 포함되어 결과를 표시하지 않았습니다. 브랜드 설명에 실제 제공 정보를 입력해주세요.'];
      if (response.status === 502 && qualityMessages.includes(data.detail)) messages[502] = data.detail;
      const delay = Number(response.headers.get('Retry-After'));
      const retry = response.status === 429 && Number.isFinite(delay) && delay > 0 ? ` 약 ${Math.ceil(delay)}초 후 다시 시도해주세요.` : '';
      throw new Error((messages[response.status] || '요청을 처리하지 못했습니다. 잠시 후 다시 시도해주세요.') + retry);
    }
    if (!Array.isArray(data.recommendations)) throw new Error('분석 결과 형식이 올바르지 않습니다. 잠시 후 다시 시도해주세요.');
    const cards = data.recommendations.slice(0, 3).map(renderCard);
    results.replaceChildren(...cards);
    statusBox.className = 'state-box'; statusBox.hidden = cards.length > 0;
    statusBox.textContent = data.message;
    document.getElementById('warnings').textContent = data.warnings.join('\n');
    outcome = cards.length ? 'generate_success' : 'generate_empty';
  } catch (error) {
    results.replaceChildren(); statusBox.hidden = false; statusBox.className = 'state-box error';
    statusBox.textContent = error.name === 'AbortError' ? '응답 시간이 초과되었습니다. 잠시 후 다시 시도해주세요.' : error instanceof TypeError ? '서버에 연결하지 못했습니다. 네트워크 연결을 확인해주세요.' : error.message;
  } finally {
    clearTimeout(timer); pending = false; generateButton.disabled = false; generateButton.textContent = '전략 생성하기'; panel.setAttribute('aria-busy','false');
    trackAnalysisEvent(outcome);
  }
});

'use strict';
const form = document.getElementById('brand-form');
const generateButton = document.getElementById('generate');
const statusBox = document.getElementById('status');
const results = document.getElementById('results');
const panel = document.querySelector('.results-panel');
let pending = false;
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
function renderCard(item) {
  const card = node('article', undefined, 'trend-card');
  const source = item.evidence;
  card.append(node('span', '관측 데이터 · 출처 원문 기준', 'source-badge'), node('h3', source.keyword));
  const evidence = node('div', undefined, 'evidence-box');
  evidence.append(node('p', source.title));
  if (source.summary) evidence.append(node('p', source.summary));
  else evidence.append(node('p', '출처에서 별도 요약을 제공하지 않았습니다.', 'fine'));
  const url = safeURL(source.url);
  if (url) {
    const link = node('a', '원문 확인 · ' + source.source);
    link.href = url; link.target = '_blank'; link.rel = 'noopener noreferrer'; evidence.append(link);
  }
  evidence.append(node('p', '발행/트렌드 시작: ' + timestamp(source.published_at), 'fine'),
    node('p', '수집: ' + timestamp(source.collected_at), 'fine'));
  card.append(evidence, node('p', 'AI 생성 제안 · 게시 전 사실관계를 확인하세요', 'ai-label'));
  field(card, '브랜드와의 관련성', item.relevance);
  field(card, '선정 이유', item.reason);
  field(card, '추천 마케팅 전략', item.strategy);
  field(card, '콘텐츠 형식 · 아이디어', item.content_format + '\n' + item.content_idea);
  card.append(node('h4', '게시용 문구'), node('p', item.caption, 'caption'), node('p', item.hashtags.join(' '), 'hashtags'));
  const copy = node('button', '문구와 해시태그 복사', 'copy-button'); copy.type = 'button';
  copy.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(item.caption + '\n\n' + item.hashtags.join(' '));
      document.getElementById('copy-status').textContent = '클립보드에 복사했습니다.';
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
  if (!base) { statusBox.hidden = false; statusBox.className = 'state-box error'; statusBox.textContent = '분석 서비스 연결을 준비 중입니다. 잠시 후 다시 방문해주세요.'; return; }
  pending = true; generateButton.disabled = true; generateButton.textContent = '전략 생성 중…'; panel.setAttribute('aria-busy', 'true');
  results.replaceChildren(); document.getElementById('warnings').textContent = ''; document.getElementById('copy-status').textContent = '';
  statusBox.hidden = false; statusBox.className = 'state-box loading'; statusBox.textContent = '최신 트렌드를 수집하고 브랜드와의 관련성을 분석하고 있습니다. 최대 1분 정도 걸릴 수 있습니다.';
  const controller = new AbortController(); const timer = setTimeout(() => controller.abort(), 90000);
  try {
    const response = await fetch(base + '/api/recommend', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),signal:controller.signal});
    const data = await response.json();
    if (!response.ok) {
      const messages = {422:'입력 내용을 확인해주세요.',429:'요청이 많습니다. 잠시 후 다시 시도해주세요.',502:'AI 분석을 완료하지 못했습니다.',503:'분석 서비스를 이용할 수 없습니다. 잠시 후 다시 시도해주세요.'};
      throw new Error(messages[response.status] || '요청을 처리하지 못했습니다. 잠시 후 다시 시도해주세요.');
    }
    const cards = data.recommendations.slice(0, 3).map(renderCard);
    results.replaceChildren(...cards);
    statusBox.className = 'state-box'; statusBox.hidden = cards.length > 0;
    statusBox.textContent = data.message;
    document.getElementById('warnings').textContent = data.warnings.join('\n');
  } catch (error) {
    results.replaceChildren(); statusBox.hidden = false; statusBox.className = 'state-box error';
    statusBox.textContent = error.name === 'AbortError' ? '응답 시간이 초과되었습니다. 잠시 후 다시 시도해주세요.' : error instanceof TypeError ? '서버에 연결하지 못했습니다. 네트워크 연결을 확인해주세요.' : error.message;
  } finally {
    clearTimeout(timer); pending = false; generateButton.disabled = false; generateButton.textContent = '전략 생성하기'; panel.setAttribute('aria-busy','false');
  }
});

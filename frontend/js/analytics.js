/* Existing Apps Script GET contract; fixed-field, best-effort analytics only. */
(function () {
  'use strict';
  const endpoint = 'https://script.google.com/macros/s/AKfycbx3V717JnGb_GPPhXhUEy5ikS_OHEMq0HRB8g68c3VZO9HsACUtiw16tHTbA4njDLR-/exec';
  const events = new Set(['hero_cta','strategy_click','early_access','analysis_view','generate_click','generate_success','generate_empty','generate_error','copy_click']);
  const contextKey = 'trendlens_attribution_v1';
  const params = new URLSearchParams(location.search);
  function label(value, fallback) {
    return typeof value === 'string' && /^[\p{L}\p{N}_.-]{1,80}$/u.test(value) ? value : fallback;
  }
  let attribution = {utm:'direct', campaign:''};
  try {
    const saved = JSON.parse(sessionStorage.getItem(contextKey) || 'null');
    if (saved) attribution = {utm:label(saved.utm,'direct'), campaign:label(saved.campaign,'')};
  } catch { /* Storage is optional. */ }
  if (params.has('utm') || params.has('campaign')) {
    // Last explicit promotion wins as a pair; do not retain an older campaign.
    attribution = {utm:label(params.get('utm'),'direct'), campaign:label(params.get('campaign'),'')};
  }
  try { sessionStorage.setItem(contextKey, JSON.stringify(attribution)); } catch { /* Optional. */ }
  let visitorId;
  function getVisitorId() {
    if (visitorId) return visitorId;
    const parts = ('; ' + document.cookie).split('; user=');
    const existing = parts.length === 2 ? parts.pop().split(';').shift() : '';
    if (/^[A-Za-z0-9_-]{1,80}$/.test(existing)) visitorId = existing;
    else {
      // Preserve the original six-character ID and 180-day cookie behavior.
      visitorId = Math.random().toString(36).substring(2,8).toUpperCase();
      const expiry = new Date(); expiry.setTime(expiry.getTime()+180*24*60*60*1000);
      try { document.cookie = `user=${visitorId}; expires=${expiry.toUTCString()}; path=/; SameSite=Lax`; } catch { /* Optional. */ }
    }
    return visitorId;
  }
  function timestamp() {
    const d = new Date(); const pad = value => String(value).padStart(2,'0');
    return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
  }
  function internalURL(path) {
    const url = new URL(path, location.href);
    url.searchParams.set('utm',attribution.utm);
    url.searchParams.set('campaign',attribution.campaign);
    return url.pathname+url.search+url.hash;
  }
  function decorateLinks() {
    for (const link of document.querySelectorAll('a[href]')) {
      const raw = link.getAttribute('href');
      if (!raw || raw.startsWith('#')) continue;
      try {
        const url = new URL(raw, location.href);
        if (url.origin !== location.origin || !/(?:\/|\/index\.html|\/analysis\.html)$/.test(url.pathname)) continue;
        if (url.searchParams.has('utm') || url.searchParams.has('campaign')) continue;
        link.setAttribute('href',internalURL(url.pathname+url.search+url.hash));
      } catch { /* Non-navigation links are ignored. */ }
    }
  }
  async function transmit(table, payload) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(),8000);
    try {
      const url = endpoint+'?action=insert&table='+encodeURIComponent(table)+'&data='+encodeURIComponent(JSON.stringify(payload));
      const response = await fetch(url,{method:'GET',mode:'cors',credentials:'omit',cache:'no-store',keepalive:true,signal:controller.signal});
      if (!response.ok) throw new Error('Recording unavailable');
      // Read JSON as data. JSONP, HTML/sign-in pages and malformed bodies fail
      // without executing any callback. No single success envelope is assumed.
      const acknowledgement = await response.json();
      if (!acknowledgement || typeof acknowledgement !== 'object' || Array.isArray(acknowledgement) ||
          acknowledgement.ok === false || acknowledgement.success === false ||
          acknowledgement.status === 'error' || acknowledgement.result === 'error' || acknowledgement.error) {
        throw new Error('Recording unavailable');
      }
      return acknowledgement;
    } finally { clearTimeout(timer); }
  }
  function trackEvent(event) {
    if (!events.has(event)) return Promise.resolve(false);
    try {
      return transmit('events',{id:getVisitorId(),event,time_stamp:timestamp(),utm:attribution.utm,campaign:attribution.campaign})
        .then(() => true).catch(() => false);
    } catch { return Promise.resolve(false); }
  }
  function trackVisitor() {
    try {
      let referer = '';
      try { if (document.referrer) referer = new URL(document.referrer).origin; } catch { /* No referrer. */ }
      const payload = {id:getVisitorId(),landingUrl:location.origin+internalURL(location.pathname),ip:'not_collected',referer,
        time_stamp:timestamp(),utm:attribution.utm,
        device:/Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent)?'mobile':'desktop',
        campaign:attribution.campaign};
      return transmit('visitors',payload).then(() => true).catch(() => false);
    } catch { return Promise.resolve(false); }
  }
  function submitFeedback(data) {
    // Feedback remains a separate, explicitly submitted four-field payload.
    return transmit('feedback',{id:getVisitorId(),email:data.email,advice:data.advice,time_stamp:timestamp()});
  }
  window.TrendLensAnalytics = Object.freeze({getVisitorId,timestamp,trackVisitor,trackEvent,submitFeedback,
    getContext:() => ({...attribution}),analysisURL:() => internalURL('analysis.html')});
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',decorateLinks,{once:true});
  else decorateLinks();
})();

// Railway의 실제 HTTPS URL로 바꾸고 Netlify를 재배포하세요. 비밀 키는 넣지 않습니다.
window.TRENDLENS_API_URL = ['localhost', '127.0.0.1'].includes(location.hostname)
  ? 'http://127.0.0.1:8000' : '';

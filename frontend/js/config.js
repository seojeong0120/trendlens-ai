// 공개 Render API 기본 URL입니다. 비밀 키는 프론트엔드에 넣지 않습니다.
window.TRENDLENS_API_URL = ['localhost', '127.0.0.1'].includes(location.hostname)
  ? 'http://127.0.0.1:8000' : 'https://trendlens-ai-8pfg.onrender.com';

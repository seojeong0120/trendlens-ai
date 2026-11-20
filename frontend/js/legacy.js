const addrScript =
  "https://script.google.com/macros/s/AKfycbx3V717JnGb_GPPhXhUEy5ikS_OHEMq0HRB8g68c3VZO9HsACUtiw16tHTbA4njDLR-/exec";

const mobile = /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent)
  ? "mobile" : "desktop";

const urlParams = new URLSearchParams(location.search);
const utm = urlParams.get("utm") || "direct";

function padValue(value){ return value < 10 ? "0" + value : value; }
function getTimeStamp(){
  const d = new Date();
  return `${d.getFullYear()}-${padValue(d.getMonth()+1)}-${padValue(d.getDate())} ${padValue(d.getHours())}:${padValue(d.getMinutes())}:${padValue(d.getSeconds())}`;
}
function getCookieValue(name){
  const parts = ("; " + document.cookie).split("; " + name + "=");
  return parts.length === 2 ? parts.pop().split(";").shift() : null;
}
function setCookieValue(name,value,days){
  const d = new Date();
  d.setTime(d.getTime()+days*24*60*60*1000);
  document.cookie = `${name}=${value}; expires=${d.toUTCString()}; path=/; SameSite=Lax`;
}
function getUVfromCookie(){
  const existing = getCookieValue("user");
  if(existing) return existing;
  const hash = Math.random().toString(36).substring(2,8).toUpperCase();
  setCookieValue("user",hash,180);
  return hash;
}
function insertRow(table,payload){
  return axios.get(
    addrScript + "?action=insert&table=" + encodeURIComponent(table) +
    "&data=" + encodeURIComponent(JSON.stringify(payload))
  );
}
function trackVisitor(){
  insertRow("visitors",{
    id:getUVfromCookie(), landingUrl:window.location.href, ip:"not_collected",
    referer:document.referrer, time_stamp:getTimeStamp(), utm, device:mobile
  }).catch(err=>console.log("Visitor tracking error",err));
}
function trackEvent(eventName){
  return insertRow("events",{
    id:getUVfromCookie(), event:eventName, time_stamp:getTimeStamp(), utm
  }).catch(err=>console.log("Event tracking error",err));
}
function scrollToDemo(){
  trackEvent("hero_cta");
  window.location.href="analysis.html";
}

const strategies = {
  cafe:{
    trend:"🍵 말차 디저트", trendScore:92, brandFit:86, reliability:84,
    reasons:["최근 말차 관련 검색 관심도가 상승하고 있습니다.","카페 및 디저트 SNS 콘텐츠에서 노출이 증가하고 있습니다.","다양한 출처에서 반복적으로 나타나는 트렌드입니다."],
    title:"“요즘 왜 다들 말차를 찾을까?”",
    content:"말차 음료와 디저트를 활용한 시즌 콘텐츠를 제작해보세요.",
    hashtags:"#말차 #카페추천 #디저트"
  },
  food:{
    trend:"🍽️ 1인 메뉴 · 혼밥", trendScore:88, brandFit:91, reliability:82,
    reasons:["1인 식사와 혼밥 관련 콘텐츠의 관심이 지속되고 있습니다.","간편하게 즐길 수 있는 메뉴에 대한 수요가 나타나고 있습니다.","맛집 및 일상 콘텐츠에서 관련 키워드가 반복적으로 등장합니다."],
    title:"“혼자 먹어도 제대로 먹자”",
    content:"혼자 방문하기 좋은 메뉴와 편안한 매장 경험을 강조해보세요.",
    hashtags:"#혼밥 #맛집추천 #오늘뭐먹지"
  },
  fashion:{
    trend:"🧥 레이어드 스타일링", trendScore:89, brandFit:87, reliability:85,
    reasons:["계절 변화에 따라 레이어드 코디 관심이 증가하고 있습니다.","SNS에서 데일리룩과 스타일링 콘텐츠가 활발하게 공유되고 있습니다.","여러 패션 콘텐츠에서 관련 스타일이 반복적으로 등장합니다."],
    title:"“하나의 아이템, 세 가지 코디”",
    content:"대표 아이템 하나를 여러 방식으로 활용하는 스타일링 콘텐츠를 제작해보세요.",
    hashtags:"#데일리룩 #코디추천 #레이어드"
  },
  beauty:{
    trend:"✨ 슬로우에이징", trendScore:86, brandFit:90, reliability:88,
    reasons:["건강한 피부 관리와 장기적인 케어에 대한 관심이 높아지고 있습니다.","스킨케어 루틴 중심의 정보형 콘텐츠가 꾸준히 노출되고 있습니다.","뷰티 관련 다양한 채널에서 관련 키워드가 반복적으로 나타납니다."],
    title:"“빠른 변화보다 매일의 루틴”",
    content:"제품의 특징을 일상적인 스킨케어 루틴과 연결한 정보형 콘텐츠를 제작해보세요.",
    hashtags:"#스킨케어 #뷰티루틴 #슬로우에이징"
  },
  etc:{
    trend:"🔥 이번 주 라이징 키워드", trendScore:81, brandFit:76, reliability:79,
    reasons:["최근 온라인에서 관련 키워드의 관심도가 증가하고 있습니다.","여러 콘텐츠 채널에서 새로운 형태로 활용되고 있습니다.","단기적인 확산 가능성이 있는 트렌드로 분석됩니다."],
    title:"“이번 주 트렌드, 우리 브랜드라면?”",
    content:"현재 주목받는 트렌드를 브랜드의 제품이나 서비스와 연결한 콘텐츠를 제작해보세요.",
    hashtags:"#트렌드 #요즘유행 #콘텐츠추천"
  }
};
function getChannelFormat(channel){
  return {"Instagram":"Instagram Reels","X (Twitter)":"짧은 텍스트 + 이미지","Blog":"정보형 Blog 포스트","YouTube":"YouTube Shorts"}[channel] || channel;
}
function generateStrategy(){
  trackEvent("strategy_click");
  const industry=document.getElementById("industry").value;
  const target=document.getElementById("target").value;
  const channel=document.getElementById("channel").value;
  const s=strategies[industry];

  document.getElementById("trend-title").textContent=s.trend;
  document.getElementById("trend-score").textContent=s.trendScore;
  document.getElementById("brand-fit").textContent=s.brandFit;
  document.getElementById("reliability").textContent=s.reliability;
  document.getElementById("trend-bar").style.width=s.trendScore+"%";
  document.getElementById("brand-bar").style.width=s.brandFit+"%";
  document.getElementById("reliability-bar").style.width=s.reliability+"%";

  const list=document.getElementById("trend-reasons");
  list.innerHTML="";
  s.reasons.forEach(reason=>{
    const li=document.createElement("li"); li.textContent=reason; list.appendChild(li);
  });

  document.getElementById("content-title").textContent=s.title;
  document.getElementById("content-description").textContent=
    `${target} 고객을 대상으로 ${s.content} ${channel} 채널의 특성에 맞게 구성하는 것을 추천합니다.`;
  document.getElementById("recommended-format").textContent=getChannelFormat(channel);
  document.getElementById("recommended-time").textContent="18:00 – 21:00";
  document.getElementById("recommended-hashtags").textContent=s.hashtags;

  const result=document.getElementById("result");
  result.style.display="block";
  setTimeout(()=>result.scrollIntoView({behavior:"smooth",block:"start"}),80);
}
function submitFeedback(){
  const email=document.getElementById("email").value.trim();
  const advice=document.getElementById("advice").value.trim();
  const emailRegex=/^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if(!emailRegex.test(email)){ alert("유효한 이메일을 입력해주세요."); return; }

  /* feedback 시트가 있으면 실제 이메일/의견을 저장합니다.
     헤더: id | email | advice | time_stamp */
  insertRow("feedback",{
    id:getUVfromCookie(), email, advice, time_stamp:getTimeStamp()
  }).then(()=>{
    trackEvent("early_access");
    alert("신청이 완료되었습니다. 감사합니다!");
    document.getElementById("email").value="";
    document.getElementById("advice").value="";
  }).catch(err=>{
    console.log("Feedback error",err);
    alert("신청 중 오류가 발생했습니다.");
  });
}
document.addEventListener("DOMContentLoaded",trackVisitor);

const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('frontend/js/analytics.js','utf8');
function sandbox(body,status=200) {
 const requests=[];const storage=new Map();
 const context={URL,URLSearchParams,AbortController,setTimeout,clearTimeout,Date,Math,Promise,
  location:new URL('https://trendlens-ai.netlify.app/?utm=qa&campaign=test'),
  document:{cookie:'user=OLD123',readyState:'complete',referrer:'',querySelectorAll:()=>[]},
  navigator:{userAgent:'desktop'},window:{},sessionStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v)},
  fetch:async(url,options)=>{requests.push({url,options});return new Response(body,{status,headers:{'Content-Type':'application/json'}});}};
 vm.runInNewContext(source,context);return {api:context.window.TrendLensAnalytics,requests,context};
}
(async()=>{
 for(const body of ['{"success":true}','{"ok":true}','{"result":"success"}']) {
  const {api,requests}=sandbox(body);
  assert.equal(await api.trackVisitor(),true);
  assert.equal(await api.trackEvent('generate_success'),true);
  await api.submitFeedback({email:'qa@example.com',advice:'fixture',brand_name:'DO_NOT_LOG'});
  for(const req of requests){
   const url=new URL(req.url);assert.equal(req.options.method,'GET');
   assert.equal(req.options.credentials,'omit');assert.equal(req.options.mode,'cors');
   assert.equal(req.options.cache,'no-store');assert.equal(url.searchParams.get('action'),'insert');
   assert.deepEqual([...url.searchParams.keys()],['action','table','data']);
   assert.equal(url.searchParams.has('callback'),false);
   const data=JSON.parse(url.searchParams.get('data'));
   assert.equal(data.id,'OLD123');assert.equal(data.brand_name,undefined);
   assert.deepEqual(Object.keys(data),url.searchParams.get('table')==='visitors'
    ?['id','landingUrl','ip','referer','time_stamp','utm','device','campaign']
    :url.searchParams.get('table')==='events'?['id','event','time_stamp','utm','campaign']:['id','email','advice','time_stamp']);
  }
 }
 for(const [body,status] of [['{"success":false}',200],['{"ok":false}',200],['{"error":"private failure"}',200],['{"status":"error"}',200],['{"result":"error"}',200],['callback({"success":true})',200],['<html>Sign in</html>',200],['not json',200],['[]',200],['null',200],['{"success":true}',500]]) {
  const {api,requests,context}=sandbox(body,status);
  let callbackInvoked=false;context.callback=()=>{callbackInvoked=true;return {success:true};};
  assert.equal(await api.trackEvent('generate_success'),false);
  await assert.rejects(()=>api.submitFeedback({email:'qa@example.com',advice:'fixture'}));
  assert.equal(callbackInvoked,false);
  assert.equal(requests.length,2); // no retry or callback request
 }
 console.log('PASS analytics JSON transport: GET contract, visitors/events/feedback, multiple JSON envelopes, explicit failures, JSONP/HTML rejection, no retry');
})().catch(error=>{console.error(error);process.exitCode=1;});

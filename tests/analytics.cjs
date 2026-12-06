const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const base='http://127.0.0.1:5500';
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
 try {
  for(const width of [1280,390]) {
   const context=await browser.newContext({viewport:{width,height:900},permissions:['clipboard-read','clipboard-write'],userAgent:width===390?'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'});
   if(width===1280) await context.addCookies([{name:'user',value:'OLD123',url:base,sameSite:'Lax',expires:Math.floor(Date.now()/1000)+30*86400}]);
   const page=await context.newPage(); const rows=[]; const listeners=new Set(); const errors=[];
   let analyticsFailure=false, mode='success', calls=0;
   const eventRows=()=>rows.filter(r=>r.table==='events');
   const events=name=>eventRows().filter(r=>r.data.event===name);
   function until(predicate) {
    if(predicate())return Promise.resolve();
    return new Promise((resolve,reject)=>{
     const timer=setTimeout(()=>{listeners.delete(check);reject(new Error('Timed out waiting for mocked analytics'));},5000);
     function check(){if(predicate()){clearTimeout(timer);listeners.delete(check);resolve();}}
     listeners.add(check);check();
    });
   }
   page.on('pageerror',error=>errors.push(error.message));
   await context.route('https://fonts.googleapis.com/**',r=>r.abort());
   await context.route('https://script.googleusercontent.com/**',r=>r.abort());
   await context.route('https://script.google.com/**',r=>{
    const url=new URL(r.request().url());
    assert.equal(r.request().method(),'GET');assert.equal(url.searchParams.get('action'),'insert');
    rows.push({table:url.searchParams.get('table'),data:JSON.parse(url.searchParams.get('data'))});
    for(const notify of [...listeners])notify();
    return r.fulfill({status:analyticsFailure===true?503:200,headers:{'Access-Control-Allow-Origin':'*'},contentType:'application/json',body:JSON.stringify({success:!analyticsFailure})});
   });
   const recommendation={evidence:{source_id:'fixture',keyword:'디저트',title:'실제 데이터가 아닌 테스트 기사',summary:'',url:'https://example.com/test',source:'Google News RSS / 테스트',published_at:'2026-12-06T01:00:00Z',collected_at:'2026-12-06T02:00:00Z'},relevance:'브랜드 관련성',reason:'선정 이유',strategy:'마케팅 전략',content_format:'릴스',content_idea:'콘텐츠 아이디어',caption:'AI_RESULT_PRIVATE_MARKER #디저트',hashtags:['#디저트']};
   await context.route('**/api/recommend',async r=>{
    calls++;
    await new Promise(resolve=>setTimeout(resolve,200));
    if(mode==='failure')return r.fulfill({status:502,contentType:'application/json',body:'{"detail":"mock failure"}'});
    if(mode==='malformed')return r.fulfill({contentType:'application/json',body:JSON.stringify({recommendations:[{...recommendation,content_idea:null}],warnings:[],message:'bad'})});
    return r.fulfill({contentType:'application/json',body:JSON.stringify({recommendations:mode==='empty'?[]:[recommendation],warnings:[],message:'추천 결과'})});
   });
   await page.goto(base+'/?utm=everytime&campaign=test&email=PRIVATE_QUERY_MARKER#PRIVATE_HASH_MARKER');
   await until(()=>rows.some(r=>r.table==='visitors'));
   const visitor=rows.find(r=>r.table==='visitors').data;
   assert.deepEqual(Object.keys(visitor),['id','landingUrl','ip','referer','time_stamp','utm','device','campaign']);
   assert.equal(visitor.ip,'not_collected');assert.equal(visitor.utm,'everytime');assert.equal(visitor.campaign,'test');
   assert.match(visitor.id,/^[A-Z0-9]{6}$/);
   assert.equal(visitor.device,width===390?'mobile':'desktop');
   if(width===1280) assert.equal(visitor.id,'OLD123');
   else {
    const cookie=(await context.cookies(base)).find(c=>c.name==='user');
    assert.equal(cookie.sameSite,'Lax');assert.equal(cookie.path,'/');
    assert.ok(cookie.expires>Date.now()/1000+179*86400);
   }
   assert.ok(!visitor.landingUrl.includes('PRIVATE_'));
   assert.ok((await page.locator('nav a[href*="analysis.html"]').first().getAttribute('href')).includes('campaign=test'));
   assert.ok((await page.locator('.generate').getAttribute('href')).includes('utm=everytime'));
   await page.getByRole('button',{name:/AI 마케팅 전략 생성하기/}).click();
   await page.waitForURL(/analysis\.html\?/);
   await until(()=>events('analysis_view').length===1 && events('hero_cta').length===1);
   assert.equal(new URL(page.url()).searchParams.get('utm'),'everytime');
   assert.equal(new URL(page.url()).searchParams.get('campaign'),'test');
   assert.equal(events('analysis_view')[0].data.id,visitor.id);
   await page.click('#generate');assert.equal(calls,0);assert.equal(events('generate_click').length,0);
   for(const [id,value] of Object.entries({brand_name:'BRAND_PRIVATE_MARKER',industry:'INDUSTRY_PRIVATE_MARKER',brand_description:'DESCRIPTION_PRIVATE_MARKER',target_audience:'TARGET_PRIVATE_MARKER'}))await page.fill('#'+id,value);
   for(const [next,outcome] of [['success','generate_success'],['empty','generate_empty'],['failure','generate_error'],['malformed','generate_error']]) {
    mode=next;
    const before=eventRows().length;const terminals=events('generate_success').length+events('generate_empty').length+events('generate_error').length;
    await page.click('#generate');
    // Programmatic duplicate submission must not create a second request/event.
    await page.evaluate(()=>document.querySelector('#brand-form').requestSubmit());
    await page.waitForFunction(()=>!document.querySelector('#generate').disabled);
    await until(()=>events('generate_success').length+events('generate_empty').length+events('generate_error').length===terminals+1);
    const attempt=eventRows().slice(before).map(r=>r.data.event).filter(e=>e.startsWith('generate_'));
    assert.equal(attempt.filter(e=>e==='generate_click').length,1);
    assert.equal(attempt.filter(e=>e===outcome).length,1);
    assert.equal(attempt.length,2);
    if(next==='success') {
     await page.click('.copy-button');await until(()=>events('copy_click').length===1);
     assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),recommendation.caption);
     await page.click('.copy-button');await until(()=>events('copy_click').length===2);
     await page.evaluate(()=>Object.defineProperty(navigator.clipboard,'writeText',{configurable:true,value:async()=>{throw new Error('clipboard denied');}}));
     await page.click('.copy-button');
     assert.ok((await page.locator('#copy-status').textContent()).includes('복사하지 못했습니다'));
     assert.equal(events('copy_click').length,2);
    }
   }
   assert.equal(calls,4);
   assert.ok(eventRows().every(r=>r.data.id===visitor.id && r.data.utm==='everytime' && r.data.campaign==='test'));
   assert.ok(eventRows().every(r=>JSON.stringify(Object.keys(r.data))===JSON.stringify(['id','event','time_stamp','utm','campaign'])));
   assert.ok(!JSON.stringify(rows).includes('_PRIVATE_MARKER'));
   // Reload without query uses the tab attribution, while keeping the original cookie.
   await page.goto(base+'/analysis.html');await until(()=>events('analysis_view').length===2);
   assert.equal(events('analysis_view')[1].data.id,visitor.id);
   assert.equal(events('analysis_view')[1].data.utm,'everytime');
   // Explicit new campaign updates both attribution values, not the ID.
   await page.goto(base+'/?utm=instagram&campaign=next_launch');
   await until(()=>rows.filter(r=>r.table==='visitors').length===2);
   const second=rows.filter(r=>r.table==='visitors')[1].data;
   assert.equal(second.id,visitor.id);assert.equal(second.utm,'instagram');assert.equal(second.campaign,'next_launch');
   // A utm-only new link clears the previous campaign instead of silently retaining it.
   await page.goto(base+'/?utm=community');
   await until(()=>rows.filter(r=>r.table==='visitors').length===3);
   assert.equal(rows.filter(r=>r.table==='visitors')[2].data.campaign,'');
   // Existing strategy CTA and feedback still have their existing wire contract.
   await page.fill('#email','qa@example.com');await page.fill('#advice','test feedback');
   page.on('dialog',dialog=>dialog.accept());await page.getByRole('button',{name:'의견 보내기'}).click();
   await until(()=>events('early_access').length===1);
   const feedback=rows.find(r=>r.table==='feedback').data;
   assert.deepEqual(Object.keys(feedback),['id','email','advice','time_stamp']);assert.equal(feedback.id,visitor.id);
   analyticsFailure='json';
   await page.fill('#email','qa@example.com');await page.fill('#advice','mock rejection');
   const rejectedDialog=page.waitForEvent('dialog');
   await page.getByRole('button',{name:'의견 보내기'}).click();
   assert.ok((await rejectedDialog).message().includes('오류'));
   assert.equal(events('early_access').length,1);
   analyticsFailure=false;
   await page.locator('.generate').click();await page.waitForURL(/analysis\.html\?/);
   await until(()=>events('strategy_click').length===1);
   assert.equal(events('strategy_click')[0].data.utm,'community');
   // Analytics HTTP failures cannot block generation or copying.
   analyticsFailure=true; mode='success';
   for(const [id,value] of Object.entries({brand_name:'테스트',industry:'카페',brand_description:'설명',target_audience:'고객'}))await page.fill('#'+id,value);
   await page.click('#generate');await page.locator('.copy-button').waitFor();
   await page.click('.copy-button');
   await page.waitForFunction(()=>document.querySelector('#copy-status').textContent.includes('복사했습니다'));
   // Even an unavailable/throwing analytics module must not break the main flow.
   await page.evaluate(()=>{window.TrendLensAnalytics={trackEvent(){throw new Error('analytics blocked');}};});
   await page.click('#generate');await page.locator('.copy-button').waitFor();
   assert.equal(errors.length,0);
   await context.close();
   console.log(`PASS analytics ${width}px: visitor/CTA/view, exclusive outcomes, successful copy, privacy, ID/attribution continuity/update, feedback, logging failures`);
  }
  // Browser storage can be unavailable without breaking the analytics script/app.
  const context=await browser.newContext();const page=await context.newPage();const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.addInitScript(()=>Object.defineProperty(window,'sessionStorage',{get(){throw new Error('storage blocked');}}));
  await page.route('https://script.google.com/**',r=>r.abort());
  await page.goto(base+'/analysis.html?utm=qa&campaign=test');
  const state=await page.evaluate(()=>window.TrendLensAnalytics.getContext());
  assert.deepEqual(state,{utm:'qa',campaign:'test'});assert.equal(errors.length,0);
  await context.close();console.log('PASS analytics with blocked storage and network');
 } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});

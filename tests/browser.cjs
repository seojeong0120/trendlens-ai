// Run with NODE_PATH pointing to a separate Playwright installation (see README).
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const config = fs.readFileSync('frontend/js/config.js', 'utf8');
for (const hostname of ['localhost', '127.0.0.1', 'trendlens-ai.netlify.app']) {
  const context = {window:{}, location:{hostname}};
  vm.runInNewContext(config, context);
  assert.equal(context.window.TRENDLENS_API_URL, hostname === 'trendlens-ai.netlify.app'
    ? 'https://trendlens-ai-8pfg.onrender.com' : 'http://127.0.0.1:8000');
}
console.log('PASS local/production API URL branches');
(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
  try {
    for (const width of [1280, 390]) {
      const context = await browser.newContext({viewport:{width,height:900}, permissions:['clipboard-read','clipboard-write']});
      const page = await context.newPage();
      let calls = 0;
      let mode = 'success';
      let releaseSlow;
      let slowFinished;
      const apiBase = width === 390 ? 'https://trendlens-ai-8pfg.onrender.com' : 'http://127.0.0.1:8000';
      const logs=[];
      await page.route('https://script.google.com/**', async route => {
        const url=new URL(route.request().url());
        logs.push({table:url.searchParams.get('table'),data:JSON.parse(url.searchParams.get('data'))});
        return route.fulfill({headers:{'Access-Control-Allow-Origin':'*'},contentType:'application/json',body:'{"success":true}'});
      });
      const errors=[];
      page.on('pageerror', error => errors.push(error.message));
      await page.route('**/api/recommend',async route => {
        calls++;
        assert.equal(route.request().url(), apiBase + '/api/recommend');
        if (mode === 'slow') {
          await new Promise(resolve => { releaseSlow = resolve; });
          await route.fulfill({status:503,contentType:'application/json',body:'{}'}).catch(() => {});
          slowFinished();
          return;
        }
        if (mode === 'warming') return route.fulfill({status:503,contentType:'text/html',body:'<html>Starting Render</html>'});
        await new Promise(resolve=>setTimeout(resolve,150));
        if (mode==='failure') return route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({detail:'internal secret'})});
        if (mode==='rate') return route.fulfill({status:429,headers:{'Retry-After':'17','Access-Control-Expose-Headers':'Retry-After'},contentType:'application/json',body:JSON.stringify({detail:'internal secret'})});
        const recommendations=mode==='empty'?[]:[{
          evidence:{source_id:'fixture',keyword:'테스트 말차',title:'<img src=x onerror=alert(1)>',summary:'실제 데이터가 아닌 브라우저 테스트 fixture',url:'javascript:alert(1)',source:'테스트 출처',published_at:'2026-11-20T01:00:00Z',collected_at:'2026-11-20T02:00:00Z'},
          relevance:'테스트 관련성',reason:'테스트 근거',strategy:'테스트 전략',content_format:'릴스',content_idea:'테스트 아이디어',caption:'테스트 게시 문구 #테스트 ##테스트',hashtags:['테스트','##테스트','＃SNS','#sns']
        }];
        if (recommendations.length) recommendations.push({...recommendations[0], evidence:{...recommendations[0].evidence,source_id:'news-fixture',title:'딸기 시즌 막 올랐다…음료·디저트 쏟아진다',summary:'딸기 시즌 막 올랐다…음료·디저트 쏟아진다 - 테스트 언론',url:'https://news.google.com/rss/articles/fixture',source:'Google News RSS (경유 링크·검색 증가 증거 아님) / 테스트 언론'}});
        if (mode==='partial') {
          recommendations[1]={...recommendations[1],caption:'우리 브랜드의 이야기를 소개합니다. [실제 제공 정보를 확인해주세요.]',caption_status:'replaced',caption_notice:'편집용 초안으로 대체했습니다. 게시 전 수정해주세요.'};
          recommendations.push({...recommendations[0],evidence:{...recommendations[0].evidence,source_id:'unavailable'},caption:'위험한 미확정 90% 할인 문구',caption_status:'unavailable',caption_notice:'게시 문구를 제공하지 못했습니다. 실제 제공 정보로 작성해주세요.'});
        }
        return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({recommendations,message:'적합한 트렌드가 없습니다.',warnings:['테스트 경고'],collected_count:1})});
      });
      await page.goto('http://127.0.0.1:5500/analysis.html?utm=qa&campaign=test');
      await page.evaluate(base => {window.TRENDLENS_API_URL = base;}, apiBase);
      await page.click('#generate');
      assert.equal(calls,0);
      for (const [id,value] of Object.entries({brand_name:'테스트 카페',industry:'카페',brand_description:'수제 디저트',target_audience:'20대'})) await page.fill('#'+id,value);
      await page.click('#generate');
      assert.equal(await page.locator('#generate').isDisabled(),true);
      assert.ok((await page.locator('#status').textContent()).includes('무료 서버'));
      await page.locator('.trend-card').first().waitFor();
      assert.equal(calls,1);
      assert.equal(await page.locator('.trend-card').first().locator('h3').textContent(),'테스트 말차');
      const newsCard=page.locator('.trend-card').nth(1);
      const newsHeadline='딸기 시즌 막 올랐다…음료·디저트 쏟아진다';
      assert.equal(await newsCard.locator('h3').textContent(),newsHeadline);
      assert.equal(await newsCard.locator('.evidence-box').textContent().then(text=>text.includes(newsHeadline)),false);
      assert.equal(await page.locator('.hashtags').first().textContent(),'#테스트 #SNS');
      assert.ok((await page.locator('.trend-card').first().textContent()).includes('[확인 항목]'));
      assert.equal(await page.locator('.trend-card img').count(),0);
      assert.equal(await page.locator('.trend-card').first().locator('.evidence-box a').count(),0);
      const newsLink=page.getByRole('link',{name:/기사 확인 \(Google News 경유\)/});
      assert.equal(await newsLink.getAttribute('href'),'https://news.google.com/rss/articles/fixture');
      assert.ok((await page.locator('.evidence-box').first().textContent()).includes('<img'));
      await page.click('.copy-button');
      await page.waitForFunction(()=>document.querySelector('#copy-status').textContent.includes('복사했습니다'));
      assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),'테스트 게시 문구 #테스트\n\n#SNS');
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await page.evaluate(()=>window.scrollTo(0,0));
      await page.screenshot({path:`/tmp/trendlens-analysis-${width}.png`,fullPage:true});
      mode='partial'; await page.click('#generate'); await page.waitForFunction(()=>!document.querySelector('#generate').disabled);
      assert.equal(await page.locator('.trend-card').count(),3);
      assert.equal(await page.locator('#status').isHidden(),true);
      const replacedCard=page.locator('.trend-card').nth(1);
      const unavailableCard=page.locator('.trend-card').nth(2);
      assert.ok((await replacedCard.textContent()).includes('편집용 초안으로 대체'));
      assert.ok((await unavailableCard.textContent()).includes('테스트 전략'));
      assert.equal(await unavailableCard.locator('.copy-button').count(),0);
      assert.equal(await unavailableCard.locator('.caption').count(),0);
      assert.ok(!(await page.locator('#results').textContent()).includes('90%'));
      await replacedCard.locator('.copy-button').click();
      assert.ok((await page.evaluate(()=>navigator.clipboard.readText())).includes('[실제 제공 정보를 확인해주세요.]'));
      mode='empty'; await page.click('#generate'); await page.waitForFunction(()=>!document.querySelector('#generate').disabled);
      assert.equal(await page.locator('.trend-card').count(),0);
      assert.ok((await page.locator('#status').textContent()).includes('없습니다'));
      mode='failure'; await page.click('#generate'); await page.locator('#status.error').waitFor();
      assert.ok(!(await page.locator('#status').textContent()).includes('secret'));
      mode='rate'; await page.click('#generate'); await page.waitForFunction(()=>!document.querySelector('#generate').disabled);
      assert.ok((await page.locator('#status').textContent()).includes('17초'));
      mode='warming'; await page.click('#generate'); await page.waitForFunction(()=>!document.querySelector('#generate').disabled);
      assert.ok((await page.locator('#status').textContent()).includes('서버가 시작 중'));
      await page.clock.install();
      mode='slow';
      const finished = new Promise(resolve => { slowFinished = resolve; });
      const beforeSlow = calls;
      await page.click('#generate');
      await page.waitForFunction(()=>document.querySelector('#generate').disabled);
      await page.clock.fastForward(120000);
      assert.equal(await page.locator('#generate').isDisabled(),true);
      await page.evaluate(()=>document.querySelector('#brand-form').requestSubmit());
      assert.equal(calls,beforeSlow+1);
      await page.clock.fastForward(60000);
      await page.waitForFunction(()=>!document.querySelector('#generate').disabled);
      assert.ok((await page.locator('#status').textContent()).includes('응답 시간이 초과'));
      releaseSlow(); await finished;
      assert.equal(calls,beforeSlow+1);
      await page.evaluate(()=>window.TRENDLENS_API_URL=''); await page.click('#generate');
      assert.ok((await page.locator('#status').textContent()).includes('준비 중'));
      await page.waitForFunction(()=>!document.querySelector('#generate').disabled);
      const eventLogs=logs.filter(row=>row.table==='events');
      assert.equal(eventLogs.filter(row=>row.data.event==='analysis_view').length,1);
      assert.ok(eventLogs.every(row=>row.data.campaign==='test'));
      assert.equal(errors.length,0);
      await context.close();
      console.log(`PASS ${width}px: validation, loading, success, Google News link, XSS, clipboard, empty, failure, Retry-After, partial results, caption replacement/unavailable copy, cold-start HTML, 180s timeout, duplicate prevention, config, overflow`);
    }
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});

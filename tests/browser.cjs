// Run with NODE_PATH pointing to a separate Playwright installation (see README).
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
  try {
    for (const width of [1280, 390]) {
      const context = await browser.newContext({viewport:{width,height:900}, permissions:['clipboard-read','clipboard-write']});
      const page = await context.newPage();
      let calls = 0;
      let mode = 'success';
      const errors=[];
      page.on('pageerror', error => errors.push(error.message));
      await page.route('**/api/recommend',async route => {
        calls++;
        await new Promise(resolve=>setTimeout(resolve,150));
        if (mode==='failure') return route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({detail:'internal secret'})});
        const recommendations=mode==='empty'?[]:[{
          evidence:{source_id:'fixture',keyword:'테스트 말차',title:'<img src=x onerror=alert(1)>',summary:'실제 데이터가 아닌 브라우저 테스트 fixture',url:'javascript:alert(1)',source:'테스트 출처',published_at:'2026-11-20T01:00:00Z',collected_at:'2026-11-20T02:00:00Z'},
          relevance:'테스트 관련성',reason:'테스트 근거',strategy:'테스트 전략',content_format:'릴스',content_idea:'테스트 아이디어',caption:'테스트 게시 문구',hashtags:['#테스트']
        }];
        return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({recommendations,message:'적합한 트렌드가 없습니다.',warnings:['테스트 경고'],collected_count:1})});
      });
      await page.goto('http://127.0.0.1:5500/analysis.html');
      await page.click('#generate');
      assert.equal(calls,0);
      for (const [id,value] of Object.entries({brand_name:'테스트 카페',industry:'카페',brand_description:'수제 디저트',target_audience:'20대'})) await page.fill('#'+id,value);
      await page.click('#generate');
      assert.equal(await page.locator('#generate').isDisabled(),true);
      await page.locator('.trend-card').waitFor();
      assert.equal(calls,1);
      assert.equal(await page.locator('.trend-card img').count(),0);
      assert.equal(await page.locator('.evidence-box a').count(),0);
      assert.ok((await page.locator('.evidence-box').textContent()).includes('<img'));
      await page.click('.copy-button');
      await page.waitForFunction(()=>document.querySelector('#copy-status').textContent.includes('복사했습니다'));
      assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),'테스트 게시 문구\n\n#테스트');
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await page.evaluate(()=>window.scrollTo(0,0));
      await page.screenshot({path:`/tmp/trendlens-analysis-${width}.png`,fullPage:true});
      mode='empty'; await page.click('#generate'); await page.waitForFunction(()=>!document.querySelector('#generate').disabled);
      assert.equal(await page.locator('.trend-card').count(),0);
      assert.ok((await page.locator('#status').textContent()).includes('없습니다'));
      mode='failure'; await page.click('#generate'); await page.locator('#status.error').waitFor();
      assert.ok(!(await page.locator('#status').textContent()).includes('secret'));
      await page.evaluate(()=>window.TRENDLENS_API_URL=''); await page.click('#generate');
      assert.ok((await page.locator('#status').textContent()).includes('준비 중'));
      assert.equal(errors.length,0);
      await context.close();
      console.log(`PASS ${width}px: validation, loading, success, XSS/link safety, clipboard, empty, failure, config, overflow`);
    }
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});

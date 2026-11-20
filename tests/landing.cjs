const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
 try{
  const page=await browser.newPage();const rows=[];
  await page.route('https://fonts.googleapis.com/**',r=>r.abort());
  await page.route('https://unpkg.com/**',r=>r.fulfill({contentType:'application/javascript',body:'window.axios={get:url=>fetch(url)};'}));
  await page.route('https://script.google.com/**',r=>{const url=new URL(r.request().url());rows.push({table:url.searchParams.get('table'),data:JSON.parse(url.searchParams.get('data'))});return r.fulfill({headers:{'Access-Control-Allow-Origin':'*'},body:'ok'});});
  await page.goto('http://127.0.0.1:5500/?utm=qa');
  await page.waitForFunction(()=>typeof trackVisitor==='function');
  await page.waitForTimeout(300);
  assert.equal(rows.filter(x=>x.table==='visitors').length,1);
  assert.equal(rows[0].data.utm,'qa');
  assert.equal(rows[0].data.ip,'not_collected');
  assert.ok(rows[0].data.id);
  await page.fill('#email','qa@example.com');await page.fill('#advice','mock-only');
  page.on('dialog',dialog=>dialog.accept());
  await page.getByRole('button',{name:'의견 보내기'}).click();
  await page.waitForTimeout(300);
  assert.equal(rows.filter(x=>x.table==='feedback').length,1);
  await page.getByRole('button',{name:/AI 마케팅 전략 생성하기/}).click();
  await page.waitForURL('**/analysis.html');
  console.log('PASS landing: mocked visitor/feedback/event writes and hero navigation; zero real analytics writes');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});

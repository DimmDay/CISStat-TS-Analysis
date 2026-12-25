/* Real built homepage/CSS; controlled guest auth replies, no production data. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const net = require('node:net');
const {spawn} = require('node:child_process');
const {chromium} = require('playwright-core');
const root = path.resolve(__dirname, '../..');
const expected = [
  'HTTPS шифрует обмен между браузером и сайтом.',
  'Сервер проверяет права доступа к вашим данным.',
  'HttpOnly блокирует чтение cookie из JavaScript.',
].join('\n');
(async () => {
  assert(process.env.CISSTAT_TEST_CHROMIUM_PATH, 'Explicit local Chromium required');
  const port = await new Promise(resolve => {
    const s = net.createServer(); s.listen(0, '127.0.0.1', () => {
      const p = s.address().port; s.close(() => resolve(p));
    });
  });
  const server = spawn(process.execPath, [require.resolve('next/dist/bin/next'), 'start', 'apps/standalone', '--hostname', '127.0.0.1', '--port', String(port)], {cwd:root,env:{...process.env,NEXT_TELEMETRY_DISABLED:'1'},stdio:['ignore','pipe','pipe']});
  let browser;
  try {
    await new Promise((resolve,reject) => {
      const timer=setTimeout(()=>reject(new Error('Next readiness timeout')),30000);
      server.once('exit',code=>{clearTimeout(timer);reject(new Error('Next exited '+code));});
      server.stdout.on('data',x=>{if(x.toString().includes('Ready in')){clearTimeout(timer);resolve();}});
      server.stderr.on('data',x=>process.stderr.write(x));
    });
    browser=await chromium.launch({executablePath:process.env.CISSTAT_TEST_CHROMIUM_PATH,headless:true,args:['--no-sandbox']});
    const cases=[];
    for (const width of [320,768,1280,1440,1600]) for (const theme of ['light','dark']) {
      const context=await browser.newContext({viewport:{width,height:1100},colorScheme:theme});
      await context.addInitScript(theme=>localStorage.setItem('cisstat-theme',theme),theme);
      const page=await context.newPage();
      await page.route('**/api/v1/**',r=>r.fulfill({status:401,contentType:'application/json',body:JSON.stringify({error:'authentication_required'})}));
      await page.goto('http://127.0.0.1:'+port, {waitUntil:'domcontentloaded'});
      await page.evaluate(async theme=>{document.documentElement.classList.toggle('dark',theme==='dark');await document.fonts.ready;},theme);
      const heading=page.getByRole('heading',{level:3,name:'Безопасность данных'});
      await heading.waitFor({state:'visible'});
      const p=heading.locator('..').locator('p');
      assert.equal(await p.textContent(),expected);
      const metrics=await p.evaluate(el=>{
        const style=getComputedStyle(el),box=el.getBoundingClientRect();
        return {whiteSpace:style.whiteSpace,rows:Math.round(box.height/parseFloat(style.lineHeight)),width:box.width,clientWidth:el.clientWidth,scrollWidth:el.scrollWidth,clientHeight:el.clientHeight,scrollHeight:el.scrollHeight,height:box.height,lineHeight:style.lineHeight,font:style.fontFamily};
      });
      assert.equal(metrics.whiteSpace,'pre-line');
      assert(metrics.scrollWidth<=metrics.clientWidth+1,JSON.stringify(metrics));
      assert(metrics.scrollHeight<=metrics.clientHeight+1,JSON.stringify(metrics));
      assert(metrics.rows>=3);
      if(width>=1600)assert.equal(metrics.rows,3,JSON.stringify({width,theme,...metrics}));
      cases.push({viewportWidth:width,theme,characters:Array.from(expected).length,...metrics});
      console.log(JSON.stringify({viewportWidth:width,theme,...metrics}));
      await context.close();
    }
    fs.writeFileSync(path.join(__dirname,'protocols/browser.json'),JSON.stringify({base:'c78f939c5491d8d2a5d332268d30c78d29374baa',passed:true,cases,scope:'Built homepage layout; guest API responses controlled; not a production security audit.'},null,2)+'\n');
    console.log(JSON.stringify({passed:true,cases:cases.length,characters:Array.from(expected).length}));
  } finally {if(browser)await browser.close();server.kill();}
})().catch(error=>{console.error(error);process.exitCode=1;});

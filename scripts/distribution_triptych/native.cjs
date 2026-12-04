/* Exact API wire → compiled htmlWorker → JS-off Chromium; real Recharts. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{Worker}=require('node:worker_threads');
const root=path.resolve(__dirname,'../..'),dist=root+'/apps/print-renderer/dist/apps/print-renderer/src/',core=require(dist+'rendererCore.js');
const {chromium}=require(root+'/node_modules/playwright-core');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function ssr(payload){return new Promise((resolve,reject)=>{const w=new Worker(dist+'htmlWorker.js',{workerData:{payload,pageIndex:1,pageCount:1}});w.once('error',reject);w.once('message',m=>m.html?resolve(m.html):reject(Error(m.error)));w.once('exit',c=>{if(c)reject(Error('worker exit '+c))});});}
async function main(){
 const out=path.resolve(process.argv[2]),executablePath=process.env.CISSTAT_TEST_CHROMIUM_PATH;
 assert.ok(executablePath&&fs.existsSync(executablePath),'real Chromium required');
 const browser=await chromium.launch({executablePath,chromiumSandbox:false,args:['--no-sandbox','--disable-dev-shm-usage']});
 const report={passed:false,scope:'PGV-DISTRIBUTION-3 HTTP/compiled worker/host Chromium, no VM certificate',browser_version:await browser.version(),cases:[]};
 try{
 for(const name of ['demo','constant','retail']){
  const payload=JSON.parse(fs.readFileSync(out+'/'+name+'.json','utf8')),original=JSON.stringify(payload);
  assert.deepEqual(core.validateRenderPayload(payload).violations,[]);
  const html=await ssr(payload);assert.equal(html,await ssr(payload));
  const page=await browser.newPage({javaScriptEnabled:false,deviceScaleFactor:1});let requests=0;await page.route('**/*',r=>{requests++;r.abort()});
  await page.setContent(html);await page.evaluate(()=>document.fonts.ready);
  const {paginatePassportDocument}=require(dist+'pageSet.js');const plan=await page.evaluate(paginatePassportDocument,{maxPages:20});assert.equal(plan.pages.length,1);
  const surface=page.locator('#'+plan.pages[0].surface_id),frame=surface.locator('[data-testid=distribution-triptych-frame]');
  assert.equal(await frame.locator('[data-distribution-panel]').count(),3);
  assert.equal(await frame.locator('svg.recharts-surface').count(),name==='constant'?2:3);
  const text=await surface.textContent();for(const t of ['Точечный график','Гистограмма','KDE (плотность)','Позиция в очищенном ряде','Число наблюдений'])assert.ok(text.includes(t),t);
  if(name==='demo')assert.ok(text.includes('усл. ед.'));
  if(name==='constant')assert.ok(text.includes(payload.sections[0].shared_chart.data.kde_not_applicable_reason));
  const plot=await frame.boundingBox(),box=await surface.boundingBox(),content=await surface.locator('[data-testid=print-page-content]').boundingBox();
  assert.ok(plot.height/box.height>=.35&&plot.height/box.height<=.40);assert.ok(Math.abs(plot.width-content.width)<=1);assert.equal(box.width,2480);assert.equal(box.height,3508);
  const metrics=await surface.evaluate(s=>{const c=s.querySelector('[data-testid=print-page-content]');const over=[...s.querySelectorAll('[data-distribution-panel]')].map(e=>({w:e.scrollWidth-e.clientWidth,h:e.scrollHeight-e.clientHeight}));return {overflow:c.scrollHeight>c.clientHeight+1||c.scrollWidth>c.clientWidth+1,panels:over}});
  assert.equal(metrics.overflow,false);for(const p of metrics.panels){assert.ok(p.w<=1);assert.ok(p.h<=1)}
  const ticks=await frame.locator('svg .recharts-cartesian-axis-tick text').evaluateAll(nodes=>nodes.map(e=>{const b=e.getBoundingClientRect(),s=e.closest('svg').getBoundingClientRect();return {text:e.textContent,left:b.left-s.left,right:b.right-s.left,width:s.width,fontSize:parseFloat(getComputedStyle(e).fontSize)}}));
  for(const tick of ticks){assert.ok(tick.left>=-1&&tick.right<=tick.width+1,'unclipped tick '+tick.text);assert.ok(tick.fontSize>=35,'physical tick font')}
  const marks=await frame.locator('.recharts-scatter-symbol, .recharts-bar-rectangle, .recharts-area-curve').count();assert.ok(marks>5,'scientific marks visible');
  const png=core.injectPngPhys(await surface.screenshot(),300);assert.equal(core.parsePngChunks(png).physPpuX,11811);assert.deepEqual(png,core.injectPngPhys(await surface.screenshot(),300));
  fs.writeFileSync(out+'/'+name+'-a4.png',png);fs.writeFileSync(out+'/'+name+'.html',html);
  assert.equal(requests,0);assert.equal(JSON.stringify(payload),original);
  report.cases.push({name,passed:true,plot,box,metrics,ticks,marks,network_requests:requests,sha256:sha(png)});await page.close();
 }
 const historical=JSON.parse(fs.readFileSync(root+'/scripts/svis11_1/legacy-ssr.json','utf8'));
 for(const row of historical.cases){const bytes=fs.readFileSync(root+'/'+row.path);assert.equal(sha(bytes.toString('utf8').replace(/\r\n/g,'\n')),row.payload_sha256);assert.equal(sha(core.buildPrintHtml(JSON.parse(bytes),1,1)),row.html_sha256,'historical SSR '+row.path)}
 report.historical_ssr=historical.cases.length;report.passed=true;fs.writeFileSync(out+'/report.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e.stack);process.exitCode=1});

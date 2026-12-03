/* Real API input → compiled htmlWorker → JS-off Chromium → PNG, no network. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{Worker}=require('node:worker_threads');
const root=path.resolve(__dirname,'../..'),dist=root+'/apps/print-renderer/dist/apps/print-renderer/src/',core=require(dist+'rendererCore.js');
const {chromium}=require(root+'/node_modules/playwright-core');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function ssr(payload){return new Promise((resolve,reject)=>{const w=new Worker(dist+'htmlWorker.js',{workerData:{payload,pageIndex:1,pageCount:1}});w.once('error',reject);w.once('message',m=>m.html?resolve(m.html):reject(Error(m.error)));w.once('exit',c=>{if(c)reject(Error('worker exit '+c))});});}
async function main(){
 const out=path.resolve(process.argv[2]),payload=JSON.parse(fs.readFileSync(out+'/source.json','utf8')),original=JSON.stringify(payload);
 assert.deepEqual(core.validateRenderPayload(payload).violations,[]);
 const frozen=payload.sections[0].shared_chart.data;
 assert.equal(frozen.points.length,147);assert.equal(frozen.gaps.length,3);assert.equal(frozen.units.value,'усл. ед.');
 const html=await ssr(payload);assert.equal(html,await ssr(payload));assert.ok(!/<script\b/i.test(html));
 const executablePath=process.env.CISSTAT_TEST_CHROMIUM_PATH;assert.ok(executablePath&&fs.existsSync(executablePath),'real Chromium required');
 const browser=await chromium.launch({executablePath,chromiumSandbox:false,args:['--no-sandbox','--disable-dev-shm-usage']});
 const report={passed:false,scope:'SVIS-11.1 host HTTP source/compiled worker/Chromium; no VM certificate',cases:[]};
 try{
  const page=await browser.newPage({javaScriptEnabled:false,deviceScaleFactor:1});let requests=0;await page.route('**/*',r=>{requests++;r.abort()});
  await page.setContent(html);await page.evaluate(()=>document.fonts.ready);
  const {paginatePassportDocument}=require(dist+'pageSet.js');const plan=await page.evaluate(paginatePassportDocument,{maxPages:20});assert.equal(plan.pages.length,1);
  const surface=page.locator('#'+plan.pages[0].surface_id),text=await surface.textContent();
  for(const label of ['forecast_monitor_synthetic_n150.csv','синтетический демонстрационный датасет','Синтетический показатель','value','усл. ед.','Представление сформировано:','Результат зафиксирован:','Печать запрошена:','150','147'])assert.ok(text.includes(label),label);
  assert.ok(!text.includes('название не зафиксировано'));assert.ok(!text.includes('Расчёт: время не зафиксировано'));assert.ok(!text.includes('единицы неизвестны'));
  const ticks=await surface.locator('.recharts-xAxis .recharts-cartesian-axis-tick text').allTextContents();
  assert.ok(ticks.length>=3);for(const t of ticks)assert.match(t,/^20\d\d-01-01$/,'calendar year tick');
  const line=surface.locator('.recharts-line-curve');const d=await line.getAttribute('d');assert.ok((d.match(/M/g)||[]).length>=4,'three true gaps');
  const color=await line.evaluate(e=>getComputedStyle(e).stroke),legend=await surface.locator('[data-testid=shared-series-legend] span').evaluate(e=>getComputedStyle(e).borderTopColor);assert.equal(color,legend);
  const plot=await surface.locator('[data-testid=science-plot-frame]').boundingBox(),box=await surface.boundingBox();assert.ok(plot.height/box.height>=.35&&plot.height/box.height<=.40);
  const metrics=await surface.evaluate(s=>{const c=s.querySelector('[data-testid=print-page-content]');return {width:s.clientWidth,height:s.clientHeight,overflow:c.scrollHeight>c.clientHeight+1||c.scrollWidth>c.clientWidth+1}});assert.equal(metrics.overflow,false);assert.equal(metrics.width,2480);assert.equal(metrics.height,3508);
  const png=core.injectPngPhys(await surface.screenshot(),300);assert.equal(core.parsePngChunks(png).physPpuX,11811);assert.deepEqual(png,core.injectPngPhys(await surface.screenshot(),300));
  fs.writeFileSync(out+'/forecast-monitor-a4.png',png);fs.writeFileSync(out+'/source.html',html);
  report.cases.push({name:'real-demo-upload-eager-freeze-print',passed:true,ticks,points:frozen.points.length,gaps:frozen.gaps.length,metrics,sha256:sha(png)});
  const historical=JSON.parse(fs.readFileSync(root+'/scripts/svis11_1/legacy-ssr.json','utf8'));
  for(const row of historical.cases){const bytes=fs.readFileSync(root+'/'+row.path);assert.equal(sha(bytes.toString('utf8').replace(/\r\n/g,'\n')),row.payload_sha256);const p=JSON.parse(bytes);assert.equal(sha(core.buildPrintHtml(p,1,1)),row.html_sha256,'historical SSR '+row.path);}
  report.cases.push({name:'immutable-historical-SSR',passed:true,count:historical.cases.length});
  assert.equal(requests,0);assert.equal(JSON.stringify(payload),original);report.network_requests=requests;report.passed=true;
  fs.writeFileSync(out+'/report.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e.stack);process.exitCode=1});

/* Native host spike, real Python wire -> compiled htmlWorker -> JS-off Chromium.
 * Test-only no-sandbox; production sandbox/timeout/UDS policy is unchanged. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const {Worker}=require('node:worker_threads');
const root=path.resolve(__dirname,'../..'),dist=root+'/apps/print-renderer/dist/apps/print-renderer/src/';
const {chromium}=require(root+'/node_modules/playwright-core');
const core=require(dist+'rendererCore.js'),{paginatePassportDocument,buildPageArchive}=require(dist+'pageSet.js');
const dir=path.resolve(process.argv[2]||root+'/scripts/svis11/protocols/fixtures');
function ssr(payload){return new Promise((resolve,reject)=>{const w=new Worker(dist+'htmlWorker.js',{workerData:{payload,pageIndex:1,pageCount:1}});w.once('error',reject);w.once('message',m=>m.html?resolve(m.html):reject(Error(m.error)));w.once('exit',c=>{if(c)reject(Error('worker exit '+c))});});}
async function main(){
 const executablePath=process.env.CISSTAT_TEST_CHROMIUM_PATH;
 assert.ok(executablePath&&fs.existsSync(executablePath),'CISSTAT_TEST_CHROMIUM_PATH must name real Chromium; absence is FAIL');
 const browser=await chromium.launch({executablePath,chromiumSandbox:false,args:['--no-sandbox','--disable-dev-shm-usage']});
 const report={passed:false,node:process.version,browser:browser.version(),scope:'host compiled worker/Chromium, no VM certification',cases:[]};
 try{
  const page=await browser.newPage({javaScriptEnabled:false,deviceScaleFactor:1});let requests=0;
  await page.route('**/*',r=>{requests++;return r.abort()});
  for(const name of ['timeseries','large-screen','long-fields','sampled','figure','landscape','unknown-units','table','heatmap','multi','mixed','p01','p02','legacy','legacy-v2']){
   const payload=JSON.parse(fs.readFileSync(dir+'/'+name+'.json','utf8')),before=JSON.stringify(payload);
   assert.deepEqual(core.validateRenderPayload(payload).violations,[],name+' wire validation');
   const html=await ssr(payload);assert.equal(html,await ssr(payload),name+' deterministic worker SSR');
   assert.ok(!/<script\b/i.test(html));await page.setContent(html);await page.evaluate(()=>document.fonts.ready);
   if(name==='figure'){await assert.rejects(page.evaluate(paginatePassportDocument,{maxPages:20}),/render_content_overflow/,'compact profile must refuse indivisible full scientific content');report.cases.push({name,passed:true,expected_refusal:'render_content_overflow'});continue;}
   let plan=null;if(payload.options?.page_set)plan=await page.evaluate(paginatePassportDocument,{maxPages:20});
   const metrics=await page.evaluate(()=>[...document.querySelectorAll('[data-testid="print-page-surface"]')].filter(s=>s.style.display!=='none').map(s=>{
    const slot=s.querySelector('[data-testid="print-page-content"]'),n=s.querySelector('[data-testid="print-platform-notice"]');
    const font=Math.min(...[...s.querySelectorAll('.recharts-cartesian-axis-tick text')].map(e=>parseFloat(getComputedStyle(e).fontSize)));
    const bb=s.getBoundingClientRect();return {width:bb.width,height:bb.height,slotWidth:slot.clientWidth,slotHeight:slot.clientHeight,scrollWidth:slot.scrollWidth,scrollHeight:slot.scrollHeight,notices:s.querySelectorAll('[data-testid="print-platform-notice"]').length,noticeText:n?.textContent,noticeFont:n?parseFloat(getComputedStyle(n).fontSize):null,minTickFont:Number.isFinite(font)?font:null,paths:s.querySelectorAll('.recharts-line-curve').length,text:s.textContent,svg:[...s.querySelectorAll('svg.recharts-surface')].map(svg=>({width:svg.getBoundingClientRect().width,height:svg.getBoundingClientRect().height}))};
   }));
   console.log(JSON.stringify({name,metrics:metrics.map(({text,noticeText,...rest})=>rest)}));
   for(const m of metrics){assert.equal(m.notices,name==='legacy'?0:1);if(name!=='legacy'){assert.equal(m.noticeText,payload.snapshot.platform_notice.text);assert.ok(m.noticeFont>=35)}if(m.minTickFont!=null&&name!=='legacy')assert.ok(m.minTickFont>=35);}
   for(const m of metrics){assert.ok(m.scrollHeight<=m.slotHeight+1,name+' vertical overflow');assert.ok(m.scrollWidth<=m.slotWidth+1,name+' horizontal overflow');}
   if(['timeseries','large-screen','long-fields','sampled'].includes(name)){
    const plot=await page.locator('#'+plan.pages[0].surface_id+' [data-testid="science-plot-frame"]').boundingBox();
    assert.ok(plot.height/metrics[0].height>=.35&&plot.height/metrics[0].height<=.40,'plot-frame physical 35–40%');
    assert.ok(plot.width/metrics[0].width>.85,'nearly full width');
    const text=metrics[0].text;for(const label of ['Датасет:','Наблюдения массы.csv','Исследуемый признак','Структура данных','182','180'])assert.ok(text.includes(label),name+': '+label);
    const color=await page.locator('#'+plan.pages[0].surface_id+' .recharts-line-curve').evaluate(e=>getComputedStyle(e).stroke);const legend=await page.locator('#'+plan.pages[0].surface_id+' [data-testid=shared-series-legend] span').evaluate(e=>getComputedStyle(e).borderTopColor);assert.equal(legend,color,'legend matches the actual line');assert.equal(color,'rgb(46, 49, 146)','visible scientific line must resolve the fixed light source color');
    assert.ok(!text.includes('producer_not_reported'));assert.ok(!text.includes('selected_column='));
   }
   if(['timeseries','large-screen','long-fields','sampled','figure','multi','landscape','unknown-units'].includes(name)){
    const clipped=await page.locator('svg.recharts-surface').evaluateAll(svgs=>svgs.flatMap(svg=>{const box=svg.getBoundingClientRect();return [...svg.querySelectorAll('.recharts-cartesian-axis-tick text')].filter(e=>{const b=e.getBoundingClientRect();return b.left<box.left-1||b.right>box.right+1||b.top<box.top-1||b.bottom>box.bottom+1}).map(e=>e.textContent)}));
    assert.deepEqual(clipped,[],name+' tick labels clipped');
   }
   if(name==='multi'){assert.equal(metrics[0].paths,2,'two series');assert.ok(await page.locator('[data-testid=print-page-surface]:not([style*="display: none"]) .recharts-line-curve').evaluateAll(es=>es.some(e=>(e.getAttribute('d').match(/M/g)||[]).length>=2)),'null gap');assert.ok(metrics[0].text.includes('Факт'));assert.ok(metrics[0].text.includes('Прогноз'));const dashes=await page.locator('[data-testid=print-page-surface]:not([style*="display: none"]) .recharts-line-curve').evaluateAll(es=>es.map(e=>e.getAttribute('stroke-dasharray')));assert.ok(dashes.some(Boolean),'real forecast dash');}
   if(name==='table'){assert.ok(metrics[0].text.includes('кг'));assert.ok(metrics[0].text.includes('%'));assert.ok(metrics[0].text.includes('0,001'));assert.ok(metrics[0].text.includes('не измерено'));const text=metrics.map(m=>m.text).join(' ');for(let i=0;i<95;i++)assert.equal(text.split('строка_'+String(i).padStart(3,'0')).length-1,1,'each frozen row exactly once');assert.ok(metrics.length>1);for(const d of plan.pages)assert.equal(await page.locator('#'+d.surface_id+' thead th').count(),4);}
   if(name==='spearman'){assert.ok(metrics[0].text.includes('Spearman'));assert.ok(metrics[0].text.includes('0,6'));assert.ok(!metrics[0].text.includes('-0,2'));}
   if(name==='heatmap'){for(const m of metrics)assert.ok(m.text.includes('Шкала: -1 — 0 — 1'));const cells=await page.locator('[data-testid=print-page-surface]:not([style*="display: none"]) [data-testid=shared-heatmap] td').count();assert.equal(cells,48,'complete matrix across repeated column bands');const colors=await page.locator('[data-testid="shared-heatmap"] td').evaluateAll(es=>es.map(e=>getComputedStyle(e).backgroundColor));assert.notEqual(colors[0],colors[3]);assert.notEqual(colors[1],colors[2]);}
   if(name==='p01'||name==='p02'){
    assert.ok(plan.pages.length>1,'measured continuation pages');
    const text=metrics.map(m=>m.text).join(' ');
    for(let i=0;i<60;i++)assert.equal(text.split('metric_'+String(i).padStart(3,'0')).length-1,1,'each frozen metric exactly once');
   }
   const buffers=[];for(let i=0;i<metrics.length;i++){
    const locator=plan?page.locator('#'+plan.pages[i].surface_id):page.locator('[data-testid="print-page-surface"]');
    const png=core.injectPngPhys(await locator.screenshot(),300),info=core.parsePngChunks(png);assert.equal(info.physPpuX,11811);assert.ok(info.idatBytes>0);
    assert.deepEqual(png,core.injectPngPhys(await locator.screenshot(),300),name+' deterministic PNG');
    buffers.push({name:`page-${String(i+1).padStart(3,'0')}.png`,data:png});fs.writeFileSync(path.dirname(dir)+'/'+name+'-'+(i+1)+'.png',png);
    if(name==='large-screen')assert.deepEqual(png,fs.readFileSync(path.dirname(dir)+'/timeseries-1.png'),'screen geometry must not control scientific print');
   }
   if(plan){
    const {width,height}=metrics[0],sha=b=>createHash('sha256').update(b).digest('hex');
    const metadata=Buffer.from(JSON.stringify({schema_version:'pgv.page_metadata/1',source_payload:payload,renderer_version:'print-renderer/1',font_profile:'print-fonts-dejavu/1',page_count:buffers.length,pages:buffers.map((p,i)=>({...plan.pages[i],index:i+1,filename:p.name,size_bytes:p.data.length,width,height,ppi:300,sha256:sha(p.data)}))}));
    const mm=payload.snapshot.print.profile_id==='figure-landscape'?{width:203.2,height:127}:payload.snapshot.print.profile_id==='a4-landscape'?{width:297,height:210}:{width:210,height:297};
    fs.writeFileSync(path.dirname(dir)+'/'+name+'.zip',buildPageArchive(buffers,metadata,{schema_version:'pgv.print_manifest/1',page_set_version:'pgv.page_set/1',set_id:payload.request_id,render_version:'print-renderer/1',metadata_filename:'metadata.json',data_included:false,profile_id:payload.snapshot.print.profile_id,width,height,ppi:300,intended_size_mm:mm,unit_count:plan.unit_count,pages:plan.pages}));
   }
   assert.equal(JSON.stringify(payload),before,'frozen payload mutated');
   report.cases.push({name,passed:true,pages:metrics.length,metrics:metrics.map(({text,noticeText,...m})=>m),unit_count:plan?.unit_count});
  }
  const huge=JSON.parse(fs.readFileSync(dir+'/table.json','utf8'));
  huge.sections[0].shared_table.rows[0].country='Очень длинное значение '.repeat(2000);
  huge.snapshot.display.sections[0].shared_table=huge.sections[0].shared_table;
  await page.setContent(await ssr(huge));await page.evaluate(()=>document.fonts.ready);
  await assert.rejects(page.evaluate(paginatePassportDocument,{maxPages:20}),/render_content_overflow/,'indivisible row must be refused');
  const table=JSON.parse(fs.readFileSync(dir+'/table.json','utf8'));await page.setContent(await ssr(table));await page.evaluate(()=>document.fonts.ready);
  await assert.rejects(page.evaluate(paginatePassportDocument,{maxPages:1}),/export_too_large/,'page budget must be refused');
  report.cases.push({name:'true-overflow-and-page-budget',passed:true});
  assert.equal(requests,0,'unexpected network request');report.network_requests=requests;report.passed=true;
  fs.writeFileSync(path.dirname(dir)+'/chromium.json',JSON.stringify(report,null,2)+'\n');
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e.stack);process.exitCode=1});

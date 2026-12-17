/* Native mode is explicit; SSR never reports native acceptance. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const core=require('../../apps/print-renderer/dist/apps/print-renderer/src/rendererCore.js');
const {buildRenderedPageSet}=require('../../apps/print-renderer/dist/apps/print-renderer/src/pageSetOutput.js');
const {paginatePassportDocument}=require('../../apps/print-renderer/dist/apps/print-renderer/src/pageSet.js');
async function main(){
 const native=process.argv.includes('--native'),dir=process.argv[2];let browser;
 if(native){const executablePath=process.env.CISSTAT_TEST_CHROMIUM_PATH;assert.ok(executablePath&&fs.existsSync(executablePath),'Real browser required');browser=await require('playwright-core').chromium.launch({executablePath,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});}
 const report={passed:false,native,cases:[]};
 try{
  const page=browser?await browser.newPage({javaScriptEnabled:false,deviceScaleFactor:1}):null;
  const requests=[];if(page)await page.route('**/*',r=>{requests.push(r.request().url());return r.abort();});
  const names=fs.readdirSync(dir).filter(n=>n.endsWith('.json'));assert.equal(names.length,12);
  for(const name of names)for(const profile of ['a4-portrait','a4-landscape']){
   const p=JSON.parse(fs.readFileSync(path.join(dir,name),'utf8'));p.snapshot.print.profile_id=profile;
   assert.deepEqual(core.validateRenderPayload(p).violations,[],name);
   const html=core.buildPrintHtml(p,1,1);if(name!=='oof.json'){assert.ok(html.includes('data-report-flow="true"'),name);assert.ok(html.includes('modeling-report-table'));}
   const invalid=JSON.parse(JSON.stringify(p));invalid.snapshot.display.sections.pop();invalid.sections.pop();assert.ok(core.validateRenderPayload(invalid).violations.length,'missing report section rejected');
   if(page){
    await page.setContent(html);await page.evaluate(()=>document.fonts.ready);
    const cells=()=>{const all=[...document.querySelectorAll('[data-report-section] [data-report-cell]')];return all.filter(e=>e.getAttribute('data-repeat')!=='true').map(e=>({section:e.closest('[data-report-section]').getAttribute('data-report-section'),band:e.closest('[data-report-band]').getAttribute('data-report-band'),row:e.closest('[data-report-row]').getAttribute('data-report-row'),part:e.closest('[data-report-part]').getAttribute('data-report-part'),col:e.getAttribute('data-report-cell'),value:e.textContent}));};
    const before=await page.evaluate(cells);
    const plan=await page.evaluate(paginatePassportDocument,{maxPages:20});
    // Compare the multiset of every fragment, not only a row count. Original is hidden.
    const after=await page.evaluate(()=>[...document.querySelectorAll('[id^="pgv-page-"] [data-report-cell]')].filter(e=>e.getAttribute('data-repeat')!=='true').map(e=>({section:e.closest('[data-report-section]').getAttribute('data-report-section'),band:e.closest('[data-report-band]').getAttribute('data-report-band'),row:e.closest('[data-report-row]').getAttribute('data-report-row'),part:e.closest('[data-report-part]').getAttribute('data-report-part'),col:e.getAttribute('data-report-cell'),value:e.textContent})));
    const sorted=a=>a.map(x=>JSON.stringify(x)).sort();assert.deepEqual(sorted(after),sorted(before),name+' exact cells/continuations');
    for(const d of plan.pages){const m=await page.locator('#'+d.surface_id).evaluate(e=>{const s=e.querySelector('[data-testid="print-page-content"]');return {clientWidth:s.clientWidth,scrollWidth:s.scrollWidth,clientHeight:s.clientHeight,scrollHeight:s.scrollHeight};});assert.equal(core.detectSurfaceOverflow(m),false,JSON.stringify(m));}
    const pages=[];
    for(const d of plan.pages){const png=core.injectPngPhys(await page.locator('#'+d.surface_id).screenshot(),300);assert.equal(core.parsePngChunks(png).physPpuX,11811);pages.push({name:`page-${String(pages.length+1).padStart(3,'0')}.png`,data:png});}
    const geometry=core.parsePngChunks(pages[0].data);
    const {archive}=buildRenderedPageSet(p,plan,pages,geometry.width,geometry.height,300);
    const stem=name.replace('.json','')+'-'+profile;
    fs.writeFileSync(path.join(dir,stem+'.zip'),archive);fs.writeFileSync(path.join(dir,stem+'.payload.json'),JSON.stringify(p));
    report.cases.push({name,profile,pages:plan.pages.length,fragments:before.length});
    if(name==='tuning.json'){
     await page.setContent(html);await assert.rejects(page.evaluate(paginatePassportDocument,{maxPages:1}),/export_too_large/);
    }
   }else report.cases.push({name,profile,ssr:true});
  }
  assert.deepEqual(requests,[]);report.passed=true;console.log(JSON.stringify(report));
 }finally{if(browser)await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});

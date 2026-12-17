/* Native-only corpus. No skip/fallback. Production pagination/PDF/ZIP assembler. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const dist='../../apps/print-renderer/dist/apps/print-renderer/src/';
const core=require(dist+'rendererCore.js'),{paginatePassportDocument}=require(dist+'pageSet.js');
const {preparePdfVolume,buildModelingCollection}=require(dist+'modelingCollection.js');
const {resolvePrintProfile}=require('../../apps/print-renderer/dist/packages/ui/print/printSchema.js');
async function main(){
 const dir=process.argv[2],executablePath=process.env.CISSTAT_TEST_CHROMIUM_PATH;
 assert.ok(executablePath&&fs.existsSync(executablePath),'Real approved Chromium required');
 const browser=await require('playwright-core').chromium.launch({executablePath,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 const results=[];
 try{
  const names=fs.readdirSync(dir).filter(n=>n.endsWith('.json'));assert.equal(names.length,4);
  for(const name of names){
   const p=JSON.parse(fs.readFileSync(path.join(dir,name),'utf8')),g=resolvePrintProfile(p.snapshot.print.profile_id);
   assert.deepEqual(core.validateRenderPayload(p).violations,[]);
   const context=await browser.newContext({javaScriptEnabled:false,viewport:{width:g.width_px,height:g.height_px},deviceScaleFactor:1});
   const page=await context.newPage();await page.route('**/*',r=>r.abort());await page.setContent(core.buildPrintHtml(p,1,1));await page.evaluate(()=>document.fonts.ready);
   const cells=()=>[...document.querySelectorAll('[data-report-cell]')].filter(e=>e.getAttribute('data-repeat')!=='true'&&e.closest('[data-report-section]')).map(e=>[e.closest('[data-report-section]').getAttribute('data-report-section'),e.closest('[data-report-row]').getAttribute('data-report-row'),e.closest('[data-report-part]').getAttribute('data-report-part'),e.getAttribute('data-report-cell'),e.textContent].join('|')).sort();
   const before=await page.evaluate(cells);
   const plan=await page.evaluate(paginatePassportDocument,{maxPages:100,pagesPerVolume:20});assert.ok(plan.pages.length>20&&plan.pages.length<=100,'Fixture must actually span volumes');
   // Only generated pages; the hidden original must not count twice.
   await page.evaluate(()=>document.querySelector('[data-testid="print-page-surface"]:not([id^="pgv-page-"])')?.remove());
   assert.deepEqual(await page.evaluate(cells),before,'every table fragment preserved exactly');
   for(const d of plan.pages){const text=await page.locator('#'+d.surface_id).textContent();assert.match(text,/Том \d+ из \d+/);}
   const files=[];const fmt=p.options.output_format;
   if(fmt==='pdf')for(let start=0;start<plan.pages.length;start+=20){
    await page.evaluate(preparePdfVolume,{surfaceIds:plan.pages.slice(start,start+20).map(p=>p.surface_id),widthMm:g.width_mm,heightMm:g.height_mm});
    files.push({name:`volume-${String(start/20+1).padStart(3,'0')}.pdf`,data:await page.pdf({printBackground:true,preferCSSPageSize:true,width:`${g.width_mm}mm`,height:`${g.height_mm}mm`,margin:{top:0,bottom:0,left:0,right:0}})});
   }else for(let i=0;i<plan.pages.length;i++)files.push({name:`volume-${String(Math.floor(i/20)+1).padStart(3,'0')}/page-${String(i%20+1).padStart(3,'0')}.png`,data:core.injectPngPhys(await page.locator('#'+plan.pages[i].surface_id).screenshot(),300)});
   // A single selected sheet exercises the last-child/no-trailing-break case.
   // Keep it outside the delivered collection: it is a native engine probe.
   if(fmt==='pdf'){
    await page.evaluate(preparePdfVolume,{surfaceIds:[plan.pages[0].surface_id],widthMm:g.width_mm,heightMm:g.height_mm});
    fs.writeFileSync(path.join(dir,name+'.single.pdf'),await page.pdf({printBackground:true,preferCSSPageSize:true,width:`${g.width_mm}mm`,height:`${g.height_mm}mm`,margin:{top:0,bottom:0,left:0,right:0}}));
   }
   const {archive}=buildModelingCollection(p,plan,files);fs.writeFileSync(path.join(dir,name+'.zip'),archive);
   results.push({name,pages:plan.pages.length,volumes:Math.ceil(plan.pages.length/20),bytes:archive.length});await context.close();
  }
  console.log(JSON.stringify({passed:true,native:true,cases:results}));
 }finally{await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});

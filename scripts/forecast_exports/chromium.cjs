/* Native host layout/PNG oracle. Controlled lifecycle tests are not this test.
 * Host --no-sandbox is test-only; production launch policy is unchanged. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../..'),dist=root+'/apps/print-renderer/dist/apps/print-renderer/src/';
const {chromium}=require(root+'/node_modules/playwright-core');
const core=require(dist+'rendererCore.js'),{paginatePassportDocument}=require(dist+'pageSet.js');
const {buildRenderedPageSet}=require(dist+'pageSetOutput.js');
const {buildTableViewModel}=require(root+'/apps/print-renderer/dist/packages/ui/lib/scientificPresenters.js');
async function main(){
 const executablePath=process.env.CISSTAT_TEST_CHROMIUM_PATH;
 assert.ok(executablePath&&fs.existsSync(executablePath),'CISSTAT_TEST_CHROMIUM_PATH must name installed Chromium; missing is FAIL');
 const dir=path.resolve(process.argv[2]),files=fs.readdirSync(dir).filter(f=>f.startsWith('forecasting.')&&f.endsWith('.json')).sort();
 assert.equal(files.length,21,'seven views times three print profiles');
 const browser=await chromium.launch({executablePath,chromiumSandbox:false,args:['--no-sandbox','--disable-dev-shm-usage']});
 const report={passed:false,browser:browser.version(),scope:'host layout and actual PNG; not VM/container certification',cases:[]};
 try{
  const page=await browser.newPage({javaScriptEnabled:false,deviceScaleFactor:1,locale:'ru-RU',timezoneId:'UTC'});
  await page.route('**/*',r=>r.abort());
  for(const name of files){
   const payload=JSON.parse(fs.readFileSync(path.join(dir,name),'utf8')),before=JSON.stringify(payload);
   assert.deepEqual(core.validateRenderPayload(payload).violations,[],name+' wire');
   if(payload.snapshot.view_id==='forecasting.forecast.chart') {
    // Honest reproduction of the preserved historical SVG path on the same
    // frozen facts: the EXACT screen_svg is taken from the frozen snapshot
    // and restored into the legacy wire (the pre-reflow builder did the
    // same through _snapshot_section_svg). A missing screen_svg is a FAIL,
    // never a silent unwired placeholder -- deleting shared_chart without
    // restoring the geometry made the renderer print "график не фабрикуется"
    // and the diagnostic reported a false legacyForecastOverflow=false;
    // that was the past delivery error (native measurement 21.12.2026).
    const screenSvg=payload.snapshot.display.sections[0].screen_svg;
    assert.ok(typeof screenSvg==='string'&&screenSvg.trim(),name+' frozen screen_svg required for the legacy reproduction');
    const legacy=JSON.parse(before);
    delete legacy.snapshot.display.sections[0].shared_chart;
    delete legacy.sections[0].shared_chart;
    legacy.sections[0].svg_xml=screenSvg;
    assert.deepEqual(core.validateRenderPayload(legacy).violations,[],name+' legacy wire');
    await page.setContent(core.buildPrintHtml(legacy,1,1));await page.evaluate(()=>document.fonts.ready);
    let refused=false;
    try {await page.evaluate(paginatePassportDocument,{maxPages:20});}
    catch(e){if(!/render_content_overflow/.test(String(e)))throw e;refused=true;}
    // Historical signature on the same frozen facts: the magnified screen
    // SVG overflows BOTH album pages and fits only portrait. Two album RED
    // at portrait PASS proves the reproduction is real, not a placeholder.
    const album=payload.snapshot.print.profile_id!=='a4-portrait';
    assert.equal(refused,album,name+' legacy screen-SVG reflow signature (two album RED, portrait PASS)');
    console.log(JSON.stringify({name,legacyForecastOverflow:refused}));
   }
   await page.setContent(core.buildPrintHtml(payload,1,1));await page.evaluate(()=>document.fonts.ready);
   let plan;
   try { plan=await page.evaluate(paginatePassportDocument,{maxPages:20}); }
   catch(error){
    const code=/export_too_large/.test(String(error))?'export_too_large':/render_content_overflow/.test(String(error))?'render_content_overflow':null;
    if(payload.snapshot.print.profile_id!=='figure-landscape'||!code)throw error;
    // The compact figure can honestly refuse a whole scientific sheet at
    // platform font/page budgets -- including the forecast chart, whose
    // indivisible section (full-width reflowed chart plus honest notes)
    // exceeds the compact card slot (~340px after the science frame,
    // native measurement 21.12.2026). A4 refusals are always failures.
    if(payload.snapshot.view_id==='forecasting.forecast.chart'){
     // Honesty guard: count the refusal only when the REAL reflowed chart
     // is on the refused page -- not an unwired placeholder and not the
     // magnified screen SVG (the inverse of the past false negative).
     assert.equal(await page.locator('[data-testid="print-page-surface"]').count(),1,name+' refusal restores a single source page');
     const plot=page.locator('[data-testid="forecast-chart"] svg.recharts-surface').first();
     const box=await plot.boundingBox();assert.ok(box&&box.width>1900&&box.height>300,name+' refused with the real reflowed forecast');
     assert.equal(await page.locator('[data-testid="print-chart-unwired"]').count(),0,name+' refusal is not an unwired placeholder');
     assert.equal(await page.locator('[data-testid="frozen-svg-print-width"]').count(),0,name+' refusal is not screen SVG magnification');
    }
    report.cases.push({name,passed:true,expected_refusal:code});console.log(JSON.stringify(report.cases.at(-1)));continue;
   }
   assert.ok(plan.pages.length>0&&plan.pages.length<=20,name+' page budget');
   if(payload.snapshot.view_id==='forecasting.forecast.chart') {
    assert.equal(payload.sections[0].shared_chart.kind,'forecast/1');
    const plot=page.locator('#'+plan.pages[0].surface_id+' [data-testid="forecast-chart"] svg.recharts-surface');
    const box=await plot.boundingBox();assert.ok(box&&box.width>1900&&box.height>300,'full width reflowed forecast');
    assert.equal(await page.locator('#'+plan.pages[0].surface_id+' [data-testid="frozen-svg-print-width"]').count(),0,'no screen SVG magnification');
   }
   const images=[];
   for(const planned of plan.pages){
    const surface=page.locator('#'+planned.surface_id);
    const metrics=await surface.evaluate(s=>{
     const slot=s.querySelector('[data-testid="print-page-content"]');
     return {width:s.clientWidth,height:s.clientHeight,scrollWidth:slot.scrollWidth,clientWidth:slot.clientWidth,scrollHeight:slot.scrollHeight,clientHeight:slot.clientHeight};
    });
    assert.ok(metrics.scrollWidth<=metrics.clientWidth+1,name+' horizontal overflow');
    assert.ok(metrics.scrollHeight<=metrics.clientHeight+1,name+' vertical overflow');
    const png=core.injectPngPhys(await surface.screenshot(),300),chunks=core.parsePngChunks(png);
    assert.equal(chunks.physPpuX,11811);assert.equal(chunks.physPpuY,11811);assert.ok(chunks.idatBytes>0);
    images.push({name:`page-${String(images.length+1).padStart(3,'0')}.png`,data:png});
   }
   if(payload.snapshot.view_id==='forecasting.forecast.sensitivity'){
    const source=payload.sections[0].shared_table,rows=source.rows;
    const vm=buildTableViewModel(source,rows);assert.ok(vm.ok);
    for(let i=0;i<rows.length;i++)for(const key of ['combo','params','terminal','steps']){
     const text=await page.locator(plan.pages.map(p=>'#'+p.surface_id+` [data-report-row="${i}"] [data-report-cell="${key}"]:not([data-repeat="true"])`).join(',')).allTextContents();
     assert.equal(text.join(''),vm.vm.rows[i][vm.vm.columns.findIndex(c=>c.id===key)].isNa?'НД':vm.vm.rows[i][vm.vm.columns.findIndex(c=>c.id===key)].text,name+' complete cell '+i+':'+key);
    }
   }
   const m=await page.locator('#'+plan.pages[0].surface_id).boundingBox();
   const output=buildRenderedPageSet(payload,plan,images,m.width,m.height,300);
   fs.writeFileSync(path.join(dir,name.replace(/\.json$/,'.zip')),output.archive);
   assert.equal(JSON.stringify(payload),before,'immutable source');
   report.cases.push({name,pages:images.length,passed:true});console.log(JSON.stringify(report.cases.at(-1)));
  }
  report.passed=true;fs.writeFileSync(path.join(dir,'native-report.json'),JSON.stringify(report,null,2));
 }finally{await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});

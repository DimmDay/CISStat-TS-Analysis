/* Real host Chromium layout oracle; no network, auth cookies or production mutation. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../..'),{chromium}=require(root+'/node_modules/playwright-core');
const core=require(root+'/apps/print-renderer/dist/apps/print-renderer/src/rendererCore.js');
async function main(){
 const executablePath=process.env.CISSTAT_TEST_CHROMIUM_PATH;
 if(!executablePath||!fs.existsSync(executablePath))throw Error('CISSTAT_TEST_CHROMIUM_PATH must name a real host test browser');
 const browser=await chromium.launch({executablePath,headless:true,chromiumSandbox:false,args:['--no-sandbox','--disable-dev-shm-usage']});
 const report={passed:false,browser:browser.version(),scope:'real compiled host Chromium; host launcher only; not final-image sandbox/UDS certification',cases:[]};
 try{
 const context=await browser.newContext({javaScriptEnabled:false,deviceScaleFactor:1,locale:'ru-RU',timezoneId:'UTC'});await context.route('**/*',r=>r.abort());const page=await context.newPage();
 const cases=['upload.chart.series','upload.distribution.histogram','upload.overview.tech_table'].map(view=>({name:view,payload:JSON.parse(fs.readFileSync(root+'/tests/fixtures/pgv_png_ssr/'+view+'.json','utf8')),fits:true}));
 const copy=()=>JSON.parse(JSON.stringify(cases[0].payload));
 const fixed=copy();fixed.sections[0].height_px=3100;cases.push({name:'explicit_indivisible_height',payload:fixed,fits:false});
 const wide=copy();wide.sections[0].svg_xml=wide.sections[0].svg_xml.replace('width="600"','width="4000"');cases.push({name:'legacy_wide_vector_rejected',payload:wide,fits:false});
 const mini=copy();mini.options={scale:.25};cases.push({name:'readiness_scale_geometry',payload:mini,fits:true});
 for(const c of cases){const input=JSON.stringify(c.payload),checked=core.validateRenderPayload(c.payload);assert.deepEqual(checked.violations,[]);
 await page.setContent(core.buildPrintHtml(c.payload,1,1));await page.evaluate(()=>document.fonts.ready);
 const measured=await page.evaluate(()=>{
  const surface=document.querySelector('[data-testid="print-page-surface"]'),target=surface.querySelector('[data-testid="print-probe-content"]')||surface,slot=target.querySelector('[data-testid="print-page-content"]');
  const metrics={scrollWidth:Math.max(target.scrollWidth,target.clientWidth+Math.max(0,slot.scrollWidth-slot.clientWidth)),clientWidth:target.clientWidth,scrollHeight:Math.max(target.scrollHeight,target.clientHeight+Math.max(0,slot.scrollHeight-slot.clientHeight)),clientHeight:target.clientHeight};
  const footer=target.querySelector('[data-testid="print-footer"]'),header=target.querySelector('[data-testid="print-header"]'),svg=target.querySelector('[data-testid="frozen-svg-geometry"] svg')||target.querySelector('svg');
  return {metrics,header:!!header,footer:!!footer,svg:svg?{width:svg.getAttribute('width'),height:svg.getAttribute('height'),d:svg.querySelector('path')?.getAttribute('d')}:null,minFrameFont:Math.min(...[...header.querySelectorAll('span'),...footer.querySelectorAll('span')].map(e=>parseFloat(getComputedStyle(e).fontSize)))};
 });
 console.log(JSON.stringify({stage:'measured',name:c.name,expected_fit:c.fits,...measured}));
 assert.equal(!core.detectSurfaceOverflow(measured.metrics),c.fits,c.name);assert.ok(measured.header&&measured.footer);assert.ok(measured.minFrameFont>=35,c.name+' physical typography');assert.equal(JSON.stringify(c.payload),input,'source mutation');
 if(c.fits&&measured.svg){assert.equal(measured.svg.width,/width="([^"]+)/.exec(c.payload.sections[0].svg_xml)[1]);assert.equal(measured.svg.height,'300');assert.equal(measured.svg.d,'M0 200 L600 0');}
 if(c.fits){const png=core.injectPngPhys(await page.locator('[data-testid="print-page-surface"]').screenshot(),300);const info=core.parsePngChunks(png);assert.equal(info.physPpuX,11811);assert.equal(info.physPpuY,11811);assert.ok(info.idatBytes>0);}
 report.cases.push({name:c.name,expected_fit:c.fits,...measured});
 }report.passed=true;console.log(JSON.stringify(report));
 }finally{await browser.close();}
}
main().catch(e=>{console.error('Chromium overflow oracle failed: '+e.message);process.exitCode=1;});

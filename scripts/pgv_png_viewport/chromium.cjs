/* Synthetic data; exact observed Recharts root format926x354; real host Chromium. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../..');
const{chromium}=require(root+'/node_modules/playwright-core');
const core=require(root+'/apps/print-renderer/dist/apps/print-renderer/src/rendererCore.js');
async function main(){
 const browserPath=process.env.CISSTAT_TEST_CHROMIUM_PATH;
 assert.ok(browserPath&&fs.existsSync(browserPath),'Real Chromium path required');
 const browser=await chromium.launch({executablePath:browserPath,headless:true,chromiumSandbox:false,args:['--no-sandbox','--disable-dev-shm-usage']});
 const report={passed:false,scope:'real compiled host Chromium; not VM sandbox certification',cases:[]};
 try{
  const page=await browser.newPage({javaScriptEnabled:false,deviceScaleFactor:1});await page.route('**/*',r=>r.abort());
  for(const test of [{name:'observed_responsive_926x354',w:926,h:354,fits:true},{name:'responsive_wide_scaled',w:4000,h:354,fits:true},{name:'responsive_too_tall',w:926,h:3000,fits:false}]){
   const payload=JSON.parse(fs.readFileSync(root+'/tests/fixtures/pgv_png_ssr/upload.chart.series.json'));
   const d=`M20 ${test.h-30} L${test.w-20} 20`;
   const xml=`<svg xmlns="http://www.w3.org/2000/svg" class="recharts-surface" width="${test.w}" height="${test.h}" viewBox="0 0 ${test.w} ${test.h}" style="width:100%;height:100%"><defs><clipPath id="plot"><rect width="${test.w}" height="${test.h}"/></clipPath></defs><path clip-path="url(#plot)" d="${d}" fill="none" stroke="var(--chart-blue)" stroke-width="4"/><text x="30" y="40" font-size="36" fill="var(--chart-axis-text)">Синтетический ряд</text></svg>`;
   payload.sections[0].svg_xml=xml;const before=JSON.stringify(payload);
   await page.setContent(core.buildPrintHtml(payload,1,1));await page.evaluate(()=>document.fonts.ready);
   const measured=await page.evaluate(()=>{
    const surface=document.querySelector('[data-testid="print-page-surface"]'),slot=document.querySelector('[data-testid="print-page-content"]'),svg=document.querySelector('svg');
    return{page_width:surface.clientWidth,page_height:surface.clientHeight,content_width:Math.max(surface.scrollWidth,surface.clientWidth+Math.max(0,slot.scrollWidth-slot.clientWidth)),content_height:Math.max(surface.scrollHeight,surface.clientHeight+Math.max(0,slot.scrollHeight-slot.clientHeight)),svg_width:svg.getBoundingClientRect().width,svg_height:svg.getBoundingClientRect().height,viewBox:svg.getAttribute('viewBox'),path:svg.querySelector('path').getAttribute('d'),stroke:getComputedStyle(svg.querySelector('path')).stroke,min_frame_font:Math.min(...[...document.querySelectorAll('[data-testid="print-header"] span,[data-testid="print-footer"] span')].map(e=>parseFloat(getComputedStyle(e).fontSize))),header:!!document.querySelector('[data-testid="print-header"]'),footer:!!document.querySelector('[data-testid="print-footer"]')};
   });
   report.cases.push({name:test.name,expected_fit:test.fits,...measured});
   console.log(JSON.stringify({stage:'measured',...report.cases.at(-1)}));
   assert.equal(measured.content_width<=measured.page_width+1&&measured.content_height<=measured.page_height+1,test.fits,test.name+' overflow');
   assert.ok(measured.svg_width>1900);assert.ok(Math.abs(measured.svg_height/measured.svg_width-test.h/test.w)<.001);
   assert.equal(measured.viewBox,`0 0 ${test.w} ${test.h}`);assert.equal(measured.path,d);assert.equal(measured.stroke,'rgb(37, 99, 235)');assert.ok(measured.min_frame_font>=35);assert.ok(measured.header&&measured.footer);assert.equal(JSON.stringify(payload),before);
   if(test.fits){const png=core.injectPngPhys(await page.locator('[data-testid="print-page-surface"]').screenshot(),300);const info=core.parsePngChunks(png);assert.equal(info.width,2400);assert.equal(info.height,1500);assert.equal(info.physPpuX,11811);assert.ok(info.idatBytes>0);}
  }
  report.passed=true;console.log(JSON.stringify(report));
 }finally{await browser.close();}
}
main().catch(e=>{console.error(e.message);process.exitCode=1});

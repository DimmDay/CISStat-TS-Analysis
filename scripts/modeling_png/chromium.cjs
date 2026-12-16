/* Real physical-width regression for frozen modeling SVG; synthetic data only. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../..'),{chromium}=require(root+'/node_modules/playwright-core');
const core=require(root+'/apps/print-renderer/dist/apps/print-renderer/src/rendererCore.js');
(async()=>{const browser=await chromium.launch({executablePath:process.env.CISSTAT_TEST_CHROMIUM_PATH,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 const results=[];try{const page=await browser.newPage({javaScriptEnabled:false,deviceScaleFactor:1});await page.route('**/*',r=>r.abort());
 for(const profile of ['figure-landscape','a4-portrait','a4-landscape']) for(const width of [600,926,4000]){
  const p=JSON.parse(fs.readFileSync(root+'/tests/fixtures/pgv_png_ssr/upload.chart.series.json'));
  p.snapshot.print.profile_id=profile;const height=210;
  p.sections[0].svg_xml=`<svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" style="width:100%;height:100%"><path d="M0 180 L${width} 20" fill="none" stroke="#2563eb"/><text x="20" y="40">Synthetic OOF</text></svg>`;
  await page.setContent(core.buildPrintHtml(p,1,1));await page.evaluate(()=>document.fonts.ready);
  const m=await page.evaluate(()=>{const svg=document.querySelector('svg'),frame=document.querySelector('[data-testid="frozen-svg-print-width"]'),slot=document.querySelector('[data-testid="print-page-content"]');return {svg:svg.getBoundingClientRect().width,frame:frame.getBoundingClientRect().width,ratio:svg.getBoundingClientRect().height/svg.getBoundingClientRect().width,slot:slot.clientWidth,scroll:slot.scrollWidth};});
  results.push({profile,width,...m});assert.ok(Math.abs(m.svg-m.frame)<1,JSON.stringify(m));assert.ok(m.svg>=m.slot-4,JSON.stringify(m));assert.ok(m.scroll<=m.slot+2,JSON.stringify(m));assert.ok(Math.abs(m.ratio-height/width)<.001);
  const out=process.env.MODELING_PNG_OUT;if(out){fs.mkdirSync(out,{recursive:true});await page.locator('[data-testid="print-page-surface"]').screenshot({path:path.join(out,profile+'-'+width+'.png')});}
 }
 console.log(JSON.stringify({passed:true,scope:'host Chromium; not VM certification',cases:results}));
 }finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});

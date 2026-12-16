/* Native regression: versioned science sheets use print width; legacy oracles
 * independently retain intrinsic sizing. Synthetic real HTTP-frozen OOF wire. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../..'),{chromium}=require(root+'/node_modules/playwright-core');
const core=require(root+'/apps/print-renderer/dist/apps/print-renderer/src/rendererCore.js');
async function main(){
 const executablePath=process.env.CISSTAT_TEST_CHROMIUM_PATH;
 assert.ok(executablePath&&fs.existsSync(executablePath),'Real approved Chromium path required');
 const browser=await chromium.launch({executablePath,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 const results=[];
 try{
  const page=await browser.newPage({javaScriptEnabled:false,deviceScaleFactor:1});const requests=[];
  await page.route('**/*',r=>{requests.push(r.request().url());return r.abort();});
  for(const profile of ['figure-landscape','a4-portrait','a4-landscape']) for(const width of [600,926,4000]){
   const p=JSON.parse(fs.readFileSync(root+'/tests/fixtures/modeling_png/oof.json','utf8'));
   p.snapshot.print.profile_id=profile;const height=210;
   const xml=`<svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" style="width:100%;height:100%"><path d="M0 180 L${width} 20" fill="none" stroke="#2563eb"/><text x="20" y="40">Synthetic OOF</text></svg>`;
   p.sections[0].svg_xml=xml;const before=JSON.stringify(p);
   assert.deepEqual(core.validateRenderPayload(p).violations,[]);
   await page.setContent(core.buildPrintHtml(p,1,1));await page.evaluate(()=>document.fonts.ready);
   const m=await page.evaluate(()=>{
    const surface=document.querySelector('[data-testid="print-page-surface"]'),target=surface.querySelector('[data-testid="print-probe-content"]')||surface,frame=document.querySelector('[data-testid="frozen-svg-print-width"]'),slot=document.querySelector('[data-testid="print-page-content"]');
    const box=frame.getBoundingClientRect();const inner=frame.querySelector('svg');
    return {width:box.width,height:box.height,slot:slot.clientWidth,innerWidth:inner.getAttribute('width'),innerHeight:inner.getAttribute('height'),path:inner.querySelector('path').getAttribute('d'),metadata:document.querySelector('[data-testid="print-header"]').textContent,legend:document.querySelector('[data-testid="print-chart-section"]').textContent,
     metrics:{scrollWidth:Math.max(target.scrollWidth,target.clientWidth+Math.max(0,slot.scrollWidth-slot.clientWidth)),clientWidth:target.clientWidth,scrollHeight:Math.max(target.scrollHeight,target.clientHeight+Math.max(0,slot.scrollHeight-slot.clientHeight)),clientHeight:target.clientHeight}};
   });
   const overflow=core.detectSurfaceOverflow(m.metrics);
   results.push({profile,sourceWidth:width,overflow,...m});console.log(JSON.stringify({stage:'measured',...results.at(-1)}));
   assert.ok(m.width>=m.slot-4&&m.width<=m.slot+1,JSON.stringify(m));
   assert.ok(Math.abs(m.height/m.width-height/width)<.001);
   assert.equal(m.innerWidth,String(width));assert.equal(m.innerHeight,String(height));assert.equal(m.path,`M0 180 L${width} 20`);
   assert.ok(m.metadata.includes('Исследуемый признак'));assert.ok(m.legend.includes('Fixed-origin прогноз'));assert.equal(JSON.stringify(p),before);
   // A narrow source can legitimately be too tall for the compact figure after
   // uniform scaling. Never crop or shrink it to defeat the overflow guard.
   if(profile==='a4-portrait')assert.equal(overflow,false,'portrait OOF must fit');
   if(!overflow){const png=core.injectPngPhys(await page.locator('[data-testid="print-page-surface"]').screenshot(),300);const info=core.parsePngChunks(png);assert.equal(info.physPpuX,11811);assert.ok(info.idatBytes>0);
    const out=process.env.MODELING_PNG_OUT;if(out){fs.mkdirSync(out,{recursive:true});fs.writeFileSync(path.join(out,profile+'-'+width+'.png'),png);}}
  }
  const tall=JSON.parse(fs.readFileSync(root+'/tests/fixtures/modeling_png/oof.json','utf8'));
  tall.sections[0].height_px=10000;
  await page.setContent(core.buildPrintHtml(tall,1,1));
  const metrics=await page.evaluate(()=>{const slot=document.querySelector('[data-testid="print-page-content"]');return {clientWidth:slot.clientWidth,scrollWidth:slot.scrollWidth,clientHeight:slot.clientHeight,scrollHeight:slot.scrollHeight};});
  assert.equal(core.detectSurfaceOverflow(metrics),true,'indivisible scientific overflow must be rejected');assert.deepEqual(requests,[]);
  console.log(JSON.stringify({passed:true,scope:'host Chromium; not VM certification',cases:results,negative_control:'indivisible height rejected',network_requests:requests.length}));
 }finally{await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});

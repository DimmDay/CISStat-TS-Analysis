/* HTTP-produced Python wires -> compiled TS validators/SSR. No browser claim. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../..'),dist=root+'/apps/print-renderer/dist/';
const core=require(dist+'apps/print-renderer/src/rendererCore.js');
const {validateVisualPrintSnapshot}=require(dist+'packages/ui/print/printSchema.js');
const {buildTableViewModel}=require(dist+'packages/ui/lib/scientificPresenters.js');
const {JSDOM}=require(root+'/node_modules/jsdom');
const files=fs.readdirSync(process.argv[2]).filter(n=>n.startsWith('forecasting.')&&n.endsWith('.json'));assert.equal(files.length,21);
let negatives=0;
for(const name of files){
 const p=JSON.parse(fs.readFileSync(path.join(process.argv[2],name),'utf8')),before=JSON.stringify(p);
 assert.deepEqual(validateVisualPrintSnapshot(p.snapshot),[],name+' TS snapshot schema');
 assert.deepEqual(core.validateRenderPayload(p).violations,[],name+' renderer schema');
 const html=core.buildPrintHtml(p,1,1);assert.ok(html.includes('CISStat DataTime Lab'));
 assert.ok(!/<script\b/i.test(html));assert.equal(html,core.buildPrintHtml(p,1,1));
 if(p.snapshot.view_id==='forecasting.forecast.sensitivity'){
  const doc=new JSDOM(html).window.document,source=p.sections[0].shared_table,vm=buildTableViewModel(source,source.rows);
  assert.ok(vm.ok);assert.ok(doc.querySelector('[data-testid="modeling-report-table"]'));
  for(let i=0;i<source.rows.length;i++)for(let c=0;c<source.columns.length;c++){
   const id=source.columns[c].id,text=[...doc.querySelectorAll(`[data-report-row="${i}"] [data-report-cell="${id}"]:not([data-repeat="true"])`)].map(e=>e.textContent).join('');
   assert.equal(text,vm.vm.rows[i][c].isNa?'НД':vm.vm.rows[i][c].text,name+': complete cell '+i+':'+id);
  }
  assert.ok(html.includes('усечён'));assert.ok(html.includes('Конечный прогноз'));
  for(const mutate of [bad=>bad.snapshot.view_id='forecasting.accuracy.metrics',bad=>bad.snapshot.display.sections[0].shared_table.columns.pop(),bad=>bad.snapshot.display.presentation_version='pgv.forecast_report/unknown']){
   const bad=JSON.parse(before);mutate(bad);
   assert.ok(validateVisualPrintSnapshot(bad.snapshot).length,name+' invalid report rejected by TS schema');
   assert.ok(core.validateRenderPayload(bad).violations.length,name+' invalid report rejected by renderer');negatives++;
  }
 }
 assert.equal(JSON.stringify(p),before);console.log('PASS',name);
}
console.log(JSON.stringify({passed:true,http_ssr_cases:files.length,negative_controls:negatives,native_png:false}));

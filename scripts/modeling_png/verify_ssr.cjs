const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const core=require('../../apps/print-renderer/dist/apps/print-renderer/src/rendererCore.js');
const files=fs.readdirSync(process.argv[2]).filter(n=>n.endsWith('.json'));assert.equal(files.length,11);
let controls=0;
for(const name of files){
 const wire=JSON.parse(fs.readFileSync(path.join(process.argv[2],name),'utf8'));
 assert.deepEqual(core.validateRenderPayload(wire).violations,[],name);
 const html=core.buildPrintHtml(wire,1,1);assert.ok(html.includes('CISStat DataTime Lab'),name);assert.ok(!html.includes('NaN'),name);
 if(name.includes('backtest.'))assert.ok(html.includes('frozen-svg-print-width'),name);
 const bad=JSON.parse(JSON.stringify(wire));bad.sections[0].section_id+='-different';
 assert.ok(core.validateRenderPayload(bad).violations.length,name+' mismatched content');controls++;
 if(wire.snapshot.display.presentation_version){
  const invalid=JSON.parse(JSON.stringify(wire));invalid.snapshot.display.presentation_version='pgv.modeling_scene/unknown';assert.ok(core.validateRenderPayload(invalid).violations.length,name+' unknown version');controls++;
 }
 console.log('PASS',name);
}
console.log(JSON.stringify({passed:true,http_ssr_scenes:files.length,negative_controls:controls,native_png:false}));

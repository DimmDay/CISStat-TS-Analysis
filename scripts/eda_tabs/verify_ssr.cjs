const fs=require('node:fs'),assert=require('node:assert/strict');
const {validateRenderPayload,buildPrintHtml}=require('../../apps/print-renderer/dist/apps/print-renderer/src/rendererCore.js');
const inputs=JSON.parse(fs.readFileSync(0,'utf8')),clone=x=>JSON.parse(JSON.stringify(x));
assert.equal(inputs.length,43);let controls=0;
function rejected(wire,label){assert.ok(validateRenderPayload(wire).violations.length,label);controls++;}
for(const {name,wire} of inputs){
 const valid=validateRenderPayload(wire);assert.deepEqual(valid.violations,[],name);
 const html=buildPrintHtml(valid.payload,1,1);
 assert.ok(html.includes('CISStat DataTime Lab'),name);assert.ok(!html.includes('NaN'),name);
 assert.ok(!html.includes('screen_svg'),name);
 for(const section of wire.sections){
  if(section.shared_chart){
   assert.ok(/<svg[^>]*width="[1-9]\d{2,}(?:\.\d+)?"[^>]*height="[1-9]\d{2,}(?:\.\d+)?"/.test(html)||html.includes('eda-empty'),name+' physical geometry');
   const empty=clone(wire),model=empty.sections[0].shared_chart.data;
   if(model.points)model.points=[];else model.folds=[];
   empty.snapshot.display.sections[0].shared_chart.data=model;
   assert.deepEqual(validateRenderPayload(empty).violations,[],name+' empty');
   assert.ok(buildPrintHtml(empty,1,1).includes(model.empty_reason),name+' empty reason');
   const bad=clone(wire),d=bad.sections[0].shared_chart.data;
   if(Array.isArray(d.points)){if(!d.points.length)d.points.push({x:d.x_kind==='category'?'invalid':0,...Object.fromEntries(d.series.map(s=>[s.key,null]))});d.points[0][d.series[0].key]='not-a-number';}else if(d.folds.length)d.folds[0].train_end=d.n_observations+10;else d.n_observations='invalid';
   bad.snapshot.display.sections[0].shared_chart.data=d;rejected(bad,name+' invalid number/interval');
  } else if(section.shared_heatmap){
   if(section.shared_heatmap.annotations){
    const annotated=clone(wire);annotated.sections[0].shared_heatmap.annotations[0][0]=null;annotated.snapshot.display.sections[0].shared_heatmap=annotated.sections[0].shared_heatmap;
    assert.deepEqual(validateRenderPayload(annotated).violations,[],name+' null annotation');
    assert.ok((buildPrintHtml(annotated,1,1).match(/>NA<\/text>/g)||[]).length>(html.match(/>NA<\/text>/g)||[]).length,name+' NA annotation must not fall back to color value');controls++;
   }
   const bad=clone(wire);bad.sections[0].shared_heatmap.matrix.values[0]=[];bad.snapshot.display.sections[0].shared_heatmap=bad.sections[0].shared_heatmap;rejected(bad,name+' broken matrix');
  } else if(section.shared_table){
   const bad=clone(wire);bad.sections[0].shared_table.rows=[{__wrong_header:'lost data'}];bad.snapshot.display.sections[0].shared_table=bad.sections[0].shared_table;rejected(bad,name+' broken table');
  }
 }
 const version=clone(wire);version.snapshot.display.presentation_version='pgv.eda_scene/unknown';rejected(version,name+' unknown version');
 const composition=clone(wire);const added=clone(composition.sections[0]),meta=clone(composition.snapshot.display.sections[0]);added.section_id+='-extra';added.spec.section_id=added.section_id;meta.section_id=added.section_id;composition.sections.push(added);composition.snapshot.display.sections.push(meta);rejected(composition,name+' extra panel');
 const chart=wire.sections[0].shared_chart;
 if(chart?.data?.series?.length>1){const lost=clone(wire);lost.sections[0].shared_chart.data.series.pop();lost.snapshot.display.sections[0].shared_chart=lost.sections[0].shared_chart;rejected(lost,name+' missing companion series');}
 console.log('PASS',name,'sections='+wire.sections.length,'html_bytes='+Buffer.byteLength(html));
}
console.log(JSON.stringify({version:'eda-tabs-certification/1',http_ssr_tabs:inputs.length,negative_controls:controls,native_png:false}));

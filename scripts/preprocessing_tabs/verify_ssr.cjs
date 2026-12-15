const fs=require('fs');
const assert=require('node:assert/strict');
const {validateRenderPayload,buildPrintHtml}=require('../../apps/print-renderer/dist/apps/print-renderer/src/rendererCore.js');
const inputs=JSON.parse(fs.readFileSync(0,'utf8'));
const clone=x=>JSON.parse(JSON.stringify(x));
assert.equal(inputs.length,46);
let negatives=0;
for(const {name,wire} of inputs){
  const checked=validateRenderPayload(wire);assert.deepEqual(checked.violations,[],name);
  const html=buildPrintHtml(checked.payload,1,1);
  assert.ok(html.includes('CISStat DataTime Lab'),name);
  assert.ok(!html.includes('NaN'),name);
  assert.ok(!html.includes('screen_svg'),name);
  for(const section of wire.sections){
    const model=section.shared_chart?.data;
    if(model?.points.length){
      assert.ok(html.includes('preprocessing-print-chart'),name);
      assert.ok(/<svg[^>]*width="[1-9]\d{2,}(?:\.\d+)?"[^>]*height="[1-9]\d{2,}(?:\.\d+)?"/.test(html),name+' physical geometry');
    }
  }
  const empty=clone(wire);
  for(let i=0;i<empty.sections.length;i++){
    const section=empty.sections[i],snapshotSection=empty.snapshot.display.sections[i];
    if(section.shared_chart){
      section.shared_chart.data.points=[];snapshotSection.shared_chart.data.points=[];
      assert.deepEqual(validateRenderPayload(empty).violations,[],name+' empty');
      assert.ok(buildPrintHtml(empty,1,1).includes(section.shared_chart.data.empty_reason));
      break;
    }
  }
  const corrupt=clone(wire);
  corrupt.snapshot.display.presentation_version='pgv.preprocessing_scene/unknown';
  assert.ok(validateRenderPayload(corrupt).violations.length,name+' unknown version');negatives++;
  if(wire.sections.length===2){
    const lost=clone(wire);lost.sections.pop();lost.snapshot.display.sections.pop();
    assert.ok(validateRenderPayload(lost).violations.length,name+' missing companion panel');negatives++;
  }
  const graph=wire.sections.find(s=>s.shared_chart?.data.points.length);
  if(graph){
    const invalid=clone(wire),index=wire.sections.indexOf(graph),model=invalid.sections[index].shared_chart.data;
    model.points[0][model.series[0].key]='not-a-number';invalid.snapshot.display.sections[index].shared_chart.data=model;
    assert.ok(validateRenderPayload(invalid).violations.length,name+' corrupt numeric fact');negatives++;
  }
  console.log('PASS',name,'sections='+wire.sections.length,'html_bytes='+Buffer.byteLength(html));
}
console.log(JSON.stringify({version:'preprocessing-tabs-certification/1',http_and_ssr:inputs.length,negative_controls:negatives,native_png:false}));

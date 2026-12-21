const assert=require('node:assert/strict');
const root=require('node:path').resolve(__dirname,'../..');
const React=require(root+'/node_modules/react'),{renderToStaticMarkup}=require(root+'/node_modules/react-dom/server');
const {SharedPrintSection,validateSharedSection}=require(root+'/apps/print-renderer/dist/packages/ui/print/sharedPrintPresenter');
const {PRINT_TYPE_SCALE}=require(root+'/apps/print-renderer/dist/packages/ui/print/printTheme');
const data={history:{labels:['a','b'],values:[-2,0]},points:[{date:'c',value:1,ci_lower:0,ci_upper:2,is_anomalous:true}],horizon:1,model_name:'Fixture',ci_method:'analytic',alpha_effective:.05};
for(const [profileId,pageHeight,width] of [['figure-landscape',1500,2116],['a4-portrait',3508,2196],['a4-landscape',2480,3224]]){
 const section={kind:'recharts_svg',shared_chart:{kind:'forecast/1',data}};const before=JSON.stringify(section);
 assert.equal(validateSharedSection(section),null);
 const args={section,width,layout:{pageHeight,single:true,profileId}};
 const html=renderToStaticMarkup(React.createElement(SharedPrintSection,args));
 assert.ok(html.includes('width="'+width+'"'));assert.ok(html.includes('recharts-line-curve'));assert.ok(html.includes('recharts-area'));
 assert.ok(html.includes('font-size:'+PRINT_TYPE_SCALE.small+'px'));assert.ok(html.includes('Fixture'));
 assert.equal(html,renderToStaticMarkup(React.createElement(SharedPrintSection,args)));
 assert.equal(JSON.stringify(section),before);
 console.log(JSON.stringify({profileId,passed:true,oldSvgHeight:468*width/926,newPlotHeight:profileId==='figure-landscape'?420:Math.round(pageHeight*.375)-2*PRINT_TYPE_SCALE.small*1.25,boundary:'compiled SSR, not native layout'}));
}
for(const damaged of [{...data,history:{labels:['a'],values:[]}},{...data,points:[{date:'c',value:Infinity}]}])assert.notEqual(validateSharedSection({kind:'recharts_svg',shared_chart:{kind:'forecast/1',data:damaged}}),null);
console.log('PASS 3 profiles, deterministic SSR, immutable source, 2 negative controls');

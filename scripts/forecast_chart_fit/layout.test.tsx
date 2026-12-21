import {test,expect} from "@jest/globals";
import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {SharedPrintSection,validateSharedSection} from '../../packages/ui/print/sharedPrintPresenter';
import {PRINT_TYPE_SCALE} from '../../packages/ui/print/printTheme';
const data={history:{labels:['a','b'],values:[-2,0]},points:[{date:'c',value:1,ci_lower:0,ci_upper:2,is_anomalous:true}],horizon:1,model_name:'Fixture',ci_method:'analytic',alpha_effective:0.05};
test.each(['a4-portrait','a4-landscape','figure-landscape'])('forecast print reflows %s from frozen facts at fixed font size',profileId=>{
 const section={kind:'recharts_svg',shared_chart:{kind:'forecast/1',data}};const before=JSON.stringify(section);
 expect(validateSharedSection(section)).toBeNull();
 const html=renderToStaticMarkup(<SharedPrintSection section={section} width={2100} layout={{pageHeight:1500,single:true,profileId}}/>);
 expect(html).toContain('width="2100"');expect(html).toContain(`height="${profileId==="figure-landscape"?420:Math.round(1500*.375)-2*PRINT_TYPE_SCALE.small*1.25}"`);
 expect(html).toContain('recharts-line-curve');expect(html).toContain('recharts-area');expect(html).toContain('Fixture');
 expect(html).toContain(`font-size:${PRINT_TYPE_SCALE.small}px`);expect(html).not.toContain('ResponsiveContainer');
 expect(JSON.stringify(section)).toBe(before);
});
test('forecast print rejects malformed frozen history and nonfinite points',()=>{
 for(const damaged of [{...data,history:{labels:['a'],values:[]}},{...data,points:[{date:'c',value:Infinity}]}])
 expect(validateSharedSection({kind:'recharts_svg',shared_chart:{kind:'forecast/1',data:damaged}})).not.toBeNull();
});

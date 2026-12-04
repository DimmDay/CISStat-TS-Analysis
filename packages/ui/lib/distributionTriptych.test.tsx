import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {validateSharedSection,SharedPrintSection} from '../print/sharedPrintPresenter';

const data={column:'value',non_null_count:4,min:1,max:4,scatter:[{x:0,y:1},{x:1,y:2},{x:2,y:3},{x:3,y:4}],scatter_sampled:false,scatter_sampling_method:null,scatter_original_count:4,histogram:[{x0:1,x1:2.5,count:2},{x0:2.5,x1:4,count:2}],kde:[{x:1,y:.1},{x:2,y:.2},{x:4,y:.1}],units:{value:'млн руб.',reason:null},kde_method:'gaussian_kde',kde_bandwidth:.75,kde_bandwidth_rule:'scott',kde_not_applicable_reason:null};
function section(){return {section_id:'main',kind:'recharts_svg',shared_chart:{kind:'distribution-triptych/1',data:JSON.parse(JSON.stringify(data))}};}

test('three real fixed-size charts preserve scatter, histogram and KDE in one A4 block',()=>{
 const s=section();expect(validateSharedSection(s)).toBeNull();
 const html=renderToStaticMarkup(<SharedPrintSection section={s} width={2196} layout={{single:true,pageHeight:3508,profileId:'a4-portrait'}}/>);
 expect((html.match(/class="recharts-surface"/g)||[]).length).toBe(3);
 for(const label of ['Точечный график','Гистограмма','KDE (плотность)','млн руб.','Число наблюдений','Позиция в очищенном ряде'])expect(html).toContain(label);
 expect(html).toContain('height:1316px');expect(html).toContain('width:2196px');
 expect(html).not.toContain('recharts-responsive-container');
});
test('KDE not applicable stays an explicit third panel, without fabricated curve',()=>{
 const s=section();s.shared_chart.data.kde=null;s.shared_chart.data.kde_not_applicable_reason='Константный столбец';
 expect(validateSharedSection(s)).toBeNull();
 const html=renderToStaticMarkup(<SharedPrintSection section={s} width={2196} layout={{single:true,pageHeight:3508,profileId:'a4-portrait'}}/>);
 expect(html).toContain('Константный столбец');expect((html.match(/class="recharts-surface"/g)||[]).length).toBe(2);
});
test.each(['scatter','histogram','kde','units'])('malformed frozen %s rejected before SSR',(key)=>{
 const s=section();s.shared_chart.data[key]=key==='units'?{value:'кг',reason:'unknown'}:[{x:NaN,y:1}];
 expect(validateSharedSection(s)).not.toBeNull();
});
test('negative density and inconsistent histogram population rejected',()=>{
 const s=section();s.shared_chart.data.kde[0].y=-1;expect(validateSharedSection(s)).not.toBeNull();
 const t=section();t.shared_chart.data.histogram[0].count=99;expect(validateSharedSection(t)).not.toBeNull();
});

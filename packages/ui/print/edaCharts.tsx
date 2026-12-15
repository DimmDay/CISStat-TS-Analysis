/** EDA-only frozen plot models. Display geometry, never estimators or network calls. */
import React from 'react';
import {PRINT_TYPE_SCALE} from './printTheme';
const finite=(v:unknown):v is number=>typeof v==='number'&&Number.isFinite(v);
const text=(v:unknown):v is string=>typeof v==='string'&&v.length>0;
const unit=(u:any)=>!!u&&((text(u.value)&&u.reason==null)||(u.value==null&&text(u.reason)));
export function validateEdaChart(source:any):string|null {
 const d=source?.data;
 if(source?.kind==='eda-intervals/1'){
  if(!d||!Array.isArray(d.folds)||!Number.isInteger(d.n_observations)||d.n_observations<0||!text(d.empty_reason))return 'invalid EDA folds';
  const ids=new Set();
  for(const f of d.folds){
   if(!f||!Number.isInteger(f.fold)||f.fold<1||ids.has(f.fold))return 'invalid fold identity';ids.add(f.fold);
   for(const stage of ['train','test']){
    const start=f[stage+'_start'],end=f[stage+'_end'],size=f[stage+'_size'];
    if(!Number.isInteger(start)||!Number.isInteger(end)||start<0||end<start||end>=d.n_observations||size!==end-start+1)return 'invalid fold interval';
   }
   if(f.train_end>=f.test_start||!Number.isInteger(f.gap_size)||f.gap_size<0)return 'overlapping fold intervals';
   if(f.gap_size===0 ? f.gap_start!=null||f.gap_end!=null : f.gap_start!==f.train_end+1||f.gap_end!==f.test_start-1||f.gap_size!==f.gap_end-f.gap_start+1)return 'invalid gap interval';
  }
  return null;
 }
 if(source?.kind!=='eda-cartesian/1'||!d||!['number','category','time'].includes(d.x_kind)||!unit(d.x_units)||!text(d.x_label)||!text(d.y_label)||!text(d.empty_reason)||!Array.isArray(d.points)||!Array.isArray(d.series)||!d.series.length||typeof d.horizontal!=='boolean'||typeof d.stacked!=='boolean')return 'invalid EDA chart';
 const keys=d.series.map((s:any)=>s?.key);
 if(new Set(keys).size!==keys.length||keys.some((k:any)=>!text(k)||k==='x'))return 'invalid EDA series IDs';
 if(d.series.some((s:any)=>!text(s.label)||!['line','bar','scatter','step'].includes(s.mark)||!/^#[0-9a-f]{6}$/i.test(s.color)||!unit(s.units)))return 'invalid EDA series';
 if(d.points.some((p:any)=>!p||(d.x_kind==='category'?!text(p.x):!finite(p.x))||keys.some((k:string)=>p[k]!==null&&!finite(p[k]))||((p.x0!=null||p.x1!=null)&&(!finite(p.x0)||!finite(p.x1)||p.x0>=p.x1))))return 'invalid EDA points';
 if(d.domain!=null&&(!Array.isArray(d.domain)||d.domain.length!==2||!finite(d.domain[0])||!finite(d.domain[1])||d.domain[0]>=d.domain[1]))return 'invalid EDA domain';
 if(!Array.isArray(d.references)||d.references.some((r:any)=>!r||!['x','y'].includes(r.axis)||!finite(r.value)||!text(r.label)))return 'invalid EDA reference';
 if(d.horizontal&&(d.x_kind!=='category'||d.series.some((s:any)=>s.mark!=='bar')))return 'invalid horizontal EDA chart';
 if(d.stacked&&(!d.horizontal||d.points.some((p:any)=>keys.some((k:string)=>p[k]!==null&&p[k]<0))))return 'invalid stacked EDA chart';
 return null;
}
export function validateEdaMatrix(model:any):string|null {
 if(model.render_as!=='eda-matrix/1')return 'unknown EDA matrix';
 const m=model.matrix,a=model.annotations;
 if(a!=null&&(!Array.isArray(a)||a.length!==m.row_ids.length||a.some((r:any)=>!Array.isArray(r)||r.length!==m.column_ids.length||r.some((v:any)=>v!==null&&!finite(v)))))return 'invalid EDA matrix annotations';
 if(model.legend!=null&&!text(model.legend))return 'invalid EDA matrix legend';
 return null;
}
const fmt=(n:number)=>Math.abs(n)>=1e5||Math.abs(n)>0&&Math.abs(n)<.001?n.toExponential(2):Number(n.toPrecision(4)).toLocaleString('ru-RU');
const units=(u:any)=>u.value||({dimensionless:'безразмерная величина',unknown:'единица не задана'} as any)[u.reason]||u.reason;
function range(values:number[],zero=false):[number,number]{
 let lo=values.length?Math.min(...values):0,hi=values.length?Math.max(...values):1;
 if(zero){lo=Math.min(0,lo);hi=Math.max(0,hi);}
 if(lo===hi){const delta=Math.abs(lo)*.05||1;lo-=delta;hi+=delta;}
 return [lo,hi];
}
function wrap(s:string,n:number){return s.match(new RegExp(`.{1,${Math.max(1,n)}}`,'g'))||[''];}
const fractions=[0,.25,.5,.75,1];
const dash=(i:number)=>i?'12 6':undefined;
export function EdaPlot({source,width,pageHeight}:{source:any;width:number;pageHeight:number}){
 const error=validateEdaChart(source);if(error)throw new Error(error);
 const d=source.data;
 if(source.kind==='eda-intervals/1')return <FoldPlot data={d} width={width} height={Math.round(pageHeight*.375)}/>;
 const font=PRINT_TYPE_SCALE.small;
 if(!d.points.length)return <p data-testid="eda-empty">{d.empty_reason}</p>;
 const height=Math.max(Math.round(pageHeight*.375),d.horizontal?d.points.length*(font*1.4):0);
 const left=font*(d.horizontal?13:5),right=font*3,top=font,bottom=font*3.5,w=width-left-right,h=height-top-bottom;
 const categories=[...new Set<string>(d.points.map((p:any)=>String(p.x)))];
 const numeric=d.points.flatMap((p:any)=>d.series.map((s:any)=>p[s.key]).filter(finite));
 if(d.stacked)numeric.push(...d.points.map((p:any)=>d.series.reduce((v:number,s:any)=>v+(p[s.key]??0),0)));
 const yd=range([...numeric,...(d.domain||[]),...d.references.filter((r:any)=>r.axis==='y').map((r:any)=>r.value)],d.series.some((s:any)=>s.mark==='bar'));
 const xd=range([...d.points.flatMap((p:any)=>[p.x0??p.x,p.x1??p.x].filter(finite)),...d.references.filter((r:any)=>r.axis==='x').map((r:any)=>r.value)]);
 const X=(x:any)=>d.x_kind==='category'?left+(categories.indexOf(String(x))+.5)*w/categories.length:left+(x-xd[0])*w/(xd[1]-xd[0]);
 const Y=(v:number)=>top+h-(v-yd[0])*h/(yd[1]-yd[0]);
 const H=(v:number)=>left+(v-yd[0])*w/(yd[1]-yd[0]);
 const linePath=(s:any)=>{let move=true,previous:number|null=null;return d.points.map((p:any)=>{
  const value=p[s.key];if(value===null){move=true;previous=null;return '';}
  const x=X(p.x),y=Y(value);const step=s.mark==='step'&&!move&&previous!==null?`L${x},${previous} `:'';
  const command=`${move?'M':'L'}${x},${y}`;move=false;previous=y;return step+command;
 }).join(' ');};
 return <div data-testid="eda-print-chart" style={{fontSize:font}}>
  <p>{d.y_label}: {units(d.series[0].units)}</p>
  <svg xmlns="http://www.w3.org/2000/svg" width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${d.x_label}; ${d.y_label}`} style={{display:'block',fontSize:font}}>
   {d.horizontal?<>
    {fractions.map(t=><g key={t}><line x1={left+t*w} x2={left+t*w} y1={top} y2={top+h} stroke="#dddddd"/><text x={left+t*w} y={top+h+font*1.3} textAnchor="middle">{fmt(yd[0]+t*(yd[1]-yd[0]))}</text></g>)}
    {d.points.map((p:any,i:number)=>{const center=top+(i+.5)*h/d.points.length,rh=h/d.points.length*.72,labels=wrap(String(p.x),23);let accumulated=0;
     return <g key={i}><text x={left-12} y={center-(labels.length-1)*font*.55+font*.3} textAnchor="end">{labels.map((v:string,j:number)=><tspan key={j} x={left-12} dy={j?font*1.1:0}>{v}</tspan>)}</text>{d.series.map((s:any,j:number)=>{
      const v=p[s.key];if(v===null)return <text key={s.key} x={left+12} y={center}>NA ({s.label})</text>;
      const start=d.stacked?accumulated:0,end=start+v;if(d.stacked)accumulated=end;
      const bh=d.stacked?rh:rh/d.series.length;
      return <rect key={s.key} x={Math.min(H(start),H(end))} width={Math.max(.5,Math.abs(H(end)-H(start)))} y={center-rh/2+(d.stacked?0:j*bh)} height={Math.max(1,bh-2)} fill={s.color} stroke="#ffffff"><title>{`${p.x}; ${s.label}: ${fmt(v)}`}</title></rect>;
     })}</g>;
    })}
    <line x1={H(0)} x2={H(0)} y1={top} y2={top+h} stroke="#525252"/>
    {d.references.filter((r:any)=>r.axis==='y').map((r:any,i:number)=><g key={i}><line x1={H(r.value)} x2={H(r.value)} y1={top} y2={top+h} stroke="#a3324a" strokeDasharray="12 6" strokeWidth={3}/><text x={H(r.value)} y={top+font*(i+1)} textAnchor="middle">{r.label}: {fmt(r.value)}</text></g>)}
    <text x={left+w/2} y={height-font*.4} textAnchor="middle">{d.y_label}</text>
   </>:<>
    {fractions.map(t=><g key={t}><line x1={left} x2={left+w} y1={top+t*h} y2={top+t*h} stroke="#dddddd"/><text x={left-12} y={top+t*h+font*.3} textAnchor="end">{fmt(yd[1]-t*(yd[1]-yd[0]))}</text></g>)}
    <line x1={left} x2={left} y1={top} y2={top+h} stroke="#525252"/><line x1={left} x2={left+w} y1={top+h} y2={top+h} stroke="#525252"/>
    {d.x_kind==='category'?categories.filter((_,i)=>i%Math.max(1,Math.ceil(categories.length/8))===0).map(c=><text key={c} x={X(c)} y={top+h+font*1.3} textAnchor="middle">{c}</text>):fractions.map(t=>{const x=xd[0]+t*(xd[1]-xd[0]);return <text key={t} x={X(x)} y={top+h+font*1.3} textAnchor="middle">{d.x_kind==='time'?new Date(x).toISOString().slice(0,10):fmt(x)}</text>;})}
    <text x={left+w/2} y={height-font*.4} textAnchor="middle">{d.x_label}</text>
    {d.references.map((r:any,i:number)=>{const vertical=r.axis==='x',v=vertical?X(r.value):Y(r.value);return <g key={i}><line x1={vertical?v:left} x2={vertical?v:left+w} y1={vertical?top:v} y2={vertical?top+h:v} stroke="#a3324a" strokeDasharray="12 6" strokeWidth={3}/><text x={vertical?v+8:left+8} y={vertical?top+font*(i+1):v-8}>{r.label}: {fmt(r.value)}</text></g>;})}
    {d.series.map((s:any,j:number)=>s.mark==='line'||s.mark==='step'?<path key={s.key} d={linePath(s)} fill="none" stroke={s.color} strokeWidth={4} strokeDasharray={dash(j)}/>:<g key={s.key} fill={s.color}>{d.points.map((p:any,i:number)=>{
     if(p[s.key]===null)return null;
     if(s.mark==='scatter')return <circle key={i} cx={X(p.x)} cy={Y(p[s.key])} r={6}/>;
     const count=d.series.filter((v:any)=>v.mark==='bar').length,index=d.series.slice(0,j).filter((v:any)=>v.mark==='bar').length;
     const bw=(finite(p.x0)&&finite(p.x1)?Math.abs(X(p.x1)-X(p.x0)):w/Math.max(d.points.length,1))*.8/count;
     return <rect key={i} x={X(p.x)-bw*count/2+bw*index} y={Math.min(Y(0),Y(p[s.key]))} width={Math.max(1,bw-1)} height={Math.max(.5,Math.abs(Y(0)-Y(p[s.key])))}/>;
    })}</g>)}
   </>}
  </svg>
  <div style={{display:'flex',flexWrap:'wrap',gap:'8px 24px'}}>{d.series.map((s:any,i:number)=><span key={s.key}><span aria-hidden="true" style={{display:'inline-block',width:48,borderTop:`4px ${i?'dashed':'solid'} ${s.color}`,marginRight:10}}/>{s.label}</span>)}</div>
 </div>;
}
function FoldPlot({data:d,width,height}:{data:any;width:number;height:number}){
 const font=PRINT_TYPE_SCALE.small,left=font*4,right=font*2,top=font,bottom=font*3,w=width-left-right,h=height-top-bottom;
 if(!d.folds.length)return <p data-testid="eda-empty">{d.empty_reason}</p>;
 const color:any={train:'#176b92',gap:'#cf9b2b',test:'#497d34'},X=(v:number)=>left+v*w/d.n_observations;
 return <div data-testid="eda-print-folds" style={{fontSize:font}}><svg xmlns="http://www.w3.org/2000/svg" width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Train/gap/test по folds" style={{fontSize:font}}>
  {fractions.map(t=><g key={t}><line x1={left+t*w} x2={left+t*w} y1={top} y2={top+h} stroke="#dddddd"/><text x={left+t*w} y={top+h+font*1.3} textAnchor="middle">{Math.round(t*d.n_observations)}</text></g>)}
  {d.folds.map((f:any,i:number)=>{const y=top+(i+.5)*h/d.folds.length,bh=Math.min(70,h/d.folds.length*.65);return <g key={f.fold}><text x={left-12} y={y+font*.3} textAnchor="end">Fold {f.fold}</text>{['train','gap','test'].map(stage=>f[stage+'_size']?<rect key={stage} x={X(f[stage+'_start'])} y={y-bh/2} width={X(f[stage+'_end']+1)-X(f[stage+'_start'])} height={bh} fill={color[stage]}><title>{`${stage}: ${f[stage+'_start']}–${f[stage+'_end']}; N=${f[stage+'_size']}`}</title></rect>:null)}</g>;})}
  <text x={left+w/2} y={height-font*.3} textAnchor="middle">Наблюдение (порядковый номер)</text>
 </svg><p><span style={{color:color.train}}>■ Train</span> · <span style={{color:color.gap}}>■ Gap</span> · <span style={{color:color.test}}>■ Test</span>. Границы интервалов включительны; расчёт по полному сохранённому плану.</p></div>;
}
export function EdaMatrix({model,width,pageHeight}:{model:any;width:number;pageHeight:number}){
 const m=model.matrix,d=model.descriptor,font=PRINT_TYPE_SCALE.small;
 const left=width*.27,right=font,top=font,w=width-left-right,cw=w/m.column_ids.length;
 const colLines=m.column_ids.map((s:string)=>wrap(s,Math.floor(cw/(font*.6))));
 const bottom=font*(Math.max(...colLines.map((s:string[])=>s.length))+2.5),height=Math.max(pageHeight*.375,m.row_ids.length*font*1.7+bottom),h=height-top-bottom,rh=h/m.row_ids.length;
 const color=(v:number|null)=>{if(v===null)return '#ededed';const x=Math.max(d.domain[0],Math.min(d.domain[1],v));return d.domain[0]<0?(x<0?`rgb(255,${Math.round(255+x*130)},${Math.round(255+x*180)})`:`rgb(${Math.round(255-x*190)},${Math.round(255-x*120)},255)`):`rgb(${Math.round(245-x*180)},${Math.round(249-x*100)},${Math.round(255-x*30)})`;};
 return <div data-testid="eda-print-matrix" style={{fontSize:font}}><svg xmlns="http://www.w3.org/2000/svg" width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Матрица EDA" style={{fontSize:font}}>
  {m.row_ids.map((r:string,i:number)=><g key={r}><text x={left-12} y={top+(i+.5)*rh+font*.3} textAnchor="end">{r}</text>{m.column_ids.map((c:string,j:number)=>{const value=model.annotations?model.annotations[i][j]:m.values[i][j];return <g key={c}><rect x={left+j*cw} y={top+i*rh} width={cw} height={rh} fill={color(m.values[i][j])} stroke="#ffffff"/><text x={left+(j+.5)*cw} y={top+(i+.5)*rh+font*.3} textAnchor="middle" style={{fontSize:font}}>{value===null?'NA':fmt(value)}</text></g>;})}</g>)}
  {colLines.map((lines:string[],i:number)=><text key={i} x={left+(i+.5)*cw} y={top+h+font*1.3} textAnchor="middle">{lines.map((s:string,j:number)=><tspan key={j} x={left+(i+.5)*cw} dy={j?font*1.1:0}>{s}</tspan>)}</text>)}
 </svg><p>{model.legend||`Шкала ${d.domain[0]}…${d.domain[1]}; NA — серый. Числа и цвет соответствуют сохранённым значениям.`}</p></div>;
}

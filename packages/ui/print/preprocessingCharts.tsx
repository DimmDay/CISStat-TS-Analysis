/** Fixed physical geometry for frozen preprocessing facts. Never fetch or recompute science. */
import React from 'react';
import {PRINT_TYPE_SCALE} from './printTheme';
const finite=(v:unknown):v is number=>typeof v==='number'&&Number.isFinite(v);
const text=(v:unknown)=>typeof v==='string'&&v.length>0;
const unit=(u:any)=>!!u&&((text(u.value)&&u.reason==null)||(u.value==null&&text(u.reason)));
export function validatePreprocessingChart(d:any):string|null {
  if(!d||!['line','bar','hbar','scatter','box'].includes(d.kind)||!['number','category','time'].includes(d.x_kind)||!text(d.x_label)||!text(d.y_label)||!text(d.empty_reason)||!Array.isArray(d.points)||!Array.isArray(d.series)||!d.series.length||!Number.isInteger(d.panel_count)||d.panel_count<1||d.panel_count>2)return 'invalid preprocessing chart';
  const keys=d.series.map((s:any)=>s?.key);
  if(new Set(keys).size!==keys.length||keys.some((k:any)=>!text(k)||k==='x'))return 'invalid preprocessing series IDs';
  if(d.series.some((s:any)=>!text(s.label)||!/^#[0-9a-f]{6}$/i.test(s.color)||!['left','right'].includes(s.axis)||!unit(s.units)))return 'invalid preprocessing series';
  if(d.points.some((p:any)=>!p||(d.x_kind==='category'?!text(p.x):!finite(p.x))||keys.some((k:string)=>p[k]!==null&&!finite(p[k]))))return 'invalid preprocessing points';
  if(d.kind==='box'&&d.points.some((p:any)=>['min','q1','median','q3','max'].some(k=>!finite(p[k]))||!(p.min<=p.q1&&p.q1<=p.median&&p.median<=p.q3&&p.q3<=p.max)))return 'invalid box quantiles';
  if(!Array.isArray(d.references)||d.references.some((r:any)=>!r||!['x','y'].includes(r.axis)||!finite(r.value)||!text(r.label)))return 'invalid preprocessing references';
  return null;
}
const fmt=(n:number)=>Math.abs(n)>=1e5||Math.abs(n)>0&&Math.abs(n)<.001?n.toExponential(2):Number(n.toPrecision(4)).toLocaleString('ru-RU');
const unitLabel=(u:any)=>u.value||({dimensionless:'безразмерная величина',unknown:'единица не задана'} as any)[u.reason]||u.reason;
function domain(values:number[],zero=false):[number,number] {
  let min=values.length?Math.min(...values):0,max=values.length?Math.max(...values):1;
  if(zero){min=Math.min(0,min);max=Math.max(0,max);}
  if(min===max){const delta=Math.abs(min)*.05||1;min-=delta;max+=delta;}
  return [min,max];
}
export function PreprocessingChart({data:d,width,height}:{data:any;width:number;height:number}) {
  const error=validatePreprocessingChart(d);if(error)throw new Error(error);
  if(d.kind==='hbar')return <PreprocessingBars data={d} width={width} height={height}/>;
  const font=PRINT_TYPE_SCALE.small, left=font*4.4, right=d.series.some((s:any)=>s.axis==='right')?font*4.4:font, top=font, bottom=font*3.1;
  const w=width-left-right,h=height-top-bottom;
  const categories=[...new Set<string>(d.points.map((p:any)=>String(p.x)))];
  const xd=domain([...d.points.flatMap((p:any)=>[p.x0??p.x,p.x1??p.x].filter(finite)),...d.references.filter((r:any)=>r.axis==='x').map((r:any)=>r.value)]);
  const yDomain=(axis:string)=>domain(d.points.flatMap((p:any)=>d.kind==='box'?['min','q1','median','q3','max'].map(k=>p[k]).filter(finite):d.series.filter((s:any)=>s.axis===axis).map((s:any)=>p[s.key]).filter(finite)),d.kind==='bar');
  const baseLeft=yDomain('left'), yl=domain([...baseLeft,...d.references.filter((r:any)=>r.axis==='y').map((r:any)=>r.value)],d.kind==='bar'),yr=yDomain('right');
  const X=(x:any)=>d.x_kind==='category'?left+(categories.indexOf(String(x))+.5)*w/Math.max(1,categories.length):left+(x-xd[0])*w/(xd[1]-xd[0]);
  const Y=(v:number,axis='left')=>{const r=axis==='right'?yr:yl;return top+h-(v-r[0])*h/(r[1]-r[0]);};
  const ticks=Array.from({length:5},(_,i)=>i/4);
  const time=(v:number)=>new Date(v).toISOString().slice(0,10);
  const path=(s:any)=>{let move=true;return d.points.map((p:any)=>{if(!finite(p[s.key])){move=true;return '';}const prefix=move?'M':'L';move=false;return `${prefix}${X(p.x).toFixed(2)},${Y(p[s.key],s.axis).toFixed(2)}`;}).join(' ');};
  return <div data-testid="preprocessing-print-chart" style={{fontSize:font}}>
    <p style={{margin:'0 0 6px'}}>{d.y_label}: {unitLabel(d.series[0].units)}{d.right_label?`; правая ось — ${d.right_label}: ${unitLabel(d.series.find((s:any)=>s.axis==='right')?.units||d.series[0].units)}`:''}</p>
    {!d.points.length?<p role="status">{d.empty_reason}</p>:<svg xmlns="http://www.w3.org/2000/svg" width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${d.x_label}; ${d.y_label}`} style={{display:'block',fontSize:font,overflow:'visible'}}>
      {ticks.map(t=><g key={t}><line x1={left} x2={left+w} y1={top+t*h} y2={top+t*h} stroke="#dddddd"/><text x={left-12} y={top+t*h+font*.3} textAnchor="end">{fmt(yl[1]-t*(yl[1]-yl[0]))}</text>{d.right_label&&<text x={left+w+12} y={top+t*h+font*.3}>{fmt(yr[1]-t*(yr[1]-yr[0]))}</text>}</g>)}
      <line x1={left} x2={left} y1={top} y2={top+h} stroke="#525252"/><line x1={left} x2={left+w} y1={top+h} y2={top+h} stroke="#525252"/>
      {d.x_kind==='category'?categories.filter((_,i)=>i%Math.max(1,Math.ceil(categories.length/8))===0).map(c=><text key={c} x={X(c)} y={top+h+font*1.25} textAnchor="middle">{c}</text>):ticks.map(t=>{const v=xd[0]+t*(xd[1]-xd[0]);return <text key={t} x={X(v)} y={top+h+font*1.25} textAnchor="middle">{d.x_kind==='time'?time(v):fmt(v)}</text>;})}
      <text x={left+w/2} y={height-font*.15} textAnchor="middle">{d.x_label}</text>
      {d.references.map((r:any,i:number)=>{const vertical=r.axis==='x',v=vertical?X(r.value):Y(r.value);if(vertical?(v<left||v>left+w):(v<top||v>top+h))return null;return <g key={i}><line x1={vertical?v:left} x2={vertical?v:left+w} y1={vertical?top:v} y2={vertical?top+h:v} stroke="#a3324a" strokeDasharray="12 8" strokeWidth={3}/><text x={vertical?v+8:left+8} y={vertical?top+font*(i+1):v-8}>{r.label}: {fmt(r.value)}</text></g>;})}
      {d.kind==='box'?d.points.map((p:any,i:number)=>{const x=X(p.x),bw=Math.min(120,w/categories.length*.5);return <g key={i} stroke="#176b92" strokeWidth={3}><line x1={x} x2={x} y1={Y(p.min)} y2={Y(p.max)}/>{['min','max'].map(k=><line key={k} x1={x-bw/3} x2={x+bw/3} y1={Y(p[k])} y2={Y(p[k])}/>)}<rect x={x-bw/2} width={bw} y={Y(p.q3)} height={Math.max(1,Y(p.q1)-Y(p.q3))} fill="#deedf4"/><line x1={x-bw/2} x2={x+bw/2} y1={Y(p.median)} y2={Y(p.median)}/><text fill="#171717" stroke="none" x={x+bw/2+8} y={Y(p.median)}>N={p.count}; {fmt(p.median)}</text></g>}):d.series.map((s:any,j:number)=><g key={s.key} fill={s.color} stroke={s.color}>
        {d.kind==='line'?<path d={path(s)} fill="none" strokeWidth={3} strokeDasharray={j?'12 5':undefined}/>:d.points.map((p:any,i:number)=>{if(!finite(p[s.key]))return null;const bw=finite(p.x0)&&finite(p.x1)?Math.abs(X(p.x1)-X(p.x0))*.94:w/Math.max(d.points.length,1)/d.series.length*.8;
          return d.kind==='scatter'?<circle key={i} cx={X(p.x)} cy={Y(p[s.key],s.axis)} r={6}/>:<rect key={i} x={X(p.x)-bw*d.series.length/2+bw*j} y={Math.min(Y(0,s.axis),Y(p[s.key],s.axis))} width={Math.max(1,bw)} height={Math.max(1,Math.abs(Y(0,s.axis)-Y(p[s.key],s.axis)))}/>;})}
      </g>)}
    </svg>}
    <div style={{display:'flex',flexWrap:'wrap',gap:'8px 24px'}}>{d.series.map((s:any,i:number)=><span key={s.key}><span aria-hidden="true" style={{display:'inline-block',width:48,borderTop:`4px ${i?'dashed':'solid'} ${s.color}`,marginRight:10}}/>{s.label}</span>)}</div>
  </div>;
}
export function PreprocessingMatrix({model,width,height}:{model:any;width:number;height:number}) {
  const {matrix:m,descriptor:d}=model,font=PRINT_TYPE_SCALE.small;
  const left=font*5,top=font, w=width-left-font,h=height-top-font*3;
  const lo=d.domain[0],hi=d.domain[1];
  const color=(v:number|null)=>v==null?'#ededed':lo<0?(v<0?`rgb(${Math.round(255+v*190)},${Math.round(255+v*120)},255)`:`rgb(255,${Math.round(255-v*160)},${Math.round(255-v*180)})`):`rgb(${Math.round(245-v*210)},${Math.round(249-v*130)},${Math.round(255-v*90)})`;
  return <div style={{fontSize:font}} data-testid="preprocessing-print-matrix"><svg xmlns="http://www.w3.org/2000/svg" width={width} height={height} role="img" aria-label="Тепловая карта" viewBox={`0 0 ${width} ${height}`}>
    {m.row_ids.map((r:string,i:number)=><g key={r}>{i%Math.max(1,Math.ceil(m.row_ids.length/14))===0&&<text x={left-12} y={top+(i+.5)*h/m.row_ids.length+font*.3} textAnchor="end">{r}</text>}{m.column_ids.map((c:string,j:number)=><rect key={c} x={left+j*w/m.column_ids.length} y={top+i*h/m.row_ids.length} width={w/m.column_ids.length+.2} height={h/m.row_ids.length+.2} fill={color(m.values[i][j])} opacity={model.edge_affected?.[i]?.[j] ? .5 : 1}><title>{`${r}; ${c}: ${m.values[i][j]??'NA'}`}</title></rect>)}</g>)}
    {m.column_ids.filter((_:string,i:number)=>i%Math.max(1,Math.ceil(m.column_ids.length/6))===0).map((c:string)=><text key={c} x={left+(m.column_ids.indexOf(c)+.5)*w/m.column_ids.length} y={top+h+font*1.3} textAnchor="middle">{c}</text>)}
    <rect x={left} y={top} width={w} height={h} fill="none" stroke="#525252"/>
  </svg><p style={{margin:0}}>Шкала: {lo} — {hi}; NA — серый, данные отсутствуют. {d.units.value||'Безразмерная величина'}.</p></div>;
}

function PreprocessingBars({data:d,width,height}:{data:any;width:number;height:number}){
  const font=PRINT_TYPE_SCALE.small,left=font*12,right=font*2,top=font,bottom=font*2,w=width-left-right,h=height-top-bottom;
  if(!d.points.length)return <p>{d.empty_reason}</p>;
  return <div data-testid="preprocessing-print-chart" style={{fontSize:font}}><svg xmlns="http://www.w3.org/2000/svg" width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img" aria-label={d.series[0].label}>
    {[0,.25,.5,.75,1].map(t=><g key={t}><line x1={left+t*w} x2={left+t*w} y1={top} y2={top+h} stroke="#dddddd"/><text x={left+t*w} y={top+h+font*1.3} textAnchor="middle">{t*100}%</text></g>)}
    {d.points.map((p:any,i:number)=>{const y=top+(i+.5)*h/d.points.length,v=p[d.series[0].key];return <g key={i}><text x={left-12} y={y+font*.3} textAnchor="end">{p.x}</text>{finite(v)?<><rect x={left} y={y-h/d.points.length*.3} width={w*Math.max(0,Math.min(1,v))} height={h/d.points.length*.6} fill={d.series[0].color}/><text x={left+w*v+8} y={y+font*.3}>{fmt(v*100)}%</text></>:<text x={left+8} y={y}>NA</text>}</g>;})}
  </svg><p>{d.series[0].label}; безразмерная доля 0–1</p></div>;
}

import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {ReportTable} from './reportTable';
const unit={value:null,reason:'dimensionless'};
const input={columns:Array.from({length:13},(_,i)=>({id:'c'+i,label:'Колонка '+i,type:'unknown',units:unit,precision:null,na_reason:'нет данных'})),rows:[Object.fromEntries(Array.from({length:13},(_,i)=>['c'+i,i===2?'Ю😀\n'.repeat(200):i===3?0:i===4?null:'value '+i]))]};
test('wide report bands repeat identity and preserve every cell fragment exactly',()=>{
 const doc=new DOMParser().parseFromString(renderToStaticMarkup(<ReportTable source={input} width={2197}/>),'text/html');
 expect(doc.querySelectorAll('[data-report-band]').length).toBeGreaterThan(1);
 for(const [i,column] of input.columns.entries()){
  const cells=[...doc.querySelectorAll(`[data-report-cell="${column.id}"]`)].filter(e=>e.getAttribute('data-repeat')!=='true');
  // Identity is deliberately repeated once in each horizontal band.
  const unique=i===0?cells.filter(e=>e.closest('[data-report-band]')?.getAttribute('data-report-band')==='0'):cells;
  expect(unique.map(e=>e.textContent).join('')).toBe(input.rows[0][column.id]===null?'НД':String(input.rows[0][column.id]));
 }
 expect(doc.querySelectorAll('[data-report-part]').length).toBeGreaterThan(1);
});
test('empty reports keep headings and honest empty state',()=>{
 const html=renderToStaticMarkup(<ReportTable source={{...input,rows:[]}} width={2197}/>);
 expect(html).toContain('Нет строк в выбранном представлении');expect(html).toContain('Колонка 0');
});

test('long identity never reappears as an unsplit repeated cell',()=>{
 const model=JSON.parse(JSON.stringify(input));model.rows[0].c0='Имя'.repeat(100);model.rows[0].c2='Причина'.repeat(400);
 const doc=new DOMParser().parseFromString(renderToStaticMarkup(<ReportTable source={model} width={2197}/>),'text/html');
 for(const cell of doc.querySelectorAll('[data-repeat=true]'))expect((cell.textContent||'').length).toBeLessThan(60);
 const identity=[...doc.querySelectorAll('[data-report-band="0"] [data-report-cell="c0"]')].filter(e=>e.getAttribute('data-repeat')!=='true').map(e=>e.textContent).join('');
 expect(identity).toBe(model.rows[0].c0);
});

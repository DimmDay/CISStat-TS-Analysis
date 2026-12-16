/** Readable print-only table bands and lossless continuation rows. */
import React from 'react';
import {buildTableViewModel} from '../lib/scientificPresenters';
import {PRINT_TYPE_SCALE} from './printTheme';

export function ReportTable({source,width}:{source:any;width:number}) {
 const result=buildTableViewModel(source,source.rows);
 if(!result.ok||result.vm.ignoredCellCount)throw new Error('invalid report table');
 const vm=result.vm,identity=vm.rowIdentityIndex>=0?vm.rowIdentityIndex:0;
 const other=vm.columns.map((_,i)=>i).filter(i=>i!==identity);
 const bandSize=Math.max(1,Math.floor(width/400)-1);
 const bands=other.length?Array.from({length:Math.ceil(other.length/bandSize)},(_,i)=>[identity,...other.slice(i*bandSize,(i+1)*bandSize)]):[[identity]];
 const split=(s:string,n:number)=>{const chars=Array.from(s);return chars.length?Array.from({length:Math.ceil(chars.length/n)},(_,i)=>chars.slice(i*n,(i+1)*n).join('')):[''];};
 return <div data-testid="modeling-report-table">
  {bands.map((indices,bi)=>{
   const cellWidth=width/indices.length;
   // At most three conservative glyph lines per chunk. Page fitting remains
   // measured by Chromium and refuses any indivisible block that still cannot fit.
   const maxChars=Math.max(12,Math.floor((cellWidth-28)/PRINT_TYPE_SCALE.body)*3);
   const aliases=indices.filter(i=>vm.columns[i].label.length>55);
   const label=(i:number)=>aliases.includes(i)?`Поле ${i+1}`:vm.columns[i].label;
   return <section key={bi} data-report-band={bi}>
    <h3 style={{fontSize:'inherit',margin:'12px 0'}}>Таблица · часть {bi+1} из {bands.length}</h3>
    {aliases.map(i=><section key={i}><h4 style={{fontSize:'inherit',margin:0}}>Поле {i+1}: полное название</h4>{split(vm.columns[i].label,Math.max(24,Math.floor(width/PRINT_TYPE_SCALE.body)*3)).map((text,k)=><p key={k} style={{whiteSpace:'pre-wrap'}}>{text}</p>)}</section>)}
    <table style={{tableLayout:'fixed',width:'100%',borderCollapse:'collapse'}}>
     <thead><tr><th colSpan={indices.length}>Строки: {vm.rows.length}. Часть колонок {bi+1}/{bands.length}; продолжения сохраняют номер записи. НД — не определено в сохранённом результате.</th></tr><tr>{indices.map(i=><th key={i} scope="col" style={{whiteSpace:'pre-wrap'}}>{label(i)}{vm.columns[i].unitsText?`, ${vm.columns[i].unitsText}`:''}</th>)}</tr></thead>
     <tbody>{vm.rows.flatMap((row,ri)=>{
      const chunks=indices.map(i=>split(row[i].isNa?'НД':row[i].text,maxChars));
      const parts=Math.max(...chunks.map(c=>c.length));
      return Array.from({length:parts},(_,part)=><tr key={`${ri}:${part}`} data-report-row={ri} data-report-part={part}>
       {indices.map((i,ci)=>{
        const repeat=i===identity&&part>=chunks[ci].length;
        const text=repeat?(chunks[ci].length===1?row[i].text:`№${ri+1}`):chunks[ci][part]??'';
        const Tag=i===identity?'th':'td';
        return <Tag key={i} scope={i===identity?'row':undefined} style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere',verticalAlign:'top'}}>
         {i===identity&&(parts>1||row[i].isNa)&&<span style={{display:'block',fontWeight:400,fontSize:PRINT_TYPE_SCALE.small}}>Запись {ri+1}{part?` · продолжение ${part+1}`:''}</span>}
         <span data-na={row[i].isNa?"true":undefined} data-report-cell={vm.columns[i].id} data-repeat={repeat?'true':undefined}>{text}</span>
        </Tag>;
       })}
      </tr>);
     })}</tbody>
    </table>
    {!vm.rows.length&&<p>Нет строк в выбранном представлении.</p>}
   </section>;
  })}
  {vm.denominatorNote&&<p>Знаменатели: {vm.denominatorNote}</p>}
 </div>;
}

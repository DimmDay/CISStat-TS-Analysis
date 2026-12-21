'use client';
import {PRINT_PROFILE_CATALOG, type PrintProfileId} from '../print/printSchema';
export function PrintProfileSelect({value,onChange,disabled=false}:{value:PrintProfileId;onChange:(value:PrintProfileId)=>void;disabled?:boolean}){
 // neutral-* already follows the platform theme through CSS variables.
 // Keep figure-landscape in the wire catalog for existing frozen documents.
 return <label className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-[11px] text-neutral-600">Формат печати
  <select aria-label="Формат печати" value={value} disabled={disabled} onChange={e=>onChange(e.target.value as PrintProfileId)} className="rounded border bg-white px-1 py-0.5 text-neutral-800">
   {PRINT_PROFILE_CATALOG.filter(p=>p.id==='a4-portrait'||p.id==='a4-landscape').map(p=><option key={p.id} value={p.id}>{p.label_ru}</option>)}
  </select>
 </label>;
}

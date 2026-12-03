'use client';
import {PRINT_PROFILE_CATALOG, type PrintProfileId} from '../print/printSchema';
export function PrintProfileSelect({value,onChange,disabled=false,documentsOnly=false}:{value:PrintProfileId;onChange:(value:PrintProfileId)=>void;disabled?:boolean;documentsOnly?:boolean}){
 return <label className="inline-flex items-center gap-1 text-[11px] text-neutral-600 dark:text-neutral-300">Формат печати
  <select aria-label="Формат печати" value={value} disabled={disabled} onChange={e=>onChange(e.target.value as PrintProfileId)} className="rounded border bg-white px-1 py-0.5 text-neutral-800 dark:bg-neutral-900 dark:text-neutral-100">
   {PRINT_PROFILE_CATALOG.filter(p=>!documentsOnly||p.id!=='figure-landscape').map(p=><option key={p.id} value={p.id}>{p.label_ru}</option>)}
  </select>
 </label>;
}

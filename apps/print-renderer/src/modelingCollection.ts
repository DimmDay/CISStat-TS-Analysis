/** Modeling-only bounded collections; shared production/native assembler. */
import {createHash} from 'node:crypto';
import {pngCrc32} from './pngCrc32';
import {PageSetError,type PlannedPage} from './pageSet';
import type {RenderPagePayload} from './rendererCore';
import {resolvePrintProfile} from '../../../packages/ui/print/printSchema';

export const COLLECTION_VERSION='pgv.modeling_collection/1';
export const COLLECTION_MAX_PAGES=100;
export const PAGES_PER_VOLUME=20;
const MAX_BYTES=50*1024*1024;
const sha=(b:Buffer)=>createHash('sha256').update(b).digest('hex');
export function collectionEnabled(payload:RenderPagePayload):boolean {
 return (payload.snapshot.display as any).presentation_version==='pgv.modeling_report/1' &&
  (payload.snapshot.print as any).collection_version===COLLECTION_VERSION &&
  payload.options?.modeling_collection===COLLECTION_VERSION;
}
function refuse(message:string):never {throw new PageSetError('export_too_large',message);}

/** Fixed timestamps, allowlisted paths, bounded STORE archive. */
function archive(files:{name:string;data:Buffer}[]):Buffer {
 const chunks:Buffer[]=[],central:Buffer[]=[];let offset=0;
 if(new Set(files.map(f=>f.name)).size!==files.length)refuse('duplicate file');
 for(const file of files){
  if(!/^(volume-\d{3}(\/page-\d{3}\.png|\.pdf)|metadata\.json|manifest\.json)$/.test(file.name))refuse('unsafe path');
  const name=Buffer.from(file.name),crc=pngCrc32(file.data),local=Buffer.alloc(30),entry=Buffer.alloc(46);
  local.writeUInt32LE(0x04034b50,0);local.writeUInt16LE(20,4);local.writeUInt16LE(0x21,12);
  local.writeUInt32LE(crc,14);local.writeUInt32LE(file.data.length,18);local.writeUInt32LE(file.data.length,22);local.writeUInt16LE(name.length,26);
  entry.writeUInt32LE(0x02014b50,0);entry.writeUInt16LE(20,4);entry.writeUInt16LE(20,6);entry.writeUInt16LE(0x21,14);
  entry.writeUInt32LE(crc,16);entry.writeUInt32LE(file.data.length,20);entry.writeUInt32LE(file.data.length,24);entry.writeUInt16LE(name.length,28);entry.writeUInt32LE(offset,42);
  chunks.push(local,name,file.data);central.push(entry,name);offset+=local.length+name.length+file.data.length;
  if(offset>MAX_BYTES)refuse('collection output bytes');
 }
 const cd=Buffer.concat(central),end=Buffer.alloc(22);end.writeUInt32LE(0x06054b50,0);end.writeUInt16LE(files.length,8);end.writeUInt16LE(files.length,10);end.writeUInt32LE(cd.length,12);end.writeUInt32LE(offset,16);
 if(offset+cd.length+22>MAX_BYTES)refuse('collection output bytes');
 return Buffer.concat([...chunks,cd,end]);
}

export function buildModelingCollection(payload:RenderPagePayload,plan:{pages:PlannedPage[];unit_count:number},files:{name:string;data:Buffer}[]) {
 if(!collectionEnabled(payload))throw new Error('Modeling collection intent required');
 const count=plan.pages.length,fmt=payload.options?.output_format;
 if(count<1||count>COLLECTION_MAX_PAGES||!['png','pdf'].includes(fmt||'')||fmt==='png'&&count<=20)refuse('collection page count/format');
 const profile=resolvePrintProfile(payload.snapshot.print.profile_id)!;
 const units=plan.pages.flatMap(p=>p.unit_ids);
 if(!units.length||new Set(units).size!==plan.unit_count||units.length!==plan.unit_count||plan.pages.some(p=>!p.section_indices?.length))throw new Error('incomplete collection plan');
 const volumes=[];let cursor=0;
 for(let start=0;start<count;start+=20){
  const index=start/20+1,end=Math.min(start+20,count),n=end-start;
  const expected=fmt==='pdf'?[`volume-${String(index).padStart(3,'0')}.pdf`]:Array.from({length:n},(_,i)=>`volume-${String(index).padStart(3,'0')}/page-${String(i+1).padStart(3,'0')}.png`);
  const members=expected.map(name=>{const f=files[cursor++];if(!f||f.name!==name)throw new Error('missing or unordered volume file');return {filename:name,sha256:sha(f.data),size_bytes:f.data.length};});
  volumes.push({index,first_page:start+1,last_page:end,page_count:n,files:members});
 }
 if(cursor!==files.length)throw new Error('unexpected volume file');
 const base={schema_version:COLLECTION_VERSION,request_id:payload.request_id,output_format:fmt,profile_id:profile.id,
  width:profile.width_px,height:profile.height_px,ppi:profile.ppi,page_count:count,volume_count:volumes.length,unit_count:plan.unit_count,
  pages:plan.pages.map((p,i)=>({index:i+1,volume_index:Math.floor(i/20)+1,volume_page:i%20+1,section_index:p.section_index,
   section_indices:p.section_indices,unit_ids:p.unit_ids,source_refs:p.source_refs,role:p.role,cell_ids:p.cell_ids??[]})),volumes};
 const metadata=Buffer.from(JSON.stringify({schema_version:'pgv.modeling_collection_metadata/1',source_payload:payload,collection:base}));
 const manifest={...base,metadata:{filename:'metadata.json',sha256:sha(metadata),size_bytes:metadata.length}};
 return {archive:archive([...files,{name:'metadata.json',data:metadata},{name:'manifest.json',data:Buffer.from(JSON.stringify(manifest))}]),metadata};
}

/** Serialized into Chromium. Keep originals for subsequent volumes; clones are
 * print-only. 300ppi print pixels -> 96 CSS px/in -> exact physical pt/mm.
 * The scale folds into LAYOUT (CSS zoom), not a paint-only transform: Chromium
 * print fragmentation drops everything below the first fragment of a
 * transformed full-height sheet whenever another sheet follows (native corpus
 * a4-landscape-pdf: volume pages 1..19 kept only the platform notice header,
 * tables and the folio footer vanished; the last sheet painted fully). zoom
 * keeps the same physical text size while each [data-pdf-page] sheet stays
 * one physical page (break rules + overflow:hidden contain the subpixel
 * difference between rounded print pixels and mm). */
export function preparePdfVolume({surfaceIds,widthMm,heightMm}:{surfaceIds:string[];widthMm:number;heightMm:number}) {
 const prior=document.querySelector('[data-pdf-volume]');prior?.remove();
 let style=document.getElementById('pgv-pdf-style');
 if(!style){style=document.createElement('style');style.id='pgv-pdf-style';document.head.appendChild(style);}
 style.textContent=`@page {size:${widthMm}mm ${heightMm}mm;margin:0} @media print {html,body{margin:0!important;padding:0!important} body > :not([data-pdf-volume]){display:none!important} [data-pdf-page]{break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always} [data-pdf-page]:last-child{break-after:auto;page-break-after:auto}}`;
 const wrapper=document.createElement('div');wrapper.dataset.pdfVolume='true';
 for(const id of surfaceIds){
  const original=document.getElementById(id);if(!original)throw new Error('missing PDF surface');
  const outer=document.createElement('div');outer.dataset.pdfPage='true';
  // zoom changes the layer's layout size, so print fragmentation never sees a
  // transformed overflow. Contain the already fitted 300ppi sheet in its
  // physical page (1122.56x793.6 painted px inside 297x210mm = 1122.52x793.70
  // CSS px), otherwise Chromium can fragment that overflow into additional
  // PDF pages; this also contains the subpixel rounded-print-pixels/mm gap.
  outer.style.cssText=`width:${widthMm}mm;height:${heightMm}mm;position:relative;margin:0;padding:0;box-sizing:border-box;overflow:hidden;`;
  const page=original.cloneNode(true) as HTMLElement;page.removeAttribute('id');page.style.position='absolute';page.style.left='0';page.style.top='0';page.style.margin='0';page.style.zoom='0.32';
  outer.appendChild(page);wrapper.appendChild(outer);
 }
 document.body.appendChild(wrapper);
}

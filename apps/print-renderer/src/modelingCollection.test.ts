import {buildModelingCollection, preparePdfVolume, COLLECTION_VERSION} from './modelingCollection';
const {payload}=require('../../../scripts/pgv13typocert/fixtures.js');
// Controlled plans/bytes verify the production assembler; native layout is separate.
function report(){const p:any=payload('a4-portrait');p.snapshot.display={presentation_version:'pgv.modeling_report/1'};p.snapshot.print.collection_version=COLLECTION_VERSION;p.snapshot.print.output_format='pdf';p.options={page_set:true,modeling_collection:COLLECTION_VERSION,output_format:'pdf'};return p;}
function plan(n:number){return {unit_count:n,pages:Array.from({length:n},(_,i)=>({surface_id:`pgv-page-${i+1}`,unit_ids:[`0:${i}`],source_refs:['vr-shown'],role:'V01',section_index:0,section_indices:[0]}))};}
test('collection assembler splits global plan into bounded volumes with all hashes',()=>{
 const p=report(),r=buildModelingCollection(p,plan(21),[{name:'volume-001.pdf',data:Buffer.from('%PDF-first')},{name:'volume-002.pdf',data:Buffer.from('%PDF-last')}]);
 const m=JSON.parse(r.metadata.toString()).collection;
 expect(m.volumes.map((v:any)=>[v.first_page,v.last_page])).toEqual([[1,20],[21,21]]);
 expect(m.pages[20]).toMatchObject({index:21,volume_index:2,volume_page:1,unit_ids:['0:20']});
 expect(r.archive.subarray(0,2).toString()).toBe('PK');
});
test('missing volume, total page cap and aggregate byte cap refuse the whole collection',()=>{
 expect(()=>buildModelingCollection(report(),plan(21),[])).toThrow();
 expect(()=>buildModelingCollection(report(),plan(101),[])).toThrow();
 expect(()=>buildModelingCollection(report(),plan(1),[{name:'volume-001.pdf',data:Buffer.alloc(50*1024*1024)}])).toThrow();
});
test('PDF pages retain the same DOM and translate 300ppi pixels into physical paper',()=>{
 document.head.innerHTML='';document.body.innerHTML='<main><article id="pgv-page-1"><span>Русский текст</span></article><article id="pgv-page-2">Second</article></main>';
 preparePdfVolume({surfaceIds:['pgv-page-2'],widthMm:210,heightMm:297});
 expect(document.querySelectorAll('[data-pdf-volume]')).toHaveLength(1);
 expect(document.querySelector('[data-pdf-volume]')?.textContent).toBe('Second');
 expect(document.querySelector<HTMLElement>('[data-pdf-volume] article')?.style.zoom).toBe('0.32');
 expect(document.head.textContent).toContain('210mm 297mm');
});
test('PDF print scale participates in layout as zoom so a following sheet cannot drop the bottom',()=>{
 document.head.innerHTML='';document.body.innerHTML='<main><article id="pgv-page-1"><footer>Том 1 из 5</footer></article><article id="pgv-page-2">Second</article></main>';
 preparePdfVolume({surfaceIds:['pgv-page-1','pgv-page-2'],widthMm:297,heightMm:210});
 const clone=document.querySelector<HTMLElement>('[data-pdf-volume] article')!;
 expect(clone.style.zoom).toBe('0.32');
 expect(clone.style.transform).toBe('');
 expect(clone.style.transformOrigin).toBe('');
});
test('each physical PDF sheet contains layout-scaled overflow without fragmenting its source layer',()=>{
 document.head.innerHTML='';document.body.innerHTML='<article id="sheet" style="width:3508px;height:2480px"><footer>Последняя строка</footer></article>';
 preparePdfVolume({surfaceIds:['sheet'],widthMm:297,heightMm:210});
 const sheet=document.querySelector<HTMLElement>('[data-pdf-page]')!;
 expect(sheet.style.overflow).toBe('hidden');
 expect(sheet.style.boxSizing).toBe('border-box');
 expect(document.head.textContent).toContain('break-inside:avoid');
 expect(sheet.textContent).toBe('Последняя строка');
 expect(document.getElementById('sheet')).not.toBeNull();
});
test('PDF full and final volumes replace only the print copy and retain originals',()=>{
 document.head.innerHTML='';document.body.innerHTML=Array.from({length:21},(_,i)=>`<article id="sheet-${i}">Row ${i}</article>`).join('');
 preparePdfVolume({surfaceIds:Array.from({length:20},(_,i)=>`sheet-${i}`),widthMm:210,heightMm:297});
 expect(document.querySelectorAll('[data-pdf-page]')).toHaveLength(20);
 preparePdfVolume({surfaceIds:['sheet-20'],widthMm:210,heightMm:297});
 expect(document.querySelectorAll('[data-pdf-page]')).toHaveLength(1);
 expect(document.querySelectorAll('[data-pdf-volume]')).toHaveLength(1);
 expect(document.querySelector('[data-pdf-page]')?.textContent).toBe('Row 20');
 expect(document.querySelectorAll('body > article')).toHaveLength(21);
});

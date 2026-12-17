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
 expect(document.querySelector<HTMLElement>('[data-pdf-volume] article')?.style.transform).toBe('scale(0.32)');
 expect(document.head.textContent).toContain('210mm 297mm');
});

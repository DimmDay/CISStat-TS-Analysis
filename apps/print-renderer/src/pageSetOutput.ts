/** Shared production archive assembler, also exercised by cross-runtime/native checks. */
import {createHash} from 'node:crypto';
import {buildPageArchive, type PlannedPage} from './pageSet';
import {RENDERER_VERSION,RENDERER_FONT_PROFILE,type RenderPagePayload} from './rendererCore';
import {resolvePrintProfile} from '../../../packages/ui/print/printSchema';

export function buildRenderedPageSet(payload:RenderPagePayload, plan:{pages:PlannedPage[];unit_count:number},
 pages:{name:string;data:Buffer}[], width:number,height:number,ppi:number) {
 const flow=(payload.snapshot.display as any).presentation_version==='pgv.modeling_report/1';
 if(plan.pages.length!==pages.length||!pages.length||flow&&plan.pages.some(p=>!p.section_indices?.length))throw new Error('incomplete page plan');
 const sha=(b:Buffer)=>createHash('sha256').update(b).digest('hex');
 const profile=resolvePrintProfile(payload.snapshot.print.profile_id)!;
 const metadata=Buffer.from(JSON.stringify({schema_version:flow?'pgv.page_metadata/2':'pgv.page_metadata/1',source_payload:payload,
   renderer_version:RENDERER_VERSION,font_profile:RENDERER_FONT_PROFILE,page_count:pages.length,
   pages:pages.map((p,i)=>({...plan.pages[i],index:i+1,filename:p.name,size_bytes:p.data.length,width,height,ppi,sha256:sha(p.data)}))}));
 const archive=buildPageArchive(pages,metadata,{schema_version:'pgv.print_manifest/1',page_set_version:flow?'pgv.page_set/2':'pgv.page_set/1',
   set_id:payload.request_id,render_version:RENDERER_VERSION,metadata_filename:'metadata.json',data_included:false,profile_id:profile.id,
   width,height,ppi,intended_size_mm:{width:profile.width_mm,height:profile.height_mm},unit_count:plan.unit_count,pages:plan.pages});
 return {archive,metadata};
}

/* Protocol/lifecycle fixture only. Synthetic blank PNG; never visual acceptance. */
const fs=require('node:fs'),z=require('node:zlib');
const core=require('../../apps/print-renderer/dist/apps/print-renderer/src/rendererCore.js');
const {buildRenderedPageSet}=require('../../apps/print-renderer/dist/apps/print-renderer/src/pageSetOutput.js');
const {resolvePrintProfile}=require('../../apps/print-renderer/dist/packages/ui/print/printSchema.js');
const {pngCrc32}=require('../../apps/print-renderer/dist/apps/print-renderer/src/pngCrc32.js');
const p=JSON.parse(fs.readFileSync(0,'utf8'));const valid=core.validateRenderPayload(p);
if(valid.violations.length)throw Error(JSON.stringify(valid.violations));
const profile=resolvePrintProfile(p.snapshot.print.profile_id),w=profile.width_px,h=profile.height_px;
const chunk=(name,data)=>{const b=Buffer.alloc(data.length+12);b.writeUInt32BE(data.length);b.write(name,4);data.copy(b,8);b.writeUInt32BE(pngCrc32(b.subarray(4,-4)),b.length-4);return b;};
const ihdr=Buffer.alloc(13);ihdr.writeUInt32BE(w);ihdr.writeUInt32BE(h,4);ihdr[8]=8;ihdr[9]=2;
const png=core.injectPngPhys(Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),chunk('IHDR',ihdr),chunk('IDAT',z.deflateSync(Buffer.alloc(h*(1+w*3)))),chunk('IEND',Buffer.alloc(0))]),300);
const flow=p.snapshot.display.presentation_version==='pgv.modeling_report/1',groups=[];
if(flow){const all=p.sections.map((_,i)=>i),cut=Math.ceil(all.length/2);groups.push(all.slice(0,cut));if(cut<all.length)groups.push(all.slice(cut));}
else p.sections.forEach((_,i)=>groups.push([i]));
if(process.env.MODELING_RENDER_FAULT==='missing_section')groups[groups.length-1]=groups.at(-1).slice(0,-1);
const plan={unit_count:groups.reduce((n,g)=>n+g.length,0),pages:groups.map((g,i)=>({surface_id:`pgv-page-${i+1}`,unit_ids:g.map(k=>`${k}:0`),section_index:g[0],source_refs:[p.snapshot.result.result_ref],role:'V01',...(flow?{section_indices:g}:{})}))};
const pages=plan.pages.map((_,i)=>({name:`page-${String(i+1).padStart(3,'0')}.png`,data:png}));
process.stdout.write(buildRenderedPageSet(p,plan,pages,w,h,300).archive);

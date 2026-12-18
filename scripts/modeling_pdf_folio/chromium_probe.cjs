/* Probe v2: per-sheet markers, fine bottom bands, fix candidates. */
const fs=require('node:fs');
const {chromium}=require('playwright-core');
const exe=process.env.CISSTAT_TEST_CHROMIUM_PATH;
const variant=process.argv[2],out=process.argv[3];

const SHEET_BASE='width:297mm;height:210mm;position:relative;margin:0;padding:0;box-sizing:border-box;overflow:hidden;';
const INNER_T='position:absolute;top:0;left:0;width:3508px;height:2480px;transform:scale(0.32);transform-origin:top left;';
const INNER_Z='position:absolute;top:0;left:0;width:3508px;height:2480px;zoom:0.32;transform-origin:top left;';
// print-px positions of probe bands (scaled *0.32 -> css px)
const COARSE=Array.from({length:21},(_,i)=>Math.round(i*118));
const FINE=[2400,2430,2445,2455,2460,2465,2470,2472,2474,2476,2477,2478,2479,2480];
const VARIANTS={
 base:{sheet:SHEET_BASE+'break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:true,inner:INNER_T},
 zoom_inner:{sheet:SHEET_BASE+'break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:true,inner:INNER_Z},
 px_sheet:{sheet:'width:1122.56px;height:793.6px;position:relative;margin:0;padding:0;box-sizing:border-box;overflow:hidden;break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:true,inner:INNER_T,prefer:false,pdfsize:'1122.56px x 793.6px'},
 px_sheet_mm:{sheet:'width:1122.56px;height:793.6px;position:relative;margin:0;padding:0;box-sizing:border-box;overflow:hidden;break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:true,inner:INNER_T,prefer:true},
 zoom_px_sheet:{sheet:'width:1122.56px;height:793.6px;position:relative;margin:0;padding:0;box-sizing:border-box;overflow:hidden;break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:true,inner:INNER_Z,prefer:false},
 no_hidden_fit:{sheet:'width:297mm;height:793.6px;position:relative;margin:0;padding:0;box-sizing:border-box;overflow:hidden;break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:true,inner:INNER_T,prefer:true},
};
const v=VARIANTS[variant];if(!v){console.error('unknown variant');process.exit(2);}
const band=(y,tag)=>`<div class="b" style="top:${y}px">S${tag}-Y${y}</div>`;
const bands=(tag)=>[...COARSE.map(y=>band(y,tag)),...FINE.map(y=>band(y,tag))].join('');
const innerStyle=v.inner?`.i{${v.inner}}`:'';
const html=`<!doctype html><html><head><meta charset="utf-8"><style>
@page{size:297mm 210mm;margin:0}
html,body{margin:0!important;padding:0!important}
body>:not([data-v]){display:none!important}
[data-v]{display:block}
.s{${v.sheet}}
${v.last?`.s:last-child{break-after:auto;page-break-after:auto}`:''}
${innerStyle}
.b{position:absolute;left:20px;font-size:30px;font-family:Arial;color:#000;white-space:nowrap}
</style></head><body><div id="orig">${bands('ORIG')}</div><div data-v>${
  Array.from({length:3},(_,k)=>`<div class="s">${v.inner?`<div class="i">${bands(k+1)}</div>`:bands(k+1)}</div>`).join('')
}</div></body></html>`;
(async()=>{
  const browser=await chromium.launch({executablePath:exe,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
  try{
    const ctx=await browser.newContext({javaScriptEnabled:false,viewport:{width:1123,height:794}});
    const page=await ctx.newPage();
    await page.setContent(html);
    const pdfOpts={printBackground:false,margin:{top:0,bottom:0,left:0,right:0}};
    if(v.prefer===false){const [w,h]=(v.pdfsize||'1122.56px x 793.6px').split(' x ');pdfOpts.width=w;pdfOpts.height=h;pdfOpts.preferCSSPageSize=false;}
    else {pdfOpts.preferCSSPageSize=true;pdfOpts.width='297mm';pdfOpts.height='210mm';}
    const buf=await page.pdf(pdfOpts);
    fs.writeFileSync(out,buf);
    console.log(`${variant}: ${buf.length} bytes`);
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});

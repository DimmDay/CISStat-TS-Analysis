/* Minimal probe: which CSS combination makes Chromium print drop bottom
 * content of full-height sheets. Variant name as argv[2], PDF -> argv[3]. */
const fs=require('node:fs');
const {chromium}=require('playwright-core');
const exe=process.env.CISSTAT_TEST_CHROMIUM_PATH;
const variant=process.argv[2],out=process.argv[3];

const SHEET_BASE='width:297mm;height:210mm;position:relative;margin:0;padding:0;box-sizing:border-box;overflow:hidden;';
const INNER_BASE='position:absolute;top:0;left:0;width:3508px;height:2480px;transform:scale(0.32);transform-origin:top left;';
const VARIANTS={
 // dff31c3 production state exactly
 base:{sheet:SHEET_BASE+'break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:true,inner:INNER_BASE},
 no_breakafter:{sheet:SHEET_BASE+'break-inside:avoid;page-break-inside:avoid',last:true,inner:INNER_BASE},
 no_avoid:{sheet:SHEET_BASE+'break-after:page;page-break-after:always',last:true,inner:INNER_BASE},
 no_overflow:{sheet:'width:297mm;height:210mm;position:relative;margin:0;padding:0;box-sizing:border-box;break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:true,inner:INNER_BASE},
 no_last:{sheet:SHEET_BASE+'break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:false,inner:INNER_BASE},
 no_transform:{sheet:SHEET_BASE+'break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:true,inner:null},
 // candidate fixes to test
 cand_zoom:{sheet:SHEET_BASE+'break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:true,inner:INNER_BASE,zoom:true},
 cand_noprefersize:{sheet:SHEET_BASE+'break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:true,inner:INNER_BASE,prefer:false},
 cand_pxsheet:{sheet:'width:1122.56px;height:793.6px;position:relative;margin:0;padding:0;box-sizing:border-box;overflow:hidden;break-inside:avoid;page-break-inside:avoid;break-after:page;page-break-after:always',last:true,inner:INNER_BASE,prefer:false},
};
const v=VARIANTS[variant];if(!v){console.error('unknown variant');process.exit(2);}
const bands=[];
for(let i=0;i<21;i++)bands.push(`<div class="b" style="top:${Math.round(i*118)}px">B${i}-${Math.round(i*118)}</div>`);
const innerStyle=v.inner!==null?`.i{${v.inner}}`:'';
const html=`<!doctype html><html><head><meta charset="utf-8"><style>
@page{size:297mm 210mm;margin:0}
html,body{margin:0!important;padding:0!important}
body>:not([data-v]){display:none!important}
[data-v]{display:block}
${v.sheet?`.s{${v.sheet}}`:''}
${v.last?`.s:last-child{break-after:auto;page-break-after:auto}`:''}
${innerStyle}
.b{position:absolute;left:20px;font-size:40px;font-family:Arial;color:#000}
</style></head><body><div id="orig">${bands.join('')}</div><div data-v>${Array.from({length:3},(_,k)=>`<div class="s">${v.inner!==null?`<div class="i">${bands.join('')}</div>`:bands.join('')}</div>`).join('')}</div></body></html>`;
(async()=>{
  const browser=await chromium.launch({executablePath:exe,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
  try{
    const ctx=await browser.newContext({javaScriptEnabled:false,viewport:{width:1123,height:794}});
    const page=await ctx.newPage();
    await page.setContent(html);
    const buf=await page.pdf({printBackground:false,preferCSSPageSize:v.prefer!==false,width:'297mm',height:'210mm',margin:{top:0,bottom:0,left:0,right:0}});
    fs.writeFileSync(out,buf);
    console.log(`${variant}: ${buf.length} bytes`);
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});

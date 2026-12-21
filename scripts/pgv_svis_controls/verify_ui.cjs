/* Real CSS/geometry regression for shared PGV-SVIS controls, no API or VM. */
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const ts = require('typescript');
const root = path.resolve(__dirname, '../..');
process.chdir(root);
for (const ext of ['.ts', '.tsx']) {
  require.extensions[ext] = (module, filename) => module._compile(ts.transpileModule(
    fs.readFileSync(filename, 'utf8'), {compilerOptions: {
      module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX,
      target: ts.ScriptTarget.ES2020, esModuleInterop: true,
    }, fileName: filename},
  ).outputText, filename);
}
const React = require('react');
const {renderToStaticMarkup} = require('react-dom/server');
const {chromium} = require('playwright-core');
const postcss = require('postcss');
const tailwind = require('tailwindcss');
const preset = require('../../packages/ui/tailwind-preset.ts').default;
const {VisualExportButton} = require('../../packages/ui/components/VisualExportButton.tsx');
const {ForecastExportMenu} = require('../../packages/ui/components/ForecastExportMenu.tsx');
const {PrintProfileSelect} = require('../../packages/ui/components/PrintProfileSelect.tsx');
const el = React.createElement;
const identity = {result_ref:'fixture',context_id:'ctx',data_revision:'revision'};
const fixtures = [
  ['standard', el(VisualExportButton,{viewId:'upload.overview.tech_table'})],
  ['compact', el(VisualExportButton,{viewId:'eda.summary.overview',compact:true})],
  ['blocked', el(VisualExportButton,{viewId:'validation.ranges.overview',disabled:true})],
  ['long-label', el(VisualExportButton,{viewId:'preprocessing.missing.overview',label:'Скачать PNG: показатели качества и пропуски'})],
  ['modeling', el(VisualExportButton,{viewId:'modeling.backtest.comparison'})],
  ['forecast', el(ForecastExportMenu,{forecastId:'fixture',sourceIdentity:identity,chartContainerId:'chart'})],
  ['documents', el(PrintProfileSelect,{value:'a4-portrait',onChange:()=>{}})],
];
(async()=>{
  assert(process.env.CISSTAT_TEST_CHROMIUM_PATH,'CISSTAT_TEST_CHROMIUM_PATH is required');
  const {css} = await postcss([tailwind({presets:[preset],content:[
    './packages/ui/components/{VisualExportButton,ForecastExportMenu,PrintProfileSelect}.tsx',
    {raw:'bg-white bg-neutral-50 p-2',extension:'html'},
  ]})]).process(fs.readFileSync('packages/ui/globals.css','utf8'),{from:'packages/ui/globals.css'});
  const body = fixtures.map(([id,component])=>`<section id="${id}" class="bg-white p-2">${renderToStaticMarkup(component)}</section>`).join('');
  const browser = await chromium.launch({executablePath:process.env.CISSTAT_TEST_CHROMIUM_PATH,headless:true,args:['--no-sandbox']});
  const cases=[];
  try {
    const page=await browser.newPage();
    await page.setContent(`<html><head><style>${css}</style></head><body class="bg-neutral-50">${body}</body></html>`);
    for (const width of [320,768,1440]) for (const theme of ['light','dark']) for (const profile of ['a4-portrait','a4-landscape']) {
      await page.setViewportSize({width,height:1200});
      await page.evaluate(theme=>document.documentElement.classList.toggle('dark',theme==='dark'),theme);
      await page.evaluate(profile=>{for(const select of document.querySelectorAll('select[aria-label="Формат печати"]'))select.value=profile;},profile);
      const measurements = await page.evaluate(()=>{
        const luminance = color => {
          const c=color.match(/[\d.]+/g).slice(0,3).map(Number).map(v=>{const s=v/255;return s<=0.04045?s/12.92:((s+0.055)/1.055)**2.4;});
          return c[0]*0.2126+c[1]*0.7152+c[2]*0.0722;
        };
        const contrast=(a,b)=>{const x=luminance(a),y=luminance(b);return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05);};
        return [...document.querySelectorAll('section')].map(section=>{
          const select=section.querySelector('select[aria-label="Формат печати"]');
          const label=select.closest('label');
          const button=section.querySelector('button[data-testid^="visual-export-"],button[data-testid="export-png"]');
          const l=label.getBoundingClientRect(),s=select.getBoundingClientRect(),b=button?.getBoundingClientRect();
          const text=document.createRange();text.selectNodeContents(label.firstChild);const t=text.getBoundingClientRect();
          const fg=getComputedStyle(label).color,bg=getComputedStyle(section).backgroundColor;
          const controlFg=getComputedStyle(select).color,controlBg=getComputedStyle(select).backgroundColor;
          const row=button?.parentElement;
          return {id:section.id,options:[...select.options].map(o=>o.value),fg,bg,contrast:contrast(fg,bg),controlContrast:contrast(controlFg,controlBg),
            sameRow:!b || (row===label.parentElement && label.nextElementSibling===button && Math.abs(l.top+l.height/2-b.top-b.height/2)<1 && t.right<=s.left+1 && s.right<=b.left+1),
            rowWithinViewport:!row || row.getBoundingClientRect().right<=innerWidth+1,
            scrollable:!row || row.scrollWidth<=row.clientWidth+1 || ['auto','scroll'].includes(getComputedStyle(row).overflowX),
            pageWithinViewport:document.documentElement.scrollWidth<=innerWidth,
          };
        });
      });
      cases.push({width,theme,profile,measurements});
    }
  } finally {await browser.close();}
  const failures=[];
  for(const c of cases) for(const m of c.measurements){
    const label=`${c.width}/${c.theme}/${c.profile}/${m.id}`;
    if(JSON.stringify(m.options)!==JSON.stringify(['a4-portrait','a4-landscape']))failures.push(`${label}: options`);
    if(!m.sameRow)failures.push(`${label}: print controls not on one row`);
    if(m.contrast<4.5||m.controlContrast<4.5)failures.push(`${label}: contrast`);
    if(!m.rowWithinViewport||!m.scrollable||!m.pageWithinViewport)failures.push(`${label}: overflow`);
  }
  const report={passed:failures.length===0,cases:cases.length,measurements:cases.length*fixtures.length,failures,details:cases};
  if(process.argv[2])fs.writeFileSync(process.argv[2],JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify({passed:report.passed,cases:report.cases,measurements:report.measurements,failures}));
  if(failures.length)process.exitCode=1;
})().catch(error=>{console.error(error);process.exitCode=1;});

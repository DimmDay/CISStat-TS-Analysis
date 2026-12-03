import React from "react";
import {renderToStaticMarkup} from "react-dom/server";
import {readFileSync} from "node:fs";
import {buildPrintHtml} from "../../../apps/print-renderer/src/rendererCore";
import {SCIENCE_LAYOUT_VERSION, printProfileLabel} from "./scienceSheet";
import {PLATFORM_NOTICE_TEXT} from "./scientificPresentation";
import {DEFAULT_PRINT_PROFILE_ID,PRINT_PROFILE_CATALOG} from "./printSchema";

function input(){
 const p=JSON.parse(readFileSync('tests/fixtures/pgv_png_ssr/upload.chart.series.json','utf8'));
 p.schema_version='pgv.render_payload/2';p.snapshot.print.presenter_version='pgv.print_presenter/2';
 p.snapshot.platform_notice={version:'platform_notice/1',text:PLATFORM_NOTICE_TEXT};
 p.snapshot.print.profile_id='a4-portrait';p.snapshot.print.layout_version=SCIENCE_LAYOUT_VERSION;
 p.snapshot.science_metadata={version:'pgv.science_metadata/1',dataset:{name:'Цены.csv',source_kind:'file'},subject:{name:'Масса',units:[{value:'кг',reason:null}],date_column:'date',mode:'univariate',entity_column:null,entity_id:null},coverage:{input_rows:20,valid_pairs:18,selected_rows:18,displayed_points:10,observed_start:1577836800000,observed_end:1578614400000,displayed_start:1577836800000,displayed_end:1578614400000,time_kind:'date_only'},notes:[]};
 p.sections[0].spec=JSON.parse(JSON.stringify(p.snapshot.display.sections[0]));
 delete p.sections[0].spec.screen_svg;delete p.sections[0].spec.screen_svg_sha256;
 return p;
}
test('new sheets default to portrait while all explicit profile geometries remain available',()=>{
 expect(DEFAULT_PRINT_PROFILE_ID).toBe('a4-portrait');
 expect(PRINT_PROFILE_CATALOG.find(p=>p.is_default)?.id).toBe('a4-portrait');
 expect(PRINT_PROFILE_CATALOG.map(p=>[p.id,p.width_px,p.height_px])).toEqual([['figure-landscape',2400,1500],['a4-portrait',2480,3508],['a4-landscape',3508,2480]]);
});
test('new human sheet has frozen dataset/subject/structure/counts and no producer codes',()=>{
 const p=input(),html=buildPrintHtml(p,1,1);
 for(const text of ['Цены.csv','Исследуемый признак','Масса','кг','Структура данных','Исходных строк','20','Валидных пар','18','Показанных точек','10'])expect(html).toContain(text);
 expect(html.indexOf('Исследуемый признак')).toBeLessThan(html.indexOf('Структура данных'));
 expect(html).not.toContain('producer_not_reported');expect(html).not.toContain('selected_column=value');
 expect(html.split(PLATFORM_NOTICE_TEXT)).toHaveLength(2);
});
test('historical v2 without the new layout keeps its technical frame',()=>{
 const p=input();delete p.snapshot.print.layout_version;delete p.snapshot.science_metadata;
 expect(buildPrintHtml(p,1,1)).toContain('producer_not_reported');
});
test('profile labels explain the frozen profile instead of displaying internal IDs',()=>{
 expect(printProfileLabel('a4-portrait')).toContain('книжная');
 expect(printProfileLabel('a4-landscape')).toContain('альбомная');
 expect(printProfileLabel('figure-landscape')).toContain('Рисунок');
});

test('new shared scientific charts bind light source variables before JS-off rasterization',()=>{
 const html=buildPrintHtml(input(),1,1);
 expect(html).toContain('--chart-brand:#2E3192');
 expect(html).toContain('--chart-axis-text:#737373');
});
test('new science frame refuses malformed caption units and periods before SSR',()=>{
 const {validateRenderPayload}=require('../../../apps/print-renderer/src/rendererCore');
 const p=input();p.snapshot.science_metadata.subject.units=[{value:17,reason:null}];
 expect(validateRenderPayload(p).violations.some((v:any)=>v.message==='invalid science units')).toBe(true);
 p.snapshot.science_metadata.subject.units=[{value:'кг',reason:null}];
 p.snapshot.science_metadata.coverage.displayed_end=0;
 expect(validateRenderPayload(p).violations.some((v:any)=>v.message==='invalid science period')).toBe(true);
});

/** Real Recharts SSR: no replacement with a tiny SVG or mocked chart. */
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { readFileSync } from "node:fs";
import { buildPrintHtml, validateRenderPayload } from "./rendererCore";
import { SharedPrintSection, SECTION_SPEC_KEYS } from "../../../packages/ui/print/sharedPrintPresenter";
import { PLATFORM_NOTICE_TEXT } from "../../../packages/ui/print/scientificPresentation";
import { PRINT_SPACING_PX, PRINT_TYPE_SCALE } from "../../../packages/ui/print/printTheme";
import { resolvePrintProfile } from "../../../packages/ui/print/printSchema";

function payload() {
  const p = JSON.parse(readFileSync("tests/fixtures/pgv_png_ssr/upload.chart.series.json", "utf8"));
  p.schema_version = "pgv.render_payload/2";
  p.snapshot.print.presenter_version = "pgv.print_presenter/2";
  p.snapshot.platform_notice = {version: "platform_notice/1", text: PLATFORM_NOTICE_TEXT};
  const spec = p.snapshot.display.sections[0];
  p.sections[0].spec = JSON.parse(JSON.stringify(Object.fromEntries(SECTION_SPEC_KEYS.filter(k => k in spec).map(k => [k, spec[k]]))));
  return p;
}

test("v2 metadata is used by SSR and the exact platform notice is printed once", () => {
  const p = payload();
  expect(validateRenderPayload(p).violations).toEqual([]);
  const html = buildPrintHtml(p, 1, 1);
  expect(html.split(PLATFORM_NOTICE_TEXT)).toHaveLength(2);
  expect(html).toContain(p.sections[0].spec.axes[0].name);
  expect(html).not.toContain("цвета свотчей иллюстративные");
});

test("v2 rejects a section spec substituted after freezing", () => {
  const p = payload(); p.sections[0].spec.axes[0].name = "Подменённая ось";
  expect(validateRenderPayload(p).violations.length).toBeGreaterThan(0);
});

test("historical v1 stays on the frozen SVG branch without a new notice", () => {
  const p = JSON.parse(readFileSync("tests/fixtures/pgv_png_ssr/upload.chart.series.json", "utf8"));
  expect(buildPrintHtml(p, 1, 1)).not.toContain(PLATFORM_NOTICE_TEXT);
});

test("fixed-dimension shared source renders real Recharts paths, labels and HTML notes without browser measurement", () => {
  const section: any = {section_id: "chart", kind: "recharts_svg", spec: {axes: [], legend_ordering: [], units: []}, shared_chart: {kind: "timeseries", data: {column: "Масса", date_column: "date", units: {value:"кг",reason:null}, points: [{t:1577836800000,x:"2020-01-01",y:-3},{t:1577923200000,x:"2020-01-02",y:2}], original_count:2,sampled:false,sampling_method:null,was_resorted:false}}};
  const one = renderToStaticMarkup(<SharedPrintSection section={section} width={1900} />);
  const two = renderToStaticMarkup(<SharedPrintSection section={section} width={1900} />);
  expect(one).toEqual(two);
  expect(one).toContain("recharts-line-curve");
  expect(one).toContain("Масса");
  expect(one).toContain("кг");
  expect(one).not.toContain("ResponsiveContainer");
  expect(one).toContain("Показано");
});

test("shared table formats values by column IDs, preserving NA and precision", () => {
  const section: any = {section_id:"t",kind:"html_table",shared_table:{columns:[{id:"value",label:"Масса",type:"number",units:{value:"кг",reason:null},precision:3,na_reason:"не измерено"}],rows:[{value:0.0008},{value:null}]}};
  const html = renderToStaticMarkup(<SharedPrintSection section={section} width={1900} />);
  expect(html).toContain("Масса"); expect(html).toContain("кг");
  expect(html).toContain("0,001"); expect(html).toContain("не измерено");
});

test("signed shared heatmap retains center, labels and distinct NA", () => {
  const section: any = {section_id:"h",kind:"html_heatmap",shared_heatmap:{descriptor:{domain:[-1,1],center:0,palette:"diverging",null_policy:"distinct",units:{value:null,reason:"dimensionless"},row_dimension:{label:"Признаки"},column_dimension:{label:"Признаки"}},matrix:{row_ids:["A"],column_ids:["B","C","D"],values:[[-0.2,0,null]]}}};
  const html = renderToStaticMarkup(<SharedPrintSection section={section} width={1900} />);
  expect(html).toContain("-1"); expect(html).toContain("1");
  expect(html).toContain("нет данных"); expect(html).toContain("-0,2");
});

test("malformed shared models are rejected before SSR, including gaps and ID collisions", () => {
  const { validateSharedSection } = require("../../../packages/ui/print/sharedPrintPresenter");
  for (const section of [
    {kind:"html_table",shared_table:{columns:[{id:"x",label:"X",units:{value:"кг",reason:null}}],rows:[{other:1}]}},
    {kind:"html_heatmap",shared_heatmap:{descriptor:{domain:[-1,1],center:0,palette:"diverging",null_policy:"distinct",units:{value:null,reason:"dimensionless"}},matrix:{row_ids:["a"],column_ids:["b"],values:[[NaN]]}}},
    {kind:"recharts_svg",shared_chart:{kind:"scientific",presentation:{series:[{id:"t"}],axes:[]},series_data:{t:[]}}},
    {kind:"html_table",spec:{notes:[{}]},shared_table:{}},
  ]) expect(validateSharedSection(section)).not.toBeNull();
});

function decompositionSection() {
  const units = {value:"шт.",reason:null};
  const series = [
    {id:"trend",label:"Тренд",role:"component",color:"#2563EB",units},
    {id:"seasonal",label:"Сезонность",role:"component",color:"#16A34A",units},
    {id:"cyclical",label:"Цикличность",role:"component",color:"#D97706",units},
    {id:"resid",label:"Остаток",role:"component",color:"#9CA3AF",units},
  ];
  const seriesData = Object.fromEntries(series.map((s,i)=>[s.id,[{t:1577836800000,y:i+1},{t:1577923200000,y:2-i}]]));
  return {section_id:"main",kind:"recharts_svg",spec:{section_id:"main",renderer_kind:"recharts_svg",title:null,axes:[],legend_ordering:series.map((s)=>s.label),units:[units],table_headings:null,heatmap_scale:null,caption:null,notes:[]},shared_chart:{kind:"scientific",presentation:{series,axes:[{orientation:"x",scale:"time",label:"Время (UTC)",units:{value:null,reason:"not_applicable"}},{orientation:"y",scale:"linear",label:"Значение",units}]},series_data:seriesData}};
}

test("decomposition scientific chart renders full sheet width and page height fraction", () => {
  const { validateSharedSection } = require("../../../packages/ui/print/sharedPrintPresenter");
  const section = decompositionSection();
  expect(validateSharedSection(section)).toBeNull();
  const profile = resolvePrintProfile("a4-landscape");
  const width = profile.width_px - 2 * PRINT_SPACING_PX.page_margin;
  const height = Math.round(profile.height_px * 0.375) - 2 * PRINT_TYPE_SCALE.small * 1.25;
  const html = renderToStaticMarkup(
    <SharedPrintSection section={section} width={width} layout={{pageHeight:profile.height_px,single:true,profileId:"a4-landscape"}} />,
  );
  // график на ВСЮ ширину листа и 37.5% высоты страницы (минус шрифт-запас)
  expect(html).toContain(`width="${width}"`);
  expect(html).toContain(`height="${height}"`);
  // легенда из реальных серий, deterministic SSR
  for (const label of ["Тренд", "Сезонность", "Цикличность", "Остаток"]) expect(html).toContain(label);
  expect(html).toContain("recharts-line-curve");
  const again = renderToStaticMarkup(
    <SharedPrintSection section={section} width={width} layout={{pageHeight:profile.height_px,single:true,profileId:"a4-landscape"}} />,
  );
  expect(again).toEqual(html);
});

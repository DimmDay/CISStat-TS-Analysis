import {ForecastChart} from "../components/ForecastChart";
import {ReportTable} from './reportTable';
import {EdaPlot,EdaMatrix,validateEdaChart,validateEdaMatrix} from "./edaCharts";
import {PreprocessingChart, PreprocessingMatrix, validatePreprocessingChart} from "./preprocessingCharts";
/** SVIS-10: common source components/models; no fetch, fit or scientific math. */
import React from "react";
import { TimeSeriesLineChartBody, describeCounts } from "../components/TimeSeriesLineChart";
import { ScientificChart } from "../components/scientific/ScientificChart";
import { ScientificTable } from "../components/scientific/ScientificTable";
import { buildChartViewModel, buildTableViewModel, buildHeatmapViewModel } from "../lib/scientificPresenters";
import { sourceHeatmapColor } from "../lib/scientificHeatmapColors";
import { DistributionTriptych } from "../components/DistributionCharts";
import { PRINT_TYPE_SCALE } from "./printTheme";

export const SHARED_PRINT_VERSION = "pgv.print_presenter/2";
export const SHARED_WIRE_VERSION = "pgv.render_payload/2";
export const SECTION_SPEC_KEYS = ["section_id", "renderer_kind", "title", "axes", "legend_ordering", "units", "table_headings", "heatmap_scale", "caption", "notes"];

/** Fail before SSR: malformed frozen models must not silently lose values. */
export function validateSharedSection(section: any): string | null {
  try { return validateFrozenModel(section); } catch { return "invalid frozen model"; }
}
function validateFrozenModel(section: any): string | null {
  const finite = (n: unknown) => typeof n === "number" && Number.isFinite(n);
  const unit = (u: any) => u && ((typeof u.value === "string" && u.value.length > 0 && u.reason == null) || (u.value == null && typeof u.reason === "string" && u.reason.length > 0));
  if (section.spec?.caption != null && typeof section.spec.caption !== "string") return "invalid caption";
  if (section.spec?.notes != null && (!Array.isArray(section.spec.notes) || section.spec.notes.some((n: unknown) => typeof n !== "string"))) return "invalid notes";
  const keys = ["shared_chart", "shared_table", "shared_heatmap"].filter(k => section[k] != null);
  if (keys.length > 1) return "multiple shared models in one section";
  if (section.shared_chart) {
    if (section.kind !== "recharts_svg") return "chart kind mismatch";
    const source = section.shared_chart;
    if (source.kind === "forecast/1") {
      const d=source.data, labels=d?.history?.labels??[], values=d?.history?.values??[];
      if (!d || !Array.isArray(d.points) || !Array.isArray(labels) || !Array.isArray(values) || labels.length!==values.length || labels.some((x:any)=>typeof x!=="string") || values.some((x:any)=>x!==null&&!finite(x)) || d.points.some((p:any)=>!p||typeof p.date!=="string"||!finite(p.value)||[p.ci_lower,p.ci_upper].some(x=>x!=null&&!finite(x)))) return "invalid frozen forecast";
    } else if (["eda-cartesian/1","eda-intervals/1"].includes(source.kind)) {
      const error=validateEdaChart(source);if(error)return error;
    } else if (source.kind === "cartesian/1") {
      const error=validatePreprocessingChart(source.data); if(error)return error;
    } else if (source.kind === "timeseries") {
      const d = source.data;
      if (!d || typeof d.column !== "string" || !d.column || !unit(d.units) || !Array.isArray(d.points) || !d.points.length || d.points.some((p: any) => !p || !finite(p.t) || !finite(p.y))) return "invalid frozen timeseries points/units";
      if ((d.display_name != null && (typeof d.display_name !== 'string' || !d.display_name)) || (d.time_axis_policy != null && d.time_axis_policy !== 'utc-calendar/1')) return "invalid frozen timeseries presentation policy";
      if (d.gaps != null && (!Array.isArray(d.gaps) || d.gaps.some((g: any) => !g || !finite(g.prev_t) || !finite(g.next_t) || g.next_t <= g.prev_t))) return "invalid frozen gaps";
    } else if (source.kind === "distribution-triptych/1") {
      const d=source.data;
      const count=(n:any)=>Number.isInteger(n)&&n>=0;
      if (!d || typeof d.column!=="string" || !d.column || !unit(d.units) || !Array.isArray(d.scatter) || !Array.isArray(d.histogram)) return "invalid frozen distribution";
      if (d.scatter.some((p:any)=>!p||!finite(p.x)||!finite(p.y))) return "invalid scatter";
      if (d.histogram.some((b:any)=>!b||!finite(b.x0)||!finite(b.x1)||b.x0>=b.x1||!count(b.count))) return "invalid histogram";
      if (!count(d.non_null_count)||!count(d.scatter_original_count)||d.scatter_original_count!==d.non_null_count||d.scatter.length>d.non_null_count||d.histogram.reduce((n:number,b:any)=>n+b.count,0)!==d.non_null_count) return "invalid distribution population";
      if (d.kde==null ? typeof d.kde_not_applicable_reason!=="string"||!d.kde_not_applicable_reason : !Array.isArray(d.kde)||!d.kde.length||d.kde.some((p:any)=>!p||!finite(p.x)||!finite(p.y)||p.y<0)) return "invalid KDE";
    } else if (source.kind === "scientific") {
      const p = source.presentation, data = source.series_data;
      if (!p || !data || !Array.isArray(p.series) || !p.series.length || !Array.isArray(p.axes)) return "invalid chart descriptor";
      if (!p.axes.some((a: any) => a?.orientation === "x" && ["time", "linear"].includes(a.scale)) || !p.axes.some((a: any) => a?.orientation === "y" && a.scale === "linear")) return "unsupported chart axis scale";
      const ids = p.series.map((s: any) => s?.id);
      if (ids.some((id: any) => typeof id !== "string" || !id || id === "t") || new Set(ids).size !== ids.length || Object.keys(data).some(id => !ids.includes(id))) return "invalid chart series IDs";
      for (const s of p.series) {
        if (!s.label || !unit(s.units) || !Array.isArray(data[s.id])) return "invalid chart series";
        const ts = new Set<number>();
        for (const point of data[s.id]) {
          if (!point || !finite(point.t) || (point.y !== null && !finite(point.y)) || ts.has(point.t)) return "invalid or duplicate chart points";
          ts.add(point.t);
        }
      }
      if (!buildChartViewModel(p, data).ok) return "invalid chart descriptor";
    } else return "unknown shared chart";
  }
  if (section.shared_table) {
    if (section.kind !== "html_table") return "table kind mismatch";
    const t = section.shared_table;
    if (!Array.isArray(t.columns) || !t.columns.length || !Array.isArray(t.rows)) return "invalid table shape";
    const ids = t.columns.map((c: any) => c?.id);
    if (ids.some((id: any) => typeof id !== "string" || !id) || new Set(ids).size !== ids.length) return "invalid table column IDs";
    if (t.columns.some((c: any) => typeof c.label !== "string" || !c.label || !unit(c.units) || (c.precision != null && (!Number.isInteger(c.precision) || c.precision < 0 || c.precision > 100)))) return "invalid table descriptors";
    for (const row of t.rows) {
      if (!row || Array.isArray(row) || typeof row !== "object" || Object.keys(row).length !== ids.length || Object.keys(row).some(k => !ids.includes(k))) return "row/header identity differs";
      if (Object.values(row).some(v => v != null && !["string", "boolean", "number"].includes(typeof v) || typeof v === "number" && !Number.isFinite(v))) return "invalid table cell";
      if (t.columns.some((c: any) => c.type === "number" && row[c.id] != null && !finite(row[c.id]))) return "non-numeric cell in numeric column";
    }
  }
  if (section.shared_heatmap) {
    if (section.kind !== "html_heatmap") return "heatmap kind mismatch";
    const {descriptor: d, matrix: m} = section.shared_heatmap;
    if (!d || !m || !unit(d.units) || !["sequential", "diverging", "categorical"].includes(d.palette) || !["distinct", "absent"].includes(d.null_policy)) return "invalid heatmap policy";
    if (d.color_policy != null && !["missing-share/1", "feature-correlation/1"].includes(d.color_policy)) return "unknown heatmap color policy";
    if (!Array.isArray(m.row_ids) || !Array.isArray(m.column_ids) || !m.row_ids.length || !m.column_ids.length || [...m.row_ids,...m.column_ids].some(id => typeof id !== "string" || !id) || new Set(m.row_ids).size !== m.row_ids.length || new Set(m.column_ids).size !== m.column_ids.length) return "invalid heatmap IDs";
    if (!Array.isArray(m.values) || m.values.length !== m.row_ids.length || m.values.some((row: any) => !Array.isArray(row) || row.length !== m.column_ids.length || row.some((v: any) => v !== null && !finite(v)))) return "invalid heatmap cells";
    if (d.palette === "diverging" && (!finite(d.center) || d.center <= d.domain?.[0] || d.center >= d.domain?.[1])) return "invalid heatmap center";
    if (!buildHeatmapViewModel(d, m).ok) return "invalid heatmap domain";
    if(section.shared_heatmap.render_as==='eda-matrix/1'){const error=validateEdaMatrix(section.shared_heatmap);if(error)return error;}
  }
  return null;
}

export function SharedPrintSection({section, width, layout}: {section: any; width: number; layout?:{pageHeight:number;single:boolean;profileId:string;reportTables?:boolean}}) {
  return <section data-testid="shared-print-section">
    {section.spec?.title && !(layout?.single && section.shared_chart?.kind === "timeseries") ? <h2 style={{fontSize:PRINT_TYPE_SCALE.body,margin:"0 0 8px"}}>{section.spec.title}</h2> : null}
    <SharedPrintBody section={section} width={width} layout={layout} />
  </section>;
}
function SharedPrintBody({section, width, layout}: {section: any; width: number; layout?:{pageHeight:number;single:boolean;profileId:string;reportTables?:boolean}}) {
  if (section.shared_chart?.kind === "forecast/1") return <ForecastChart run={section.shared_chart.data} printLayout={{width,height:layout?.profileId==="figure-landscape"?420:Math.round((layout?.pageHeight||2400)*.375)-2*PRINT_TYPE_SCALE.small*1.25,fontSize:PRINT_TYPE_SCALE.small}}/>;
  if (["eda-cartesian/1","eda-intervals/1"].includes(section.shared_chart?.kind)) return <EdaPlot source={section.shared_chart} width={width} pageHeight={layout?.pageHeight||2400}/>;
  if (section.shared_heatmap?.render_as === 'eda-matrix/1') return <EdaMatrix model={section.shared_heatmap} width={width} pageHeight={layout?.pageHeight||2400}/>;
  if (section.shared_chart?.kind === "cartesian/1") {
    const data=section.shared_chart.data;
    return <PreprocessingChart data={data} width={width} height={Math.round((layout?.pageHeight||2400)*.375/data.panel_count)-100}/>;
  }
  if (section.shared_heatmap?.render_as === "matrix/1") return <PreprocessingMatrix model={section.shared_heatmap} width={width} height={Math.round((layout?.pageHeight||2400)*.375)}/>;
  if (section.shared_chart?.kind === "distribution-triptych/1") {
    return <DistributionTriptych data={section.shared_chart.data} width={width} height={layout ? Math.round(layout.pageHeight*.375) : 900} fontSize={PRINT_TYPE_SCALE.small} id={`print-${section.section_id}`}/>;
  }
  if (section.shared_chart?.kind === "timeseries") {
    const data = section.shared_chart.data;
    return <section data-testid="shared-timeseries" style={{fontSize:PRINT_TYPE_SCALE.small}}>
      {layout ? <div data-testid="science-plot-frame"><TimeSeriesLineChartBody legacyTimeAxis={data.time_axis_policy!=="utc-calendar/1"} axisLabelsOutside data={data} width={width} height={layout.single ? (layout.profileId === "figure-landscape" ? 420 : Math.round(layout.pageHeight * .375)) - 2*PRINT_TYPE_SCALE.small*1.25 : 500} fontSize={PRINT_TYPE_SCALE.small} chartId={`print-${section.section_id}`} /></div> : <TimeSeriesLineChartBody legacyTimeAxis={data.time_axis_policy!=="utc-calendar/1"} axisLabelsOutside data={data} width={width} height={420} fontSize={PRINT_TYPE_SCALE.small} chartId={`print-${section.section_id}`} />}
      <p data-testid="shared-series-legend"><span aria-hidden="true" style={{display:"inline-block",width:64,borderTop:layout?"4px solid var(--chart-brand)":"4px solid var(--chart-blue)",marginRight:12}} />{data.display_name||data.column}</p>
      {!layout && describeCounts(data).map((text, i) => <p key={i} style={{margin:"4px 0"}}>{text}</p>)}
    </section>;
  }
  if (section.shared_chart?.kind === "scientific") {
    const source = section.shared_chart;
    const result = buildChartViewModel(source.presentation, source.series_data);
    if (!result.ok) throw new Error("invalid shared chart");
    return <ScientificChart vm={result.vm} width={layout ? width : width - 100} height={layout?.single ? (layout.profileId === "figure-landscape" ? 420 : Math.round(layout.pageHeight*.375)) - 2*PRINT_TYPE_SCALE.small*1.25 : 500} fontSize={PRINT_TYPE_SCALE.small} chartId={`print-${section.section_id}`} />;
  }
  if (section.shared_table) {
    const source = section.shared_table;
    const result = buildTableViewModel(source, source.rows);
    if (!result.ok || result.vm.ignoredCellCount) throw new Error("invalid shared table");
    if(layout?.reportTables)return <ReportTable source={source} width={width}/>;
    return <ScientificTable vm={result.vm} focusable={false} />;
  }
  if (section.shared_heatmap) {
    const {descriptor, matrix} = section.shared_heatmap;
    const result = buildHeatmapViewModel(descriptor, matrix);
    if (!result.ok) throw new Error("invalid shared heatmap");
    const vm = result.vm;
    const scaleValues = vm.legend.kind === "continuous" ? [descriptor.domain[0], ...(descriptor.center != null ? [descriptor.center] : []), descriptor.domain[1]] : [];
    const scaleColor = (value: number) => descriptor.color_policy ? sourceHeatmapColor(value, descriptor.color_policy) : (() => {
      const probe = buildHeatmapViewModel(descriptor, {row_ids:["legend"],column_ids:["legend"],values:[[value]]});
      if (!probe.ok) throw new Error("invalid legend scale");
      return probe.vm.cells[0].color ?? "transparent";
    })();
    if (!layout) {
    return <section data-testid="shared-heatmap">
      <p>{vm.rowDimension} × {vm.columnDimension}{vm.unitsText ? `, ${vm.unitsText}` : ""}</p>
      <table style={{borderCollapse:"collapse", width:"100%"}}>
        <thead><tr><th scope="col">{vm.rowDimension}</th>{vm.columns.map(c => <th key={c} scope="col">{c}</th>)}</tr></thead>
        <tbody>{vm.rows.map((r, ri) => <tr key={r}><th scope="row">{r}</th>{vm.columns.map((c, ci) => {
          const cell = vm.cells[ri * vm.columns.length + ci];
          const color = descriptor.color_policy ? sourceHeatmapColor(matrix.values[ri][ci], descriptor.color_policy) : cell.color;
          return <td key={c} data-na={cell.isNa ? "true" : undefined} style={{backgroundColor: color ?? "transparent", border:"1px solid #D4D4D4", padding:12}}>{cell.text}</td>;
        })}</tr>)}</tbody>
      </table>
      {vm.legend.kind === "continuous" ? <p data-testid="shared-heatmap-scale"><span aria-hidden="true" style={{display:"inline-block",width:200,height:28,marginRight:12,background:`linear-gradient(to right, ${scaleValues.map(scaleColor).join(", ")})`}} />Шкала: {vm.legend.min}{vm.legend.mid !== null ? ` — ${vm.legend.mid}` : ""} — {vm.legend.max}; {vm.naLabel} — отдельная метка</p> : <p>{vm.legend.entries.map(e => e.label).join("; ")}</p>}
      {vm.clampedCount > 0 && <p>Вне domain: {vm.clampedCount} (зажим)</p>}
    </section>;
    }
    const scale = vm.legend.kind === "continuous" ? <span data-testid="shared-heatmap-scale"><span aria-hidden="true" style={{display:"inline-block",width:200,height:28,marginRight:12,background:`linear-gradient(to right, ${scaleValues.map(scaleColor).join(", ")})`}} />Шкала: {vm.legend.min}{vm.legend.mid !== null ? ` — ${vm.legend.mid}` : ""} — {vm.legend.max}; {vm.naLabel} — отдельная метка</span> : <span>{vm.legend.entries.map(e => e.label).join("; ")}</span>;
    // Fixed readable column bands: same signed domain/NA policy on every page.
    const bandSize=layout ? Math.max(1,Math.floor((width-420)/180)) : vm.columns.length;
    const bands=Array.from({length:Math.ceil(vm.columns.length/bandSize)},(_,i)=>vm.columns.slice(i*bandSize,(i+1)*bandSize));
    return <section data-testid="shared-heatmap">
      <p>{vm.rowDimension} × {vm.columnDimension}{vm.unitsText ? `, ${vm.unitsText}` : ""}</p>
      {bands.map((columns,bi)=><section key={bi} data-testid="science-matrix-band">
      <h3 style={{fontSize:"inherit",margin:"8px 0"}}>{bands.length>1?`Столбцы ${bi*bandSize+1}–${bi*bandSize+columns.length} из ${vm.columns.length}`:null}</h3>
      <table style={{borderCollapse:"collapse", width:"100%",tableLayout:layout?"fixed":undefined}}>
        <thead>{layout&&<tr><th colSpan={columns.length+1}>{scale}</th></tr>}<tr><th scope="col" style={{width:layout?420:undefined}}>{vm.rowDimension}</th>{columns.map(c => <th key={c} scope="col">{c}</th>)}</tr></thead>
        <tbody>{vm.rows.map((r, ri) => <tr key={r}><th scope="row">{r}</th>{columns.map((c, offset) => {
          const ci=bi*bandSize+offset,cell = vm.cells[ri * vm.columns.length + ci];
          const color = descriptor.color_policy ? sourceHeatmapColor(matrix.values[ri][ci], descriptor.color_policy) : cell.color;
          return <td key={c} data-na={cell.isNa ? "true" : undefined} style={{backgroundColor: color ?? "transparent", border:"1px solid #D4D4D4", padding:12}}>{cell.text}</td>;
        })}</tr>)}</tbody>
      </table></section>)}
      {!layout&&<p>{scale}</p>}
      {vm.clampedCount > 0 && <p>Вне диапазона шкалы: {vm.clampedCount} (цвет ограничен границами шкалы)</p>}
    </section>;
  }
  throw new Error("unsupported shared section");
}

/** Local print CSS only; source components retain their screen defaults. */
export const SHARED_PRINT_CSS = `
.svis-print{font-size:${PRINT_TYPE_SCALE.body}px;line-height:1.25;color:#171717}
.svis-print figure,.svis-print p{margin:0 0 8px}
.svis-print .sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.svis-print table{border-collapse:collapse;width:100%;font-size:inherit}
.svis-print th,.svis-print td{border:1px solid #D4D4D4;padding:10px 12px;overflow-wrap:anywhere}
.svis-print th{text-align:left;font-weight:600;background-color:#FAFAFA}
.svis-print [data-na=true],.svis-print .svis-na{background:#E5E7EB;color:#404040}
.svis-print .svis-axis-title-y{writing-mode:horizontal-tb!important;transform:none!important}
.svis-print .svis-chart-legend{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:24px}
.svis-print .svis-chart-legend li{display:flex;gap:12px;align-items:center}
.svis-print .svis-chart-legend [data-testid=legend-swatch]{display:inline-block;width:64px;height:8px}
`;

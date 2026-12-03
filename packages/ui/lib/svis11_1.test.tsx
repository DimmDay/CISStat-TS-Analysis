import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {DEMO_DATASETS} from './demoDatasets';
import {computeUtcTicks} from '../components/TimeSeriesLineChart';
import {ScienceSheetContents} from '../print/scienceSheet';
import {validateSharedSection} from '../print/sharedPrintPresenter';

test('all four UI demo generators match reviewed server bytes and forecast author declaration',()=>{
 const catalog=JSON.parse(readFileSync('apps/api/data/demo_catalog.json','utf8'));
 expect(catalog.datasets.map((r:any)=>r.id)).toEqual(DEMO_DATASETS.map(d=>d.id));
 for(const d of DEMO_DATASETS){const entry=catalog.datasets.find((r:any)=>r.id===d.id);expect(createHash('sha256').update(d.generateCsv()).digest('hex')).toBe(entry.sha256);}
 expect(catalog.datasets[0].columns.value).toEqual({display_name:'Синтетический показатель',units:'усл. ед.'});
});
test('demo CSV identity survives UTC, Moscow and DST-observing host timezones',()=>{
 for(const TZ of ['UTC','Europe/Moscow','America/New_York']){
  const result=spawnSync(process.execPath,['scripts/svis11_1/demo_catalog.cjs','--check'],{env:{...process.env,TZ},encoding:'utf8'});
  expect(result.stderr).not.toContain('Demo catalog drift');expect(result.status).toBe(0);
 }
});
test('calendar ticks are aligned to UTC January rather than drifting across leap years',()=>{
 const start=Date.UTC(2013,0,1),end=Date.UTC(2025,5,1),ticks=computeUtcTicks(start,end);
 expect(ticks.length).toBeGreaterThan(3);expect(ticks.length).toBeLessThanOrEqual(7);
 for(const t of ticks){const d=new Date(t);expect([d.getUTCMonth(),d.getUTCDate(),d.getUTCHours()]).toEqual([0,1,0]);expect(t).toBeGreaterThanOrEqual(start);expect(t).toBeLessThanOrEqual(end);}
});
test('calendar month ticks include the real leap February with proportional intervals',()=>{
 const ticks=computeUtcTicks(Date.UTC(2024,0,1),Date.UTC(2024,5,1));
 expect(ticks).toEqual(Array.from({length:6},(_,m)=>Date.UTC(2024,m,1)));
 expect(ticks[2]-ticks[1]).toBe(29*86400000);
 expect(computeUtcTicks(0,0)).toEqual([0]);expect(computeUtcTicks(NaN,1)).toEqual([]);
});
function sheet(policy?:string){
 const snapshot:any={print:{profile_id:'a4-portrait'},platform_notice:{text:'NOTICE'},display:{title:'График'},method:{method:'timeseries_points',parameters:{}},times:{computed_at:null,captured_at:'2026-12-03T11:57:00Z',render_requested_at:'2026-12-03T11:58:00Z'},science_metadata:{caption_policy:policy,dataset:{name:'demo.csv',source_kind:'demo'},subject:{name:'value',display_name:'Синтетический показатель',units:[{value:'усл. ед.',reason:null}]},coverage:{},timing:{prepared_at:'2026-12-03T11:56:00Z'}},warnings:[],sampling:{}};
 return renderToStaticMarkup(<ScienceSheetContents snapshot={snapshot} pageIndex={1} pageCount={1} documentMode={false}>GRAPH</ScienceSheetContents>);
}
test('new raw-observation caption distinguishes prepared/captured/print and retains column ID',()=>{
 const html=sheet('svis11.1/1');
 expect(html).toContain('Представление сформировано:');expect(html).toContain('11:56');
 expect(html).toContain('Синтетический показатель');expect(html).toContain('value');
 expect(html).not.toContain('Расчёт: время не зафиксировано');
 expect(html).toContain('Результат зафиксирован:');expect(html).toContain('Печать запрошена:');
});
test('historical science caption does not acquire current policy or prepared time',()=>{
 const html=sheet();expect(html).toContain('Расчёт: время не зафиксировано');expect(html).not.toContain('Представление сформировано:');expect(html).not.toContain('11:56');
});
test('frozen timeseries rejects an unknown axis policy or a non-text label before SSR',()=>{
 const section:any={kind:'recharts_svg',shared_chart:{kind:'timeseries',data:{column:'value',points:[{t:0,y:1}],units:{value:'усл. ед.',reason:null},time_axis_policy:'utc-calendar/1',display_name:'Показатель'}}};
 expect(validateSharedSection(section)).toBeNull();
 section.shared_chart.data.time_axis_policy='guess';expect(validateSharedSection(section)).toBe('invalid frozen timeseries presentation policy');
 section.shared_chart.data.time_axis_policy='utc-calendar/1';section.shared_chart.data.display_name={};expect(validateSharedSection(section)).toBe('invalid frozen timeseries presentation policy');
});

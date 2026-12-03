"""Synthetic frozen facts through the REAL Python bridge; no scientific session."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from apps.api.print_presenter import prepare_shared_snapshot
from apps.api.print_render_payload import build_render_payload, section_content_from_visual_result, section_content_from_snapshot_self
from apps.api.passport_documents import build_passport_print_snapshot, build_passport_comparison_print_snapshot


def fixtures():
    old = json.loads((ROOT / 'tests/fixtures/pgv_png_ssr/upload.chart.series.json').read_text(encoding='utf-8'))
    base = deepcopy(old['snapshot']); base['print']['profile_id'] = 'a4-portrait'
    base['display']['subtitle'] = None
    sections = []
    def make(name, kind, data, *, view_id=None, selection=None):
        snap = deepcopy(base); section = deepcopy(base['display']['sections'][0])
        section.update(section_id=name, renderer_kind=kind, title=name, table_headings={'row':['old'], 'column':['wrong']})
        snap['display']['sections'] = [section]
        if view_id: snap['view_id'] = view_id
        if selection: snap['selection'] = {'values':selection}
        if kind == 'html_heatmap': section['heatmap_scale'] = data['heatmap_scale']
        snap = prepare_shared_snapshot(snap, data)
        content = section_content_from_visual_result(snap, {'payload':{'data':data}})
        payload = build_render_payload(snap, content, request_id='svis10-'+name)
        sections.append((snap['display']['sections'][0], payload['sections'][0]))
        return payload
    units = {'value':'кг', 'reason':None}
    dates = [1577836800000 + i*86400000 for i in range(6)]
    ts = {'column':'Масса','date_column':'date','units':units,'points':[{'t':t,'x':f'2020-01-0{i+1}','y':i-2} for i,t in enumerate(dates) if i!=2], 'gaps':[{'prev_t':dates[1],'next_t':dates[3],'missing_count':1}], 'original_count':6,'sampled':False,'sampling_method':None,'was_resorted':False}
    line = make('timeseries','recharts_svg',{'shared_chart':{'kind':'timeseries','data':ts}})
    yield 'timeseries', line
    figure = deepcopy(line); figure['snapshot']['print']['profile_id'] = 'figure-landscape'
    yield 'figure', figure
    landscape = deepcopy(line); landscape['snapshot']['print']['profile_id'] = 'a4-landscape'
    yield 'landscape', landscape
    unknown = deepcopy(line)
    u = {'value':None, 'reason':'unknown'}
    unknown['sections'][0]['shared_chart']['data']['units'] = deepcopy(u)
    unknown['snapshot']['display']['sections'][0]['shared_chart']['data']['units'] = deepcopy(u)
    unknown['snapshot']['display']['sections'][0]['axes'][1]['units'] = deepcopy(u)
    unknown['snapshot']['display']['sections'][0]['units'] = [deepcopy(u)]
    unknown['sections'][0]['spec']['axes'][1]['units'] = deepcopy(u)
    unknown['sections'][0]['spec']['units'] = [deepcopy(u)]
    yield 'unknown-units', unknown
    yield 'table', make('table','html_table',{'columns':['date','value','factor','country'],'column_specs':[{'id':k,'label':k,'type':'number' if k in ('value','factor') else 'string','units':units if k=='value' else {'value':None,'reason':'not_applicable'},'precision':3 if k=='value' else None,'na_reason':'не измерено'} for k in ('date','value','factor','country')],'rows':[['2020-01-01',0.0008,None,'А'],['2020-01-02',-12.5,0,'Б']], 'notes':['Замороженное ограничение таблицы']})
    yield 'heatmap', make('heatmap','html_heatmap',{'row_headings':['А','Б'],'column_headings':['X','Y','Z'],'cells':[[-0.2,0,None],[0.2,-1,1]],'heatmap_scale':{'domain':[-1,1],'center':0,'palette':'diverging','null_policy':'distinct','color_policy':'feature-correlation/1','units':{'value':None,'reason':'dimensionless'}}})
    pres = {'series':[{'id':'fact','label':'Факт','role':'actual','units':units},{'id':'forecast','label':'Прогноз','role':'forecast','dash':'dash','units':units}], 'axes':[{'orientation':'x','scale':'time','missing_policy':'break','label':'Дата UTC','units':{'value':None,'reason':'not_applicable'}},{'orientation':'y','scale':'linear','label':'Масса','units':units}],'missing_policy':'break'}
    multi = {'kind':'scientific','presentation':pres,'series_data':{'fact':[{'t':t,'y':None if i==2 else i-2} for i,t in enumerate(dates)],'forecast':[{'t':t,'y':i-1} for i,t in enumerate(dates)]}}
    yield 'multi', make('multi','recharts_svg',{'shared_chart':multi,'notes':['Факт и прогноз; пропуск не соединять']})
    mixed = deepcopy(base); mixed['display']['sections'] = [deepcopy(s[0]) for s in sections]
    mixed = prepare_shared_snapshot(mixed,{})
    yield 'mixed', build_render_payload(mixed,{c['section_id']:c for _,c in sections},request_id='svis10-mixed')
    records = [{'schema_version':'pgv.passport_history/1','snapshot_ref':'rs-svis10-'+str(i),'content_status':'missing','stage':'start','reason':'synthetic content gap'} for i in range(2)]
    records.insert(0, {'schema_version':'pgv.passport_history/1','snapshot_ref':'rs-svis10-full','content_status':'present','stage':'validation','passport_schema_version':'passport/1.2','passport':{'basic_stats':{f'metric_{i:03d}':i+0.125 for i in range(60)}}})
    p01 = build_passport_print_snapshot('run',records,mode='set',profile_id='a4-portrait',render_requested_at='2026-12-02T09:00:00Z')
    comparison = {'schema_version':'pgv.passport_comparison/1','mode':'explicit_refs','run_id':'run','ordered_refs':[r['snapshot_ref'] for r in records],'path':['start','validation'],'comparisons':[{'from_stage':'start','to_stage':'validation','comparison':{'metrics':{f'metric_{i:03d}':{'v_old':i+1,'v_new':i+2,'delta':1,'delta_pct':None} for i in range(60)},'qualitative_changes':[],'categorical_changes':{},'list_changes':{},'boolean_changes':{},'summary':'Синтетическое сохранённое сравнение'}}],'gaps':[], 'definitions':{'absolute':'delta = new - old','relative':'замороженные значения','zero_denominator_reason':'не определено при нуле','delta_color':'цвет не означает значимость'},'aliases':[],'method_versions':{'engine':{'id':'synthetic','version':'1'},'records':[]},'completeness':'complete','confirmation':None,'checkpoint':None,'context':{'context_id':None,'data_revision':None},'cross_context':False}
    p02 = build_passport_comparison_print_snapshot('run',comparison,profile_id='a4-portrait',render_requested_at='2026-12-02T09:00:00Z')
    for name,snap in [('p01',p01),('p02',p02)]:
        p = build_render_payload(snap,section_content_from_snapshot_self(snap),request_id='svis10-'+name);p['options']={'page_set':True}
        yield name,p
    from apps.api.visual_producers import ADAPTER_SPECS
    selected = ADAPTER_SPECS["eda.feature_select.matrix"].extract({"correlation_matrix":[{"row":"A","column":"A","pearson":1,"spearman":1},{"row":"A","column":"B","pearson":-0.2,"spearman":0.6},{"row":"B","column":"B","pearson":1,"spearman":1}]})
    yield 'spearman', make('spearman','html_heatmap',selected,view_id='eda.feature_select.matrix',selection={'method':'spearman'})
    yield 'legacy', old

if __name__ == '__main__':
    target = Path(sys.argv[1]); target.mkdir(parents=True,exist_ok=True)
    for name,value in fixtures():
        (target/(name+'.json')).write_text(json.dumps(value,ensure_ascii=False,allow_nan=False),encoding='utf-8')

"""Synthetic sources through production builders; no export-time science."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.svis10.fixtures import fixtures as previous
from apps.api.science_sheet import SCIENCE_LAYOUT_VERSION,build_science_metadata
from apps.api.visual_exports import build_visual_print_snapshot,build_print_identity
from apps.api.print_render_payload import build_render_payload,section_content_from_visual_result


def fixtures():
    frozen=dict(previous())
    unit={'value':'кг','reason':None}
    dates=[1262304000000+i*30*86400000 for i in range(180)]
    ts={'column':'Масса','date_column':'Дата','units':unit,'points':[{'t':t,'y':120+i*.4+(i%12)*3} for i,t in enumerate(dates)],'gaps':[], 'input_count':182,'valid_count':180,'selected_count':180,'original_count':180,'observed_start':dates[0],'observed_end':dates[-1], 'sampled':False,'sampling_method':None,'was_resorted':False,'time_kind':'date_only','excluded_bad_date':2}
    artifact=SimpleNamespace(artifact_id='a-fixture',created_at='2026-12-03T08:00:00Z',context_id='ctx-frozen',data_revision=0,refs={'dataset_name':'Наблюдения массы.csv','dataset_source_kind':'file','dataset_id':'d-frozen','dataset_fingerprint':'f'*64,'target_column':'Масса','date_column':'Дата'})
    def make(profile='a4-portrait',screen=(926,354),long=False,sampled=False):
        data={'shared_chart':{'kind':'timeseries','data':deepcopy(ts)}}
        if long:
            data['shared_chart']['data']['column']='Масса исследуемого образца в экспериментальной серии наблюдений'
        if sampled:
            data['shared_chart']['data']['points']=data['shared_chart']['data']['points'][::3]
            data['shared_chart']['data'].update(sampled=True,sampling_method='lttb')
        result={'schema_version':'pgv.visual_result/1','execution':{'result_ref':'vr-svis11-frozen','computed_at':None,'computed_at_reason':'producer_not_reported'},'parameters':{'origin':'upload','method':'timeseries_points','parameters':{'selected_column':data['shared_chart']['data']['column']}},'sampling':{'applicable':True,'mode':'downsampled' if sampled else 'full'},'units':[unit],'payload':{'data':data,'digest':'f'*64},'warnings':[]}
        identity=build_print_identity(view_id='upload.chart.series',result_ref='vr-svis11-frozen',result_digest='f'*64,screen_svg_sha256=None,profile_id=profile,selection={},renderer_env_digest='env',caption_facts=artifact.refs)
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{screen[0]}" height="{screen[1]}"><path d="M0 10L50 20"/></svg>'
        with patch('apps.api.research_runs.get_research_run_store',return_value=SimpleNamespace(get_run=lambda _:SimpleNamespace(context_id='ctx-frozen',data_revision=0,target_column='Масса'))):
            snap=build_visual_print_snapshot('run',date_column='Дата',site_view_id='upload.chart.series',result_artifact=artifact,result_payload=result,profile_id=profile,screen_svg=svg,render_requested_at='2026-12-03T09:00:00Z',print_identity=identity)
        return build_render_payload(snap,section_content_from_visual_result(snap,result),request_id='svis11-'+profile)
    yield 'timeseries',make()
    yield 'large-screen',make(screen=(1848,720))
    yield 'long-fields',make(long=True)
    yield 'sampled',make(sampled=True)
    yield 'landscape',make('a4-landscape')
    yield 'figure',make('figure-landscape')
    for name in ('table','heatmap','multi','mixed','unknown-units'):
        p=deepcopy(frozen[name]);snap=p['snapshot'];snap['print']['layout_version']=SCIENCE_LAYOUT_VERSION
        s=p['sections'][0]
        if name=='table':
            s['shared_table']['columns'][2]['units']={'value':'%','reason':None}
            rows=s['shared_table']['rows'];s['shared_table']['rows']=[{**rows[i%2],'country':f'строка_{i:03d}'} for i in range(95)]
            snap['display']['sections'][0]['shared_table']=deepcopy(s['shared_table'])
        if name=='heatmap':
            matrix=s['shared_heatmap']['matrix'];matrix['column_ids']=[f'Признак {i:02d}' for i in range(24)]
            matrix['values']=[[[-.2,0,None,.2,-1,1][i%6] for i in range(24)] for _ in matrix['row_ids']]
            snap['display']['sections'][0]['shared_heatmap']=deepcopy(s['shared_heatmap'])
        data={'shared_chart':s.get('shared_chart')} if s.get('shared_chart') else {'rows':s['shared_table']['rows']} if s.get('shared_table') else {'row_headings':s['shared_heatmap']['matrix']['row_ids'],'column_headings':s['shared_heatmap']['matrix']['column_ids']}
        snap['science_metadata']=build_science_metadata(snap,data,artifact.refs)
        p['options']={'page_set':True};yield name,p
    yield 'p01',frozen['p01'];yield 'p02',frozen['p02']
    yield 'legacy',frozen['legacy']
    # frozen SVIS-10 v2: no new layout marker or fabricated source facts.
    yield 'legacy-v2',frozen['timeseries']

if __name__=='__main__':
    target=Path(sys.argv[1]);target.mkdir(parents=True,exist_ok=True)
    for name,p in fixtures():(target/(name+'.json')).write_text(json.dumps(p,ensure_ascii=False,allow_nan=False),encoding='utf-8')

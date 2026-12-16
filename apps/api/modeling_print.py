"""Pure display projection of frozen modeling responses; no session reads or fitting."""
from copy import deepcopy
import json
from apps.api.preprocessing_scenes import DIM, UNKNOWN, _time

VERSION = 'pgv.modeling_print/1'
STAGES = {'candidate_generation':'Кандидаты', 'tuning':'Тюнинг', 'comparison':'Сравнение моделей', 'selection':'Выбор модели', 'model_card':'Model Card'}
GROUPS = {'validation':'Валидация','preprocessing':'Предобработка','eda':'EDA'}


def validate_selection(view, selection):
    if 'modeling_tab' in selection and (view!='modeling.backtest.comparison' or selection['modeling_tab']!='metrics'):
        raise ValueError('invalid_selection: неизвестное представление сравнения')
    for key, values in {'diagnostic_filter':{'all','pass','warning','fail'},'baseline_filter':{'all','eligible','risk'},'availability_filter':{'all','production','runnable'},'level_filter':{'all','RECOMMENDED','CONDITIONALLY_APPLICABLE','NOT_RECOMMENDED','NOT_APPLICABLE'}}.items():
        if key in selection and selection[key] not in values:raise ValueError('invalid_selection: неизвестный фильтр моделирования')
    if 'modeling_stage' in selection:
        if view != 'modeling.workflow.overview' or selection['modeling_stage'] not in STAGES:
            raise ValueError('invalid_selection: неизвестная остановка моделирования')
    if 'node_filter' in selection and (view != 'modeling.traceability.cards' or selection['node_filter'] not in GROUPS):
        raise ValueError('invalid_selection: неизвестная вкладка трассируемости')


def _cell(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True) if isinstance(value,(dict,list)) else value


def table(rows, title, section_id='modeling-result'):
    fields=list(dict.fromkeys(k for row in rows for k in row)) or ['field','value']
    columns=[{'id':k,'label':k,'type':'unknown','units':UNKNOWN if k in ('mae','rmse') else DIM,'precision':None,'na_reason':'нет в сохранённом ответе'} for k in fields]
    return {'section_id':section_id,'renderer_kind':'html_table','title':title,'axes':[],'units':[DIM], 'legend_ordering':[], 'table_headings':{'row':[fields[0]],'column':fields[1:]}, 'heatmap_scale':None,
            'shared_table':{'columns':columns,'rows':[{k:_cell(row.get(k)) for k in fields} for row in rows], 'caption':None,'denominators':[]}}


def _leaves(value, path=''):
    if isinstance(value,dict) and value:
        return [r for k,v in value.items() for r in _leaves(v,f'{path}.{k}' if path else k)]
    if isinstance(value,list) and value:
        return [r for i,v in enumerate(value) for r in _leaves(v,f'{path}[{i}]')]
    return [{'field':path,'value':_cell(value)}]


def apply_legacy_snapshot(snapshot, data, view, selection):
    validate_selection(view,selection)
    source=data.get('modeling_source')
    if not isinstance(source,dict) or source.get('version')!=VERSION or not isinstance(source.get('response'),dict) or not isinstance(source.get('params'),dict):
        raise ValueError('source_unavailable: откройте результат моделирования заново')
    response=deepcopy(source['response']);params=source['params'];title=None;rows=None;projected=None
    if view=='modeling.traceability.cards' and 'node_filter' in selection:
        group=selection['node_filter'];title='Моделирование: трассируемость — '+GROUPS[group]
        rows=[n for n in (response.get('traceability') or {}).get('nodes',[]) if n.get('group')==group]
    elif view=='modeling.workflow.overview' and 'modeling_stage' in selection:
        stage=selection['modeling_stage']
        if params.get('modeling_stage')!=stage:
            raise ValueError('source_unavailable: сохранённый ответ относится к другой остановке')
        if stage=='candidate_generation':
            mode=selection.get('availability_filter','runnable')
            candidates=response.get('catalog' if mode in ('all','production') else 'candidates') or []
            candidates=[c for c in candidates if (mode!='production' or c.get('platform_status')=='ready') and (mode!='runnable' or 'backtest' in c.get('available_actions',[])) and selection.get('level_filter','all') in ('all',c.get('level'))]
            response={'candidates':candidates,'statistics':response.get('statistics'),'spec_version':response.get('spec_version')}
        ranking=response.get('ranking') or (response.get('comparison') or {}).get('ranking')
        if ranking is not None:
            def visible(r):
                return (selection.get('family_filter','all') in ('all',r.get('family_id')) and
                        selection.get('diagnostic_filter','all') in ('all',(r.get('diagnostics') or {}).get('overall_status')) and
                        selection.get('applicability_filter','all') in ('all',r.get('applicability_level')) and
                        (selection.get('baseline_filter','all')=='all' or bool(r.get('baseline_eligible'))==(selection['baseline_filter']=='eligible')))
            if 'ranking' in response:response['ranking']=[r for r in ranking if visible(r)]
            else:response['comparison']['ranking']=[r for r in ranking if visible(r)]
        title='Моделирование: '+STAGES[stage];rows=_leaves(response)
        snapshot['method']['method']='modeling_'+stage
        if stage=='candidate_generation':
            rows=response['candidates']
        if stage in ('comparison','selection'):
            comparison=response.get('comparison') or response
            ranking=comparison.get('ranking') or []
            ranked=[{'rank':r.get('rank'),'model_name':r.get('model_name'),'family':r.get('family_id'),
                     'applicability':r.get('applicability_level'),**{k:(r.get('metrics') or {}).get(k) for k in ('rmse','mase')},
                     'score':r.get('weighted_score'),'fold_stability':r.get('fold_stability'),
                     'diagnostics':r.get('diagnostics'),'baseline':r.get('baseline_comparison'),
                     'baseline_eligible':r.get('baseline_eligible')} for r in ranking]
            projected=[table(ranked,title,'modeling-ranking')]
            if stage=='comparison':
                corr=comparison.get('error_correlation') or {};ids=corr.get('model_ids') or []
                matrix=[{'model':name,**{f'c{j}':(corr.get('values') or [])[i][j] for j in range(len(ids))}} for i,name in enumerate(ids)]
                section=table(matrix,'Корреляция точно совмещённых OOF-ошибок','modeling-error-correlation')
                for column in section['shared_table']['columns']:
                    if column['id'].startswith('c') and column['id'][1:].isdigit():column['label']=ids[int(column['id'][1:])]
                section['table_headings']['column']=ids or ['value']
                projected.append(section)
            else:
                projected.append(table(_leaves({'analysis':response.get('analysis'),'selection':response.get('selection')}),'Основания и результат выбора','modeling-selection-analysis'))
            snapshot['science_metadata']['notes'] += ['Условия и происхождение: '+json.dumps({k:comparison.get(k) for k in ('comparison_signature','cohort_id','mase_context','warnings','execution_scope')},ensure_ascii=False)]

    elif view=='modeling.backtest.comparison' and selection.get('modeling_tab')=='metrics':
        models=data.get('models') or []
        models=sorted(models,key=lambda m:(m.get('metrics',{}).get('mase') is None,m.get('metrics',{}).get('mase') or 0))
        rows=[{'model':m.get('model_name') or m['model_id'],**{k:(m.get('metrics') or {}).get(k) for k in ('mae','rmse','mape','mase')}} for m in models]
        snapshot['display']['sections']=(snapshot['display'].get('sections') or [])+[table(rows,'Полные названия и метрики','modeling-comparison-metrics')]
        snapshot['display']['presentation_version']='pgv.modeling_scene/1'
        snapshot['science_metadata']['coverage']['displayed_rows']=len(rows)
        snapshot['science_metadata']['notes'].append('MASE: меньше — лучше; модели без MASE показаны в таблице с NA. Диагностика не входит в score.')
        rows=None
    elif view=='modeling.backtest.oof' and 'model' in selection:
        models=response.get('backtests') or (response.get('artifacts') or {}).get('backtests') or {}
        model=models.get(selection['model'])
        if not isinstance(model,dict):raise ValueError('source_unavailable: выбранная модель отсутствует в сохранённом ответе')
        title='Моделирование: OOF — '+str(model.get('model_name') or selection['model'])
        points=model.get('oof_predictions') or model.get('oof') or [p for f in model.get('folds',[]) for p in f.get('predictions',[])]
        for section in snapshot['display'].get('sections',[]):
            section['legend_ordering']=['Факт (чёрный)', 'Fixed-origin прогноз (синий)']
        coverage=snapshot['science_metadata']['coverage'];coverage['displayed_points']=len(points)
        coverage['selected_rows']=len(points)
        times=[t for point in points if (t:=_time(point.get('label'))) is not None]
        coverage.update(displayed_start=min(times) if times else None,displayed_end=max(times) if times else None)
        if model.get('objective')!='level_forecast':
            params={**params,'modeling_units':UNKNOWN}
        else:
            for section in snapshot['display'].get('sections',[]):
                section['units']=[params.get('modeling_units') or UNKNOWN]
                if len(section.get('axes',[]))>1:section['axes'][1]['units']=params.get('modeling_units') or UNKNOWN
        snapshot['science_metadata']['notes'].append('Модель: '+selection['model']+'; условия: '+json.dumps({k:model.get(k) for k in ('strategy','horizon','n_folds','cohort_id','backtest_run_id')},ensure_ascii=False))
    elif view=='modeling.diagnostics.residuals' and 'model' in selection:
        if response.get('model_id')!=selection['model']:raise ValueError('source_unavailable: диагностика относится к другой модели')
        title='Моделирование: диагностика — '+selection['model'];rows=response.get('diagnostics') or []
    if rows is not None:
        if view in ('modeling.traceability.cards','modeling.workflow.overview'):
            snapshot['display']['presentation_version']='pgv.modeling_scene/1'
        snapshot['display']['sections']=projected or [table(rows,title)]
        snapshot['science_metadata']['coverage']['displayed_rows']=len(rows)
    if title:snapshot['display']['title']=title
    metadata=snapshot['science_metadata'];subject=metadata['subject']
    if params.get('modeling_column'):subject['name']=params['modeling_column']
    if params.get('modeling_date_column'):subject['date_column']=params['modeling_date_column']
    if params.get('modeling_units'):subject['units']=[params['modeling_units']]
    if params.get('modeling_input_rows') is not None:metadata['coverage']['input_rows']=params['modeling_input_rows']
    for field in ('valid_pairs','observed_start','observed_end'):
        if 'modeling_'+field in params:metadata['coverage'][field]=params['modeling_'+field]
    metadata['notes'].append('Представление: '+VERSION+'; выбор: '+json.dumps(selection,ensure_ascii=False,sort_keys=True))
    return snapshot


def apply_snapshot(snapshot, data, view, selection):
    from apps.api.modeling_reports import apply_report
    # Legacy clients without a resolved subview retain their historical projection.
    if not selection and view != "modeling.panel.metrics":
        return apply_legacy_snapshot(snapshot, data, view, selection)
    return apply_report(snapshot, data, view, selection)

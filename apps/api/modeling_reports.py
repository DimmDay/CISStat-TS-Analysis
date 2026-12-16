"""Versioned, pure projections of frozen modeling facts. No fitting or session reads."""
from copy import deepcopy
import csv
import hashlib
import io
import json
import zipfile

REPORT_VERSION = 'pgv.modeling_report/1'
METRICS = ('mae','rmse','mape','mase','smape','rmsse','mape_valid_points','weighted_score','qlike')
MAX_DATA_BYTES = 50 * 1024 * 1024
LABELS = {
    'field':'Показатель', 'value':'Значение', 'model':'Модель', 'model_id':'ID модели',
    'model_name':'Название модели', 'trial':'Испытание', 'n_folds':'Число folds',
    'smape':'sMAPE', 'rmsse':'RMSSE', 'qlike':'QLIKE', 'mape_valid_points':'Точек MAPE', 'weighted_score':'Legacy weighted score',
    'mae':'MAE', 'rmse':'RMSE', 'mape':'MAPE', 'mase':'MASE', 'score':'Итоговый score',
    'rank':'Место', 'family':'Семейство', 'applicability':'Применимость',
    'diagnostics':'Диагностика', 'baseline':'Базовая модель', 'baseline_eligible':'Допуск baseline',
    'fold_stability':'Устойчивость по folds', 'test':'Тест', 'statistic':'Статистика',
    'p_value':'p-value', 'status':'Статус', 'applicable':'Применим',
    'label':'Источник', 'evidence':'Сохранённое основание', 'group':'Этап',
    'family_id':'Семейство', 'message':'Основание применимости', 'blocking_reason':'Причина блокировки',
    'rule_id':'Правило', 'modeling_inputs':'Входы моделирования', 'applicable_if':'Условия применимости',
    'blocking':'Блокирует переход', 'reason':'Пояснение', 'fold':'Fold',
    'train_start':'Начало train', 'train_end':'Конец train', 'test_start':'Начало test',
    'test_end':'Конец test', 'gap':'Зазор', 'entity':'Сущность', 'level':'Применимость',
    'platform_status':'Готовность реализации', 'available_actions':'Доступные действия',
}
FACT_LABELS = {'model_id':'Модель', 'model_name':'Название модели', 'metric':'Критерий оптимизации',
    'best_trial':'Индекс лучшего испытания (с нуля)', 'n_trials':'Выполнено испытаний',
    'grid_size':'Размер исходной сетки', 'truncated':'Сетка сокращена при расчёте',
    'strategy':'Схема валидации', 'objective':'Целевая задача', 'alpha':'Уровень значимости α',
    'n_observations':'Наблюдений', 'residuals_count':'Остатков', 'residuals_source':'Источник остатков',
    'params_source':'Источник параметров', 'backtest_run_id':'Бэктест', 'tuning_id':'Тюнинг',
    'cohort_id':'Когорта', 'duration_ms':'Время расчёта, мс'}


def scalar(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True) if isinstance(value,(dict,list)) else value


def table(section_id, title, rows, fields=None):
    from apps.api.modeling_print import DIM, UNKNOWN
    fields=fields or list(dict.fromkeys(k for row in rows for k in row)) or ['field','value']
    columns=[{'id':k,'label':LABELS.get(k, 'Параметр '+k[6:] if k.startswith('param:') else k),
              'type':'unknown','units':(UNKNOWN if k in ('mae','rmse') else {'value':'%','reason':None} if k in ('mape','smape') else DIM if k in METRICS or k in ('statistic','p_value','score','fold_stability','c0') or k.startswith('c') and k[1:].isdigit() else {'value':None,'reason':'not_applicable'}),
              'precision':None,'na_reason':'не определено в сохранённом результате'} for k in fields]
    return {'section_id':section_id,'renderer_kind':'html_table','title':title,'axes':[],
            'units':[DIM],'legend_ordering':[],'table_headings':{'row':[columns[0]['label']], 'column':[c['label'] for c in columns[1:]]},
            'heatmap_scale':None,'shared_table':{'columns':columns,
            'rows':[{k:scalar(row.get(k)) for k in fields} for row in rows],
            'caption':None,'denominators':[]}}


def leaves(value, path=''):
    if isinstance(value,dict) and value:
        return [row for k,v in value.items() for row in leaves(v,f'{path}.{k}' if path else k)]
    if isinstance(value,list) and value:
        return [row for i,v in enumerate(value) for row in leaves(v,f'{path}[{i}]')]
    return [{'field':FACT_LABELS.get(path,path or 'Результат'),'value':scalar(value)}]


def facts(response, keys):
    return [{'field':FACT_LABELS.get(k,k),'value':scalar(response[k])} for k in keys if k in response]


def selected_response(view, response, selection):
    """Same selection for print/CSV; JSON retains the complete frozen response."""
    response=deepcopy(response)
    if view=='modeling.traceability.cards':
        response['traceability']={**(response.get('traceability') or {}),'nodes':[
            n for n in (response.get('traceability') or {}).get('nodes',[]) if n.get('group')==selection.get('node_filter')]}
    if view=='modeling.workflow.overview':
        if selection.get('modeling_stage')=='candidate_generation':
            mode=selection.get('availability_filter','runnable')
            response['candidates']=[c for c in response.get('catalog' if mode in ('all','production') else 'candidates',[]) if
                (mode!='production' or c.get('platform_status')=='ready') and
                (mode!='runnable' or 'backtest' in c.get('available_actions',[])) and
                selection.get('level_filter','all') in ('all',c.get('level'))]
        comparison=response.get('comparison') if isinstance(response.get('comparison'),dict) else response
        if isinstance(comparison.get('ranking'),list):
            comparison['ranking']=[r for r in comparison['ranking'] if
                selection.get('family_filter','all') in ('all',r.get('family_id')) and
                selection.get('diagnostic_filter','all') in ('all',(r.get('diagnostics') or {}).get('overall_status')) and
                selection.get('applicability_filter','all') in ('all',r.get('applicability_level')) and
                (selection.get('baseline_filter','all')=='all' or bool(r.get('baseline_eligible'))==(selection['baseline_filter']=='eligible'))]
            # Match the matrix to the filtered ranking, preserving its recorded order.
            corr=comparison.get('error_correlation') or {}; ids=corr.get('model_ids') or []
            shown={r.get('model_id') for r in comparison['ranking']}
            if ids:
                indices=[i for i,m in enumerate(ids) if m in shown]
                corr['values']=[[corr['values'][i][j] for j in indices] for i in indices]
                corr['model_ids']=[ids[i] for i in indices]
    return response


def report_sections(view, response, selection, data):
    r=selected_response(view,response,selection)
    if view=='modeling.traceability.cards':
        return [table('report-trace','Сохранённые источники и их состояние',(r.get('traceability') or {}).get('nodes',[]),
                      ['label','group','status','evidence','blocking','modeling_inputs'])]
    if view=='modeling.workflow.overview':
        stage=selection.get('modeling_stage')
        if stage=='candidate_generation':
            return [table('report-candidates','Каталог выбранных кандидатов',r.get('candidates') or [],
                          ['model_id','model_name','family_id','level','platform_status','available_actions','message','blocking_reason','rule_id'])]
        if stage=='tuning':
            trials=[{'trial':i+1, **{'param:'+k:v for k,v in (t.get('params') or {}).items()},
                     **{k:(t.get('metrics') or {}).get(k) for k in METRICS},'n_folds':t.get('n_folds')}
                    for i,t in enumerate(r.get('trials') or [])]
            summary=facts(r,['model_id','model_name','metric','best_trial','n_trials','grid_size','truncated','strategy','objective','duration_ms'])
            summary+=leaves({'Лучшая метрика '+k:v for k,v in (r.get('best_metrics') or {}).items()}) if r.get('best_metrics') else []
            return [table('report-tuning-summary','Результат тюнинга',summary),
                    table('report-tuning-params','Лучшие параметры',leaves(r.get('best_params') or {})),
                    table('report-tuning-trials','Все выполненные испытания',trials),
                    table('report-tuning-folds','Фактические временные folds',r.get('folds') or [],['fold','train_start','train_end','test_start','test_end','gap']),
                    table('report-tuning-conditions','Условия и ограничения',leaves({k:r[k] for k in ('cv_config','preprocessing','warnings','cohort_contract') if k in r}))]
        if stage in ('comparison','selection'):
            comp=r.get('comparison') or r
            ranking=[{'rank':x.get('rank'),'model_name':x.get('model_name') or x.get('model_id'),'family':x.get('family_id'),
                      'applicability':x.get('applicability_level'), **{k:(x.get('metrics') or {}).get(k) for k in METRICS},
                      'score':x.get('weighted_score'),'fold_stability':(x.get('fold_stability') or {}).get('coefficient_of_variation') if isinstance(x.get('fold_stability'),dict) else x.get('fold_stability'),
                      'diagnostics':(x.get('diagnostics') or {}).get('overall_status'),
                      'baseline':(x.get('baseline_comparison') or {}).get('baseline_model_id'), 'baseline_eligible':x.get('baseline_eligible')}
                     for x in comp.get('ranking') or []]
            out=[table('report-ranking','Рейтинг моделей (порядок сохранённого результата)',ranking)]
            evidence=[{'model_name':x.get('model_name') or x.get('model_id'),
                       **{'baseline_'+k:(x.get('baseline_comparison') or {}).get(k) for k in ('metric','baseline_model_id','model_loss','baseline_loss','loss_ratio','relative_improvement','tolerance_ratio')},
                       **{'fold_'+k:(x.get('fold_stability') or {}).get(k) for k in ('mean','std','coefficient_of_variation','top1_rate')},
                       'baseline_note':x.get('baseline_note')}
                      for x in comp.get('ranking') or []]
            out.append(table('report-ranking-evidence','Baseline и устойчивость по folds',evidence))
            if stage=='comparison':
                corr=comp.get('error_correlation') or {};ids=corr.get('model_ids') or []
                rows=[{'model':name,**{f'c{j}':corr['values'][i][j] for j in range(len(ids))}} for i,name in enumerate(ids)]
                t=table('report-correlation','Корреляция точно совмещённых OOF-ошибок',rows)
                for col in t['shared_table']['columns']:
                    if col['id'].startswith('c') and col['id'][1:].isdigit():col['label']=ids[int(col['id'][1:])]
                t['table_headings']['column']=ids or ['Значение'];out.insert(1,t)
            else:
                out.insert(1,table('report-selection','Основания и результат выбора',leaves({k:r.get(k) for k in ('analysis','selection')})))
            # Conditions are page content, not an unbounded repeating footer.
            conditions={k:comp[k] for k in ('comparison_signature','cohort_id','mase_context','warnings','execution_scope','policy') if k in comp}
            if stage=='comparison':
                corr=comp.get('error_correlation') or {}
                conditions['Совмещённых OOF-ошибок']=corr.get('n_points')
                conditions['Неопределимые пары корреляций']=corr.get('unavailable_pairs')
            condition_rows=leaves(conditions)
            active={k:v for k,v in selection.items() if k.endswith('_filter') and v not in ('all',None)}
            condition_rows+=leaves({'Фильтры':active}) if active else [{'field':'Фильтры','value':'Все модели выбранной когорты'}]
            out.append(table('report-comparison-conditions','Условия сопоставимости и оговорки',condition_rows))
            return out
        if stage=='model_card':
            card=deepcopy(r.get('card') or r)
            omitted=[]
            def compact(value,path=''):
                if isinstance(value,dict):
                    out={}
                    for k,v in value.items():
                        if (k in ('oof_predictions','predictions','residuals','forecast','fitted_values') and isinstance(v,list)) or k in ('execution_contract','parameter_signature','oof_signature','residuals_signature','diagnostics_signature','selection_signature','fingerprint','comparison_signature','execution_scope'):
                            omitted.append({'field':path+'.'+k,'value':f'{len(v)} записей — полностью в CSV/JSON' if isinstance(v,list) else 'Техническое поле — полностью в CSV/JSON'})
                        else:out[k]=compact(v,path+'.'+k)
                    return out
                if isinstance(value,list):return [compact(v,path) for v in value]
                return value
            card=compact(card)
            return [table('report-model-card','Карточка выбранной модели',leaves(card)+omitted)]
    if view=='modeling.diagnostics.residuals':
        return [table('report-diagnostics-context','Источник и условия диагностики',facts(r,['model_id','alpha','n_observations','residuals_count','residuals_source','params_source','backtest_run_id','tuning_id','cohort_id'])),
                table('report-diagnostics-tests','Все тесты остатков',r.get('diagnostics') or [],['test','applicable','statistic','p_value','status']),
                table('report-diagnostics-notes','Применимость и пояснения',[{'test':x.get('test'),'applicable_if':x.get('applicable_if'),'reason':x.get('reason')} for x in r.get('diagnostics') or []]),
                table('report-diagnostics-params','Параметры модели и предобработка',leaves({k:r.get(k) for k in ('params','preprocessing')}))]
    if view=='modeling.panel.metrics':
        return [table('report-panel-metrics','Полные метрики по сущностям',[r for r in data.get('rows') or [] if selection.get('entity') in (None,'all',r.get('entity'))])]
    if view=='modeling.backtest.oof':
        models=response.get('backtests') or (response.get('artifacts') or {}).get('backtests') or {}
        m=models.get(selection.get('model'))
        if not isinstance(m,dict):raise ValueError('source_unavailable: выбранная модель отсутствует')
        points=m.get('oof_predictions') or m.get('oof') or [p for f in m.get('folds',[]) for p in f.get('predictions',[])]
        return [table('report-oof-data','Все сохранённые OOF-предсказания',points)]
    if view=='modeling.backtest.comparison':
        rows=[{'model':m.get('model_name') or m['model_id'],**{k:(m.get('metrics') or {}).get(k) for k in METRICS}} for m in data.get('models') or []]
        return [table('modeling-comparison-metrics','Полные названия и метрики',rows,['model',*METRICS])]
    raise ValueError('invalid_selection: неизвестный отчёт Modeling')


def apply_report(snapshot, data, view, selection):
    from apps.api.modeling_print import VERSION, validate_selection, apply_legacy_snapshot
    validate_selection(view,selection)
    source=data.get('modeling_source') or {}
    if source.get('version')!=VERSION or not isinstance(source.get('response'),dict):
        raise ValueError('source_unavailable: откройте результат моделирования заново')
    response=source['response'];params=source.get('params') or {}
    if view=='modeling.workflow.overview' and params.get('modeling_stage')!=selection.get('modeling_stage'):
        raise ValueError('source_unavailable: сохранённый ответ относится к другой остановке')
    if view=='modeling.diagnostics.residuals' and response.get('model_id')!=selection.get('model'):
        raise ValueError('source_unavailable: диагностика относится к другой модели')
    if view in ('modeling.backtest.oof','modeling.backtest.comparison'):
        # Existing graph/metadata stay intact; the companion table gets readable bands.
        snapshot=apply_legacy_snapshot(snapshot,data,view,selection)
        if view.endswith('.oof'):return snapshot
        sections=snapshot['display']['sections'][:1]+report_sections(view,response,selection,data)
    else:
        sections=report_sections(view,response,selection,data)
        stage=selection.get('modeling_stage')
        from apps.api.modeling_print import STAGES, GROUPS
        snapshot['display']['title']='Моделирование: '+(STAGES.get(stage) or GROUPS.get(selection.get('node_filter')) or ('Диагностика — '+str(selection.get('model')) if view.endswith('residuals') else 'Панельные метрики'))
        snapshot['method']['method']='modeling_'+(stage or ('diagnostics' if view.endswith('residuals') else 'report'))
        subject=snapshot['science_metadata']['subject'];coverage=snapshot['science_metadata']['coverage']
        for name,key in [('name','modeling_column'),('date_column','modeling_date_column')]:
            if params.get(key):subject[name]=params[key]
        if params.get('modeling_units'):subject['units']=[params['modeling_units']]
        for field,key in [('input_rows','modeling_input_rows'),('valid_pairs','modeling_valid_pairs'),('observed_start','modeling_observed_start'),('observed_end','modeling_observed_end')]:
            if key in params:coverage[field]=params[key]
    snapshot['display']['sections']=sections
    snapshot['display']['presentation_version']=REPORT_VERSION
    snapshot['science_metadata']['coverage']['displayed_rows']=sum(len(s.get('shared_table',{}).get('rows',[])) for s in sections)
    snapshot['science_metadata']['notes'].append('Полный сохранённый ответ и таблицы доступны в экспорте CSV/JSON. Отчёт не разворачивает технические массивы в печатные строки.')
    return snapshot


def _csv_value(v):
    s='' if v is None else scalar(v)
    if isinstance(s,str) and s.lstrip().startswith(('=','+','-','@','\t','\r')):s="'"+s
    return s


def _csv(columns, rows):
    stream=io.StringIO(newline='');writer=csv.writer(stream)
    writer.writerow([_csv_value(k) for k in columns])
    for row in rows:
        writer.writerow([_csv_value(row.get(k)) for k in columns])
        if stream.tell()>MAX_DATA_BYTES:raise ValueError('export_too_large: CSV превышает бюджет данных')
    return b'\xef\xbb\xbf'+stream.getvalue().encode('utf8')


def _source_rows(v, pointer=''):
    if isinstance(v,dict) and v:
        for k,x in v.items():yield from _source_rows(x,pointer+'/'+str(k).replace('~','~0').replace('/','~1'))
    elif isinstance(v,list) and v:
        for i,x in enumerate(v):yield from _source_rows(x,pointer+'/'+str(i))
    else:yield {'pointer':pointer,'json_type':'null' if v is None else 'boolean' if isinstance(v,bool) else 'number' if isinstance(v,(int,float)) else 'string' if isinstance(v,str) else 'array' if isinstance(v,list) else 'object','value':scalar(v)}


def build_data_bundle(view, data, selection, identity):
    source=data['modeling_source']
    tables=report_sections(view,source['response'],selection,data)
    files={'README.txt':('Сохранённые результаты Моделирования\n\n'
        'tables/*.csv: все строки выбранного представления с фильтрами.\n'
        'source.json: полный сохранённый ответ и параметры; может содержать другие модели.\n'
        'source-values.csv: полный ответ как JSON Pointer / тип / значение, включая пустые структуры.\n'
        'metadata.json: выбор, источник, единицы и описания таблиц. manifest.json: SHA-256 файлов.\n'
        'CSV: UTF-8 BOM, запятая, стандартные кавычки. Null — пустая ячейка; типы указаны в source-values.csv.\n'
        'Строки, похожие на формулы электронных таблиц, начинаются с добавленного апострофа.\n'
        'Исходный текст и точные значения без округления сохранены в JSON.\n'
        'Экспорт не запускает обучение, диагностику или пересчёт метрик.\n').encode('utf8')}
    encode=lambda v:json.dumps(v,ensure_ascii=False,allow_nan=False,indent=2).encode('utf8')
    files['source.json']=encode(source)
    if len(files['source.json'])>MAX_DATA_BYTES:raise ValueError('export_too_large: JSON превышает бюджет данных')
    files['source-values.csv']=_csv(['pointer','json_type','value'],_source_rows(source))
    for t in tables:
        model=t['shared_table'];files['tables/'+t['section_id']+'.csv']=_csv([c['id'] for c in model['columns']],model['rows'])
    files['metadata.json']=encode({'schema_version':'pgv.modeling_data/1','report_version':REPORT_VERSION,
        'view_id':view,'selection':selection,'identity':identity,'tables_scope':'selected view and filters; all rows',
        'source_scope':'complete frozen analytical response (may contain other models)',
        'csv_policy':'UTF-8 BOM; null is blank (type in source-values.csv); formula-like strings prefixed with apostrophe; JSON is exact',
        'tables':[{'filename':'tables/'+t['section_id']+'.csv','title':t['title'],'row_count':len(t['shared_table']['rows']),'columns':t['shared_table']['columns']} for t in tables],
        'data_included':True})
    files['manifest.json']=encode({'schema_version':'pgv.modeling_data_manifest/1','files':[{'filename':name,'sha256':hashlib.sha256(blob).hexdigest(),'size_bytes':len(blob)} for name,blob in files.items()]})
    if sum(map(len,files.values()))>MAX_DATA_BYTES:raise ValueError('export_too_large: полный экспорт данных превышает 50 MiB')
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name,blob in files.items():
            info=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,blob)
    return out.getvalue()


def validate_report(snapshot):
    from pathlib import Path
    catalog=json.loads((Path(__file__).resolve().parents[2]/'config/modeling_print_scenes.json').read_text())
    selection=(snapshot.get('selection') or {}).get('values') or {}
    matches=[s for s in catalog['reports'] if s['view_id']==snapshot.get('view_id') and
        (s['selection_key'] is None or s['tab']=='*' and isinstance(selection.get(s['selection_key']),str) and bool(selection.get(s['selection_key'])) or selection.get(s['selection_key'])==s['tab'])]
    if len(matches)!=1:raise ValueError('unknown modeling report')
    scene=matches[0]
    if [s.get('section_id') for s in snapshot['display'].get('sections') or []]!=scene['section_ids']:
        raise ValueError('incomplete modeling report sections')
    return scene['kinds']

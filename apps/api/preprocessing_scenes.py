"""Pure, response-bound presentations of preprocessing tabs. No science or I/O to sessions."""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
from datetime import datetime, timezone
import json
import math

CATALOG = json.loads((Path(__file__).resolve().parents[2] / 'config/preprocessing_print_scenes.json').read_text(encoding='utf8'))
VERSION = CATALOG['version']
SOURCE_VERSION = 'pgv.preprocessing_source/1'
DIM = {'value': None, 'reason': 'dimensionless'}
UNKNOWN = {'value': None, 'reason': 'unknown'}
COLORS = ['#176b92', '#b15316', '#497d34', '#8a4c99', '#a3324a', '#536475']
STOP_LABELS = dict(missing='Пропуски', outliers='Выбросы', regularity='Регулярность оси', decomposition='Декомпозиция', variance_stab='Стабилизация дисперсии', smoothing='Сглаживание ряда', stationarity='Стационарность', spectral='Спектральный анализ', feature_eng='Генерация признаков', scaling='Масштабирование')
LABELS = {'column':'Признак','name':'Название','method':'Метод','label':'Метод','available':'Доступен','reason':'Причина','parameter_label':'Параметры','correlation':'Корреляция','roughness_reduction_pct':'Снижение шероховатости, %','high_frequency_reduction_pct':'Снижение ВЧ, %','variance_retained_pct':'Сохранённая дисперсия, %','residual_ljung_box_pvalue':'Ljung–Box p','lag':'Лаг','value':'Значение','before':'До','after':'После','metric':'Показатель','stage':'Этап','missing_count':'Пропусков','missing_pct':'Пропуски, %','non_missing_count':'Валидных','total_count':'Всего','recommended_strategy':'Рекомендация','outlier_count':'Выбросов','outlier_pct':'Выбросы, %','sample_size':'Валидных','bounds':'Границы','count':'N','min':'min','q1':'Q1','median':'Медиана','q3':'Q3','max':'max','mean':'Среднее','period':'Период','power_share':'Доля мощности','prominence':'Выраженность','confirmed':'Подтверждён','calendar_hint':'Календарь','harmonic_of':'Гармоника','rank':'Ранг','family':'Семейство','formula':'Формула','lookback':'Lookback','known_in_advance':'Известен заранее','coverage':'Покрытие','x':'Признак X','y':'Признак Y','delta':'Δ','note':'Примечание','statistic':'Статистика','pvalue':'p-value','null_hypothesis':'H0','decision':'Решение','test':'Тест','group':'Группа','observations':'Наблюдений','gap_count':'Разрывов','duplicate_count':'Дубликатов','sort_violations':'Нарушений порядка','missing_period_count':'Пропущено периодов','inferred_frequency':'Частота','modal_interval':'Модальный интервал'}


def scene_for(view_id, tab):
    found = [s for s in CATALOG['scenes'] if s['view_id'] == view_id and s['tab'] == tab]
    if len(found) != 1:
        raise ValueError('invalid_selection: неизвестная вкладка Предобработки')
    return found[0]


def capture_params(session, view_id, params):
    out = dict(params or {})
    matches = [s for s in CATALOG['scenes'] if s['view_id'] == view_id]
    if not matches:
        return out
    out['preprocessing_source_version'] = SOURCE_VERSION
    out.setdefault('preprocessing_source_id', 'regularity-timeline' if view_id=='preprocessing.regularity.gap_map' else matches[0]['source'])
    if getattr(session, 'date_column', None):
        out['date_column'] = session.date_column
    frame = getattr(session, 'dataframe', None)
    if frame is not None:
        out['input_rows'] = len(frame)
        date_column=out.get('date_column')
        value_column=out.get('column') or out.get('value_column') or getattr(session,'target_column',None)
        if date_column in frame.columns:
            import pandas as pd
            dates=pd.to_datetime(frame[date_column],errors='coerce',utc=True)
            valid=dates.notna()
            if value_column in frame.columns:
                numeric=pd.to_numeric(frame[value_column],errors='coerce')
                valid &= numeric.notna() & numeric.map(lambda v: _num(v))
            chosen=dates[valid]
            out['valid_pairs']=int(valid.sum())
            out['observed_start']=int(chosen.min().timestamp()*1000) if len(chosen) else None
            out['observed_end']=int(chosen.max().timestamp()*1000) if len(chosen) else None

    return out


def frozen_source(data, scene):
    source = data.get('preprocessing_source')
    if not isinstance(source, dict) or source.get('version') != SOURCE_VERSION or source.get('source_id') != scene['source'] or not isinstance(source.get('response'), dict):
        raise ValueError('source_unavailable: откройте вкладку заново — сохранённый ответ этой вкладки недоступен')
    return source


def _scalar(v):
    if v is None or isinstance(v, (str, bool, int, float)):
        return v
    return json.dumps(v, ensure_ascii=False, sort_keys=True, allow_nan=False)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _time(v):
    if not isinstance(v, str):
        return v
    try:
        date=datetime.fromisoformat(v.replace('Z', '+00:00'))
        return (date if date.tzinfo else date.replace(tzinfo=timezone.utc)).timestamp()*1000
    except ValueError:
        return None


def sections_for(data, scene):
    """Only project existing facts; no smoothing/FFT/KDE/statistics recomputation."""
    source = frozen_source(data, scene)
    response = source['response']; p = response.get('profile', response); params = source['params']
    unit = response.get('units') or params.get('units') or UNKNOWN
    if not isinstance(unit, dict) or not (unit.get('value') or unit.get('reason')):unit = UNKNOWN
    transformed = response.get('transformed_units') or (DIM if scene['stop'] in ('scaling', 'variance_stab','feature_eng') else unit)
    notes = [x for x in [p.get('reason'), p.get('methodology_note'), p.get('recommendation')] + (p.get('warnings') or []) if isinstance(x, str) and x]
    sections = []

    def base(kind, title):
        return {'section_id':f"preprocessing-{scene['stop']}-{scene['tab']}-{len(sections)+1}", 'renderer_kind':kind,'title':title, 'axes':[], 'units':[deepcopy(unit)], 'legend_ordering':[], 'table_headings':None, 'heatmap_scale':None, 'notes':notes if not sections else []}

    def table(rows, fields=None, title=None):
        rows = [r for r in rows if isinstance(r, dict)]
        fields = fields or list(dict.fromkeys(k for r in rows for k in r)) or ['reason']
        labels = [LABELS.get(k,k) for k in fields]
        cells = [{k:_scalar(r.get(k)) for k in fields} for r in rows]
        section = base('html_table', title or scene['label'])
        section['table_headings']={'row':labels[:1], 'column':labels[1:]}
        section['shared_table']={'columns':[{'id':k,'label':label,'type':'unknown','units':DIM,'precision':None,'na_reason':'нет в сохранённом ответе'} for k,label in zip(fields,labels)],'rows':cells,'caption':None,'denominators':[]}
        sections.append(section)

    def diagnostics():
        if 'diagnostics_before' in p:
            a=p.get('diagnostics_before') or {}; b=p.get('diagnostics_after') or {}
            rows=[{'metric':k,'before':a.get(k),'after':b.get(k)} for k in dict.fromkeys([*a,*b])]
        else:
            rows=[{'metric':k,'value':_scalar(v)} for k,v in p.items() if not isinstance(v,list) and k not in ('methodology_note','recommendation','reason')]
        table(rows, title='Диагностика')

    def chart(rows, x, ys, title=None, *, x_label=None, x_kind='number', y_label=None, kind='line', right=(), references=(), y_unit=None):
        # ys: field -> displayed label. Null values remain gaps, never zero.
        rows = rows if isinstance(rows,list) else []
        points=[]
        for r in rows:
            xv=r.get(x)
            if x_kind=='time':xv=_time(xv)
            if x_kind=='category':xv=str(xv) if xv is not None else None
            if xv is None or (x_kind!='category' and not _num(xv)):continue
            point={'x':xv, **{key:r.get(key) if _num(r.get(key)) else None for key in ys}}
            if 'x0' in r and 'x1' in r:point.update(x0=r['x0'],x1=r['x1'])
            points.append(point)
        axisunit = y_unit or unit
        section=base('recharts_svg',title or scene['label'])
        series=[{'key':k,'label':label,'color':COLORS[i%len(COLORS)],'axis':'right' if k in right else 'left','units':transformed if k in right else axisunit} for i,(k,label) in enumerate(ys.items())]
        x_title=x_label or ('Время (UTC)' if x_kind=='time' else 'Номер наблюдения' if x=='x' else LABELS.get(x,x))
        y_title=y_label or 'Значение'
        section['axes']=[{'name':'X','orientation':'x','label':x_title,'units':DIM},{'name':'Y','orientation':'y','label':y_title,'units':axisunit}]
        section['legend_ordering']=[s['label'] for s in series]
        section['shared_chart']={'kind':'cartesian/1','data':{'kind':kind,'x_kind':x_kind,'x_label':x_title,'y_label':y_title,'right_label':'После преобразования' if right else None,'series':series,'points':points,'references':list(references),'empty_reason':p.get('reason') or 'Нет данных для этого представления'}}
        sections.append(section)

    def histogram(rows, title=None, y='count', x='x0', x_label='Значение'):
        bins=[{**r,'mid':(r[x]+r['x1'])/2} for r in rows] if x=='x0' else rows
        chart(bins, 'mid' if x=='x0' else x, {y:'Число наблюдений' if y=='count' else 'Плотность'},title,kind='bar',x_label=x_label,y_label='Число наблюдений' if y=='count' else 'Плотность',y_unit=DIM if y=='count' else UNKNOWN)

    def box(groups):
        section=base('recharts_svg',scene['label'])
        points=[{'x':label,**{k:g.get(k) for k in ('min','q1','median','q3','max','mean','count')}} for label,g in groups if g]
        section['axes']=[{'name':'X','orientation':'x','label':'Группа','units':DIM},{'name':'Y','orientation':'y','label':'Значение','units':unit}]
        section['shared_chart']={'kind':'cartesian/1','data':{'kind':'box','x_kind':'category','x_label':'Группа','y_label':'Значение','series':[{'key':'median','label':'Медиана / Q1–Q3 / min–max','color':COLORS[0],'axis':'left','units':unit}],'points':points,'references':[],'empty_reason':'Нет наблюдений'}}
        sections.append(section)

    def heatmap(row_ids,col_ids,values,domain=(0,1), title=None):
        # Non-applicable matrices still have an explicit NA cell, not a fake 0.
        if not row_ids or not col_ids:row_ids,col_ids,values=['Нет данных'],['Нет данных'],[[None]]
        diverging=domain[0]<0
        descriptor={'row_dimension':{'label':'Строка / период'},'column_dimension':{'label':'Колонка / время'},'palette':'diverging' if diverging else 'sequential','domain':list(domain),'center':0 if diverging else None,'null_policy':'distinct','units':DIM}
        section=base('html_heatmap',title or scene['label']);section['heatmap_scale']=deepcopy(descriptor)
        section['shared_heatmap']={'descriptor':descriptor,'matrix':{'row_ids':row_ids,'column_ids':col_ids,'values':values},'render_as':'matrix/1'}
        sections.append(section)

    stop, tab = scene['stop'],scene['tab']
    if stop=='missing':
        if tab=='table':table(p.get('columns',[]),['column','total_count','non_missing_count','missing_count','missing_pct','recommended_strategy'])
        elif tab=='matrix':
            bins=p.get('bins',[]);cols=p.get('columns',[])
            heatmap(cols,[f"{b['row_start']}–{b['row_end']}" for b in bins],[[b['missing_share'].get(c) for b in bins] for c in cols])
        elif tab=='correlation':heatmap(p.get('columns',[]),p.get('columns',[]),p.get('matrix',[]),(-1,1))
        else:box([('Индикатор: пропуск',p.get('with_missing')),('Индикатор: заполнен',p.get('without_missing'))])
    elif stop=='outliers':
        bounds=p.get('bounds') or {}; refs=[{'axis':'x' if tab=='histogram' else 'y','value':v,'label':k} for k,v in bounds.items() if _num(v)]
        if tab=='table':table(p.get('columns',[]),['column','sample_size','outlier_count','outlier_pct','bounds','recommended_method'])
        elif tab=='line':chart(p.get('points',[]),'x',{'y':params.get('column','Ряд')},references=refs)
        elif tab=='histogram':
            histogram(p.get('bins',[]));sections[-1]['shared_chart']['data']['references']=refs
        elif tab=='density':chart(p.get('points',[]),'x',{'y':'KDE'},x_label='Значение',y_label='Плотность',y_unit=UNKNOWN)
        else:box([('Норма',p.get('normal')),('Выброс',p.get('outliers'))])
    elif stop=='regularity':
        if tab=='table':table(p.get('groups',[]),['group','observations','inferred_frequency','modal_interval','gap_count','missing_period_count','duplicate_count','sort_violations'])
        elif tab=='intervals':
            histogram(p.get('bins',[]),x_label='Интервал, секунды')
            sections[-1]['shared_chart']['data']['references']=[{'axis':'x','value':p[k],'label':label} for k,label in [('modal_seconds','Мода'),('threshold_seconds','Порог разрыва')] if _num(p.get(k))]
        else:
            # Events have categorical kind and time bounds; both endpoints retained.
            events=p.get('events',[])
            names=list(dict.fromkeys(e.get('kind',e.get('type','Событие')) for e in events))
            rows=[]
            for e in events:
                name=e.get('kind',e.get('type','Событие'))
                for key in ('date','start','end','timestamp'):
                    if e.get(key):rows.append({'x':e[key],name:names.index(name)+1})
            chart(rows,'x',{n:n for n in names} or {'event':'События'},x_kind='time',kind='scatter',y_label='Тип события')
            sections[-1]['notes'].append('Событий нет' if not events else json.dumps(events,ensure_ascii=False))
    elif stop=='decomposition':
        if tab=='components':chart(p.get('points',[]),'x',{'observed':'Ряд','trend':'Тренд','seasonal':'Сезонность','resid':'Остаток'},x_kind='time' if p.get('date_column') else 'category')
        elif tab=='seasonal':chart(p.get('seasonal_pattern',[]),'phase',{'value':'Сезонный профиль'},x_label='Фаза')
        elif tab=='acf':chart(p.get('residual_acf',[]),'lag',{'value':'ACF остатка'},kind='bar',y_unit=DIM)
        else:diagnostics()
    elif stop=='variance_stab':
        if tab=='series':chart(p.get('points',[]),'x',{'original':'До','transformed':'После'},x_kind='time' if p.get('order_column') else 'category',right=('transformed',))
        elif tab=='rolling':chart(p.get('points',[]),'x',{'rolling_std_before':'σ до','rolling_std_after':'σ после'},x_kind='time' if p.get('order_column') else 'category',right=('rolling_std_after',),y_label='Скользящее стандартное отклонение')
        elif tab=='methods':chart([r for r in p.get('candidates',[]) if r.get('available')],'label',{'stability_score':'Нестабильность (меньше — стабильнее)'},kind='bar',x_kind='category',y_label='Score нестабильности (0–100)',y_unit=DIM)
        elif tab=='distribution':
            histogram(p.get('histogram',[]),'До',y='original_density',x='original_x');histogram(p.get('histogram',[]),'После',y='transformed_density',x='transformed_x')
        else:diagnostics()
    elif stop=='smoothing':
        if tab=='series':chart(p.get('points',[]),'x',{'original':'Исходный','smoothed':'Сглаженный'},x_kind='time' if p.get('order_column') else 'category')
        elif tab=='residual':
            chart(p.get('points',[]),'x',{'residual':'Остаток'},'Остаток',x_kind='time' if p.get('order_column') else 'category')
            chart(p.get('residual_acf',[]),'lag',{'value':'ACF'},'ACF остатка',kind='bar',y_unit=DIM)
        elif tab=='methods':chart([r for r in p.get('candidates',[]) if r.get('available')],'label',{'roughness_reduction_pct':'Снижение roughness, %','high_frequency_reduction_pct':'Снижение high-freq, %'},kind='bar',x_kind='category',y_label='Снижение, %',y_unit=DIM)
        elif tab=='spectrum':chart(p.get('spectrum',[]),'frequency',{'before':'До','after':'После'},x_label='Частота, '+str((response.get('frequency_units') or {}).get('value') or 'циклов / наблюдение'),y_label='Мощность',y_unit=UNKNOWN)
        else:diagnostics()
    elif stop=='stationarity':
        if tab=='series':
            chart(p.get('points',[]),'x',{'original':'Исходный'},'Исходный ряд',x_kind='time' if p.get('order_column') else 'category')
            chart(p.get('points',[]),'x',{'transformed':'После'},'Преобразованный ряд',x_kind='time' if p.get('order_column') else 'category')
        elif tab=='rolling':
            chart(p.get('points',[]),'x',{'rolling_mean_z_before':'До','rolling_mean_z_after':'После'},'Нормированное скользящее среднее',x_kind='time' if p.get('order_column') else 'category',y_unit=DIM)
            chart(p.get('points',[]),'x',{'rolling_std_ratio_before':'До','rolling_std_ratio_after':'После'},'Относительное скользящее σ',x_kind='time' if p.get('order_column') else 'category',y_unit=DIM)
        elif tab=='acf':chart(p.get('acf',[]),'lag',{'before':'До','after':'После'},kind='bar',y_unit=DIM,references=[{'axis':'y','value':sign*p['acf'][0]['confidence_after'],'label':'Доверительная граница'} for sign in (-1,1)] if p.get('acf') else [])
        elif tab=='tests':chart([r for r in p.get('tests',[]) if r.get('before_p_value') is not None or r.get('after_p_value') is not None],'label',{'before_p_value':'p до','after_p_value':'p после'},kind='bar',x_kind='category',y_label='p-value',y_unit=DIM,references=[{'axis':'y','value':p['alpha'],'label':'α'}])
        else:table(p.get('candidates',[]))
    elif stop=='spectral':
        if tab=='global':
            chart(p.get('fft',[]),'frequency',{'amplitude':'FFT амплитуда'},'FFT',x_label='Частота, '+str((response.get('frequency_units') or {}).get('value') or 'циклов / наблюдение'),y_label='Амплитуда')
            chart(p.get('periodogram',[]),'frequency',{'power':'Periodogram'},'Периодограмма',x_label='Частота, '+str((response.get('frequency_units') or {}).get('value') or 'циклов / наблюдение'),y_label='Мощность',y_unit=UNKNOWN)
        elif tab=='welch':
            chart(p.get('welch',[]),'frequency',{'power':'Welch PSD'},'Welch PSD',x_label='Частота, '+str((response.get('frequency_units') or {}).get('value') or 'циклов / наблюдение'),y_label='Мощность',y_unit=UNKNOWN)
            chart(p.get('bands',[]),'label',{'power_share':'Доля мощности'},'Частотные полосы',x_kind='category',kind='hbar',y_unit=DIM)
        elif tab=='wavelet':
            cells=p.get('wavelet',[]); xs=list(dict.fromkeys(str(c['x']) for c in cells)); periods=list(dict.fromkeys(str(c['period']) for c in cells))
            index={(str(c['period']),str(c['x'])):c.get('normalized_power') for c in cells}; edges={(str(c['period']),str(c['x'])):bool(c.get('edge_affected')) for c in cells}
            heatmap(periods,xs,[[index.get((r,c)) for c in xs] for r in periods]);sections[-1]['shared_heatmap']['edge_affected']=[[edges.get((r,x),False) for x in xs] for r in periods] if xs and periods else [[False]];sections[-1]['notes'].append('CWT: бледные клетки — edge-affected, пониженная достоверность на краях.')
        elif tab=='phase':chart(p.get('phase_profile',[]),'phase',{'mean':'Среднее','lower':'Нижняя граница','upper':'Верхняя граница'},x_label='Фаза')
        else:table(p.get('candidates',[]),['rank','period','power_share','prominence','confirmed','calendar_hint','harmonic_of'])
    elif stop=='feature_eng':
        if tab=='preview':chart(p.get('preview_points',[]),'x',{'target':'Цель','lag':'Лаг','rolling':'Скользящее среднее','fourier':'Fourier'},x_kind='time' if p.get('order_column') else 'category',right=('fourier',))
        elif tab=='lags':chart(p.get('lag_correlations',[]),'lag',{'correlation':'Корреляция'},kind='bar',y_unit=DIM)
        elif tab=='availability':chart(sorted(p.get('availability',[]),key=lambda r:r['coverage'])[:20],'name',{'coverage':'Доля доступных'},kind='hbar',x_kind='category',y_unit=DIM);sections[-1]['notes'].append('До 20 признаков, по возрастанию покрытия; как на экране.')
        elif tab=='cycles':
            rows={}; names=[]
            for c in p.get('cyclic_points',[]):
                rows.setdefault(c['x'],{'x':c['x']})[c['feature']]=c['value']
                if c['feature'] not in names:names.append(c['feature'])
            chart(list(rows.values()),'x',{n:n for n in names} or {'cycle':'Цикл'},x_kind='time' if p.get('order_column') else 'category',y_unit=DIM)
        else:table(p.get('catalog',[]),['name','family','formula','lookback','known_in_advance','coverage'])
    elif stop=='scaling':
        if tab=='preview':chart(p.get('preview_points',[]),'x',{'original':'Исходный','scaled':'Масштабированный'},x_kind='time' if params.get('date_column') else 'category',right=('scaled',))
        elif tab=='ranges':chart(p.get('range_points',[]),'column',{'log_scale_before':'До','log_scale_after':'После'},x_kind='category',kind='bar',y_label='log10 σ',y_unit=DIM)
        elif tab=='distribution':
            chart(p.get('distribution_points',[]),'x_before',{'density_before':'Плотность до'},'До',x_label='Исходное значение',y_label='Плотность',y_unit=UNKNOWN)
            chart(p.get('distribution_points',[]),'x_after',{'density_after':'Плотность после'},'После',x_label='Преобразованное значение',y_label='Плотность',y_unit=UNKNOWN)
        elif tab=='correlations':table(p.get('correlation_points',[]),['x','y','before','after','delta'])
        else:table(p.get('methods',[]),['label','centers','scales','outlier_robust','linear','max_correlation_delta','note'])
    else:raise ValueError('unknown preprocessing stop')
    for section in sections:
        if 'shared_chart' in section:section['shared_chart']['data']['panel_count']=len(sections)
    return sections


def apply_snapshot(snapshot, data, scene):
    source=frozen_source(data,scene); response=source['response']; p=response.get('profile',response); params=source['params']
    snapshot['display'].update(presentation_version=VERSION,title=f"{STOP_LABELS[scene['stop']]}: {scene['label']}",sections=sections_for(data,scene))
    snapshot['method']['method']=p.get('selected_method') or p.get('method') or p.get('recommended_method') or scene['source']
    # Only producer facts. Scientific settings never come from the client selection.
    snapshot['method']['parameters']={k:v for k,v in {**params,**p.get('selected_parameters',{})}.items() if k not in ('preprocessing_source_version','preprocessing_source_id','input_rows','date_column')}
    # Trusted params must remain inside registry allowlist. Expanded facts live in notes.
    snapshot['method']['parameters']={k:v for k,v in snapshot['method']['parameters'].items() if k in snapshot['selection']['allowlist']}
    m=snapshot['science_metadata']; m['subject']['name']=p.get('column') or p.get('focus_column') or p.get('target_column') or params.get('column') or params.get('value_column') or m['subject']['name']
    m['subject']['date_column']=p.get('date_column') or p.get('order_column') or params.get('date_column')
    m['subject']['units']=[response.get('units') or params.get('units') or UNKNOWN]
    coverage=m['coverage']; coverage['input_rows']=params.get('input_rows'); coverage['valid_pairs']=params.get('valid_pairs')
    coverage['selected_rows']=p.get('n_observations',p.get('original_count'))
    coverage['observed_start']=params.get('observed_start'); coverage['observed_end']=params.get('observed_end')
    charts=[s['shared_chart']['data'] for s in snapshot['display']['sections'] if 'shared_chart' in s]
    coverage['displayed_points']=sum(len(c['points']) for c in charts) if charts else None
    times=[q['x'] for c in charts if c['x_kind']=='time' for q in c['points']]
    coverage.update(displayed_start=min(times) if times else None,displayed_end=max(times) if times else None)
    m['notes'] += [f"Вкладка: {scene['label']}. Источник: {scene['source']}."]
    settings={k:v for k,v in p.items() if not isinstance(v,(list,dict)) and k in ('selected_method','method','period','window','detrend','lambda_value','frequency','order_source','wavelet_method','recommended_method')}
    settings.update({k:v for k,v in params.items() if k not in ('units','date_column','input_rows','valid_pairs','observed_start','observed_end','preprocessing_source_id','preprocessing_source_version')})
    settings.update(p.get('selected_parameters') or {})
    if settings:m['notes'].append('Параметры расчёта: '+json.dumps(settings,ensure_ascii=False,sort_keys=True))
    return snapshot

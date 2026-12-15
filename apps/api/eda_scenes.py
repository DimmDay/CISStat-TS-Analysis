"""Versioned frozen EDA tab presentations. No fitting, science endpoints or session reads on export."""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import json,math
from apps.api.preprocessing_scenes import DIM,UNKNOWN,COLORS,_num,_time,_scalar
CATALOG=json.loads((Path(__file__).resolve().parents[2]/'config/eda_print_scenes.json').read_text(encoding='utf8'))
VERSION=CATALOG['version']
SOURCE_VERSION='pgv.eda_source/1'
VIEW_IDS=frozenset(s['view_id'] for s in CATALOG['scenes'])
STOP_LABELS={'descriptive':'Описательная статистика','distribution':'Форма распределения','correlation':'Корреляционная структура','stationarity':'Стационарность','seasonality':'Сезонность','structural':'Структурные сдвиги','ih':'IH-информативность','feature_select':'Отбор признаков','validation_strategy':'Стратегия валидации','model_matrix':'Матрица моделей'}


def scene_for(view_id,tab):
    found=[s for s in CATALOG['scenes'] if s['view_id']==view_id and s['tab']==tab]
    if len(found)!=1:raise ValueError('invalid_selection: неизвестная вкладка EDA')
    return found[0]


def capture_params(session,view_id,params,response):
    """Version joins producer identity BEFORE eager/lazy freeze, including shared upload distribution."""
    out=dict(params or {})
    out.update(eda_source_version=SOURCE_VERSION,eda_source_id=next(s['source'] for s in CATALOG['scenes'] if s['view_id']==view_id))
    column=response.get('column') or out.get('selected_column') or getattr(session,'target_column',None)
    out['eda_column']=column
    date=getattr(session,'date_column',None)
    out['eda_date_column']=date
    from apps.api.scientific_dataset_meta import column_units
    frame=getattr(session,'dataframe',None)
    out['eda_units']=column_units(session,column)
    out['eda_column_units']={str(c):column_units(session,str(c)) for c in frame.columns} if frame is not None else {}
    if frame is not None:
        out['eda_input_rows']=len(frame)
        import pandas as pd
        valid=pd.Series(True,index=frame.index)
        if column in frame.columns:
            values=frame[column]
            if pd.api.types.is_numeric_dtype(values):
                valid &= values.notna() & ~values.isin([float('inf'),float('-inf')])
            else:
                valid &= values.notna()
        if date in frame.columns:
            dates=pd.to_datetime(frame[date],errors='coerce',utc=True); valid &= dates.notna()
            shown=dates[valid]
            out['eda_observed_start']=int(shown.min().timestamp()*1000) if len(shown) else None
            out['eda_observed_end']=int(shown.max().timestamp()*1000) if len(shown) else None
        out['eda_valid_pairs']=int(valid.sum())
        if out['eda_source_id']=='stats':
            coverage={}
            for item in response.get('columns',[]):
                values=pd.to_numeric(frame[item['name']],errors='coerce')
                mask=values.notna() & ~values.isin([float('inf'),float('-inf')])
                if date in frame.columns:mask &= dates.notna()
                chosen=dates[mask] if date in frame.columns else None
                coverage[item['name']]={'valid_pairs':int(mask.sum()),'selected_rows':item['non_null_count'],
                    'observed_start':int(chosen.min().timestamp()*1000) if chosen is not None and len(chosen) else None,
                    'observed_end':int(chosen.max().timestamp()*1000) if chosen is not None and len(chosen) else None}
            out['eda_column_coverage']=coverage

    return out


def frozen_source(data,scene):
    source=data.get('eda_source')
    if not isinstance(source,dict) or source.get('version')!=SOURCE_VERSION or source.get('source_id')!=scene['source'] or not isinstance(source.get('response'),dict) or not isinstance(source.get('params'),dict):
        raise ValueError('source_unavailable: откройте вкладку EDA заново — сохранённый ответ этого представления недоступен')
    return source


LABELS={'distribution_hint':'Характер распределения','column':'Признак','name':'Название','n':'N','non_null_count':'Валидных','mean':'Среднее','median':'Медиана','std':'Станд. отклонение','skewness':'Асимметрия','kurtosis':'Эксцесс','q1':'Q1','q3':'Q3','iqr':'IQR','lag':'Лаг','acf':'ACF','pacf':'PACF','confidence_lower':'Нижняя ДИ','confidence_upper':'Верхняя ДИ','label':'Тест / метод','statistic':'Статистика','p_value':'p-value','adjusted_p_value':'Скорректированное p','reject_null':'H0 отклонена','reject_normality':'Нормальность отклонена','n_used':'N теста','available':'Доступен','note':'Примечание','calibration':'Калибровка','feature':'Фактор','r':'R','r_adjusted':'R после baseline','mi':'MI','h_x':'H(X)','h_y':'H(Y)','p':'p','q':'q','q_value':'FDR q','significant':'Значим','id':'Режим','period':'Период','n_observations':'N','slope':'Наклон','index':'Наблюдение','level_change':'Δ уровня','slope_change':'Δ наклона','rss_gain':'Выигрыш RSS','chow_statistic':'Статистика Чоу','stability_support':'Устойчивость','supported':'Подтверждён','rank':'Ранг','power_share':'Доля мощности','autocorrelation':'ACF','seasonal_strength':'Сила сезонности','confirmed':'Подтверждён','calendar_hint':'Календарь','harmonic_of':'Гармоника','pearson':'Pearson','spearman':'Spearman','vif':'VIF','granger_adjusted_p_value':'Granger q','decision':'Решение','decision_reason':'Основание','fold':'Fold','train':'Train (границы; N)','gap':'Gap (границы; N)','test':'Test (границы; N)','strategy':'Стратегия','suitable':'Доступна','reason':'Основание','model_name':'Модель','compatibility':'Совместимость','platform_status':'Реализация','blocking_reasons':'Блокирует','cautions':'Оговорки','libraries':'Backend','family_name':'Семейство','observed':'Наблюдаемое','conclusion':'Вывод'}

class Models:
    def __init__(self,scene,response,params):
        self.scene=scene;self.p=response;self.params=params;self.sections=[]
        self.unit=response.get('units') or params.get('eda_units') or UNKNOWN
        self.notes=[v for v in [response.get('reason'),response.get('recommendation'),response.get('methodology_note'),response.get('order_warning')] + (response.get('warnings') or []) + (response.get('recommendations') or []) if isinstance(v,str) and v]

    def base(self,kind,title=None):
        return {'section_id':f"eda-{self.scene['stop']}-{self.scene['tab']}-{len(self.sections)+1}",'renderer_kind':kind,'title':title or self.scene['label'],'axes':[],'units':[deepcopy(self.unit)],'legend_ordering':[],'table_headings':None,'heatmap_scale':None,'notes':self.notes[:] if not self.sections else []}

    def table(self,rows,fields=None,title=None):
        fields=fields or list(dict.fromkeys(k for r in rows for k in r)) or ['reason']
        columns=[{'id':k,'label':LABELS.get(k,k),'type':'unknown','units':(UNKNOWN if k in ('mean','median','std','q1','q3','iqr','level_change','slope_change','rss_gain','slope') else {'value':'bit','reason':None} if k in ('mi','h_x','h_y') else DIM),'precision':None,'na_reason':'нет в сохранённом ответе'} for k in fields]
        from apps.api.scientific_eda_meta import format_p_value
        probabilities={'p_value','adjusted_p_value','q_value','granger_adjusted_p_value'}
        cells=[{k:format_p_value(r.get(k)) if k in probabilities else _scalar(r.get(k)) for k in fields} for r in rows]
        s=self.base('html_table',title);s['table_headings']={'row':[columns[0]['label']],'column':[c['label'] for c in columns[1:]]}
        s['shared_table']={'columns':columns,'rows':cells,'caption':None,'denominators':[]};self.sections.append(s)
        return s

    def chart(self,rows,x,series,*,x_label=None,y_label='Значение',x_kind='number',unit=None,domain=None,references=(),horizontal=False,stacked=False,title=None):
        # series entries are field,label,mark (line/bar/scatter/step), optionally per-series units.
        points=[]
        for row in rows:
            xv=row.get(x)
            if x_kind=='time':xv=_time(xv)
            elif x_kind=='category':xv=str(xv) if xv is not None else None
            if xv is None or x_kind!='category' and not _num(xv):continue
            point={'x':xv,**{key:row.get(key) if _num(row.get(key)) else None for key,_,*rest in series}}
            if all(_num(row.get(k)) for k in ('x0','x1')):point.update(x0=row['x0'],x1=row['x1'])
            if isinstance(row.get('label'),str):point['label']=row['label']
            points.append(point)
        u=unit or self.unit
        descriptors=[{'key':key,'label':label,'mark':rest[0] if rest else 'line','color':COLORS[i%len(COLORS)],'units':u} for i,(key,label,*rest) in enumerate(series)]
        s=self.base('recharts_svg',title)
        x_title=x_label or LABELS.get(x,x)
        xu=self.unit if x_label=='Значение' else {'value':'cycles/observation','reason':None} if x=='frequency' else DIM
        if x_label=='Значение':x_title += ' ('+(xu.get('value') or 'единица не задана')+')'
        s['axes']=[{'name':'X','label':x_title,'units':xu},{'name':'Y','label':y_label,'units':u}]
        if horizontal:s['axes']=[{'name':'X','label':y_label,'units':u},{'name':'Y','label':x_title,'units':xu}]
        s['legend_ordering']=[d['label'] for d in descriptors]
        s['shared_chart']={'kind':'eda-cartesian/1','data':{'points':points,'series':descriptors,'x_kind':x_kind,'x_units':xu,'x_label':x_title,'y_label':y_label,'domain':domain,'references':list(references),'horizontal':horizontal,'stacked':stacked,'empty_reason':self.p.get('reason') or 'Нет данных для этого представления'}}
        self.sections.append(s);return s

    def heatmap(self,rows,cols,values,*,domain=(0,1),annotations=None,legend=None,title=None):
        if not rows or not cols:rows,cols,values,annotations=['Нет данных'],['Нет данных'],[[None]],None
        descriptor={'row_dimension':{'label':'Строка'},'column_dimension':{'label':'Колонка'},'palette':'diverging' if domain[0]<0 else 'sequential','domain':list(domain),'center':0 if domain[0]<0 else None,'null_policy':'distinct','units':DIM}
        s=self.base('html_heatmap',title);s['heatmap_scale']=deepcopy(descriptor)
        s['shared_heatmap']={'descriptor':descriptor,'matrix':{'row_ids':rows,'column_ids':cols,'values':values},'render_as':'eda-matrix/1','annotations':annotations,'legend':legend}
        if self.scene['stop']=='feature_select':
            descriptor['color_policy']='feature-correlation/1'
        # Dense raw matrices use the existing readable six-column bands/page sets.
        if len(cols)>8 and annotations is None:
            s['shared_heatmap'].pop('render_as')
            s['notes'].append('Матрица разбита на читаемые полосы колонок; все значения сохранены.')

        self.sections.append(s);return s


def _bin_label(value):
    return 'Пропуски (NA)' if value is None or str(value).strip().lower() in ('','nan','nat','none','null') else str(value)


def sections_for(data,scene,selection):
    source=frozen_source(data,scene);p=source['response'];params=source['params'];m=Models(scene,p,params)
    stop,tab=scene['stop'],scene['tab']
    if stop=='descriptive':
        if tab=='table':
            chosen=selection.get('selected_column') or params.get('eda_column')
            if chosen and chosen not in [r['name'] for r in p.get('columns',[])]:raise ValueError('invalid_selection: признак отсутствует в сохранённой статистике')
            m.table([{'column':r['name'],'non_null_count':r['non_null_count'],**(r.get('stats') or {})} for r in p.get('columns',[])],['column','non_null_count','mean','median','std','skewness','kurtosis','q1','q3','iqr','distribution_hint'])
            m.notes.append('Единицы по колонкам: '+json.dumps(params.get('eda_column_units') or {},ensure_ascii=False))
        elif tab=='histogram':m.chart([{**r,'mid':(r['x0']+r['x1'])/2} for r in p.get('histogram',[])],'mid',[('count','Число наблюдений','bar')],x_label='Значение',y_label='Число наблюдений',unit=DIM)
        elif tab=='kde':
            m.chart(p.get('kde') or [],'x',[('y','KDE','line')],x_label='Значение',y_label='Плотность',unit=UNKNOWN)
            if p.get('kde') is None:m.notes.append(p.get('kde_not_applicable_reason') or 'KDE неприменима')
        else:m.chart(p.get('scatter',[]),'x',[('y',p.get('column','Значение'),'scatter')],x_label='Наблюдение (порядковый номер)')
    elif stop=='distribution':
        if tab=='histogram':m.chart([{**r,'mid':(r['x0']+r['x1'])/2} for r in p['histogram']],'mid',[('count','Наблюдения','bar'),('normal_expected_count','Нормальная форма','line')],x_label='Значение',y_label='Число наблюдений',unit=DIM)
        elif tab=='density':m.chart(p['density'],'x',[('empirical','Оценка KDE','line'),('normal','Нормальная плотность','line')],x_label='Значение',y_label='Плотность',unit=UNKNOWN)
        elif tab=='qq':m.chart(p['qq'],'theoretical',[('observed','Наблюдаемый квантиль','scatter'),('reference','Опорная прямая','line')],x_label='Теоретический квантиль',y_label='Наблюдаемый квантиль')
        elif tab=='cdf':m.chart(p['cdf'],'x',[('empirical','Эмпирическая F(x)','step'),('normal','Нормальная F(x)','line')],x_label='Значение',y_label='F(x)',unit=DIM,domain=[0,1])
        else:m.table(p['tests'],['label','available','statistic','p_value','adjusted_p_value','reject_normality','n_used','calibration','note'])
    elif stop=='correlation':
        if tab in ('acf','pacf'):
            m.chart(p[tab],'lag',[('value',tab.upper(),'bar'),('confidence_upper','Верхняя ДИ','line'),('confidence_lower','Нижняя ДИ','line')],x_label='Лаг',unit=DIM,domain=[-1,1]);m.notes.append(f"Уровень ДИ: {100*(1-p['alpha']):g}%; метод {p.get(tab+'_method') or 'не сообщён'}; {p.get('ci_basis') or ''}")
        else:
            acf={r['lag']:r for r in p['acf']};pacf={r['lag']:r for r in p['pacf']}
            m.table([{'lag':lag,'acf':acf.get(lag,{}).get('value'),'pacf':pacf.get(lag,{}).get('value'),'acf_significant':acf.get(lag,{}).get('significant'),'pacf_significant':pacf.get(lag,{}).get('significant')} for lag in sorted(acf.keys()|pacf.keys())])
    elif stop=='stationarity':
        refs=[{'axis':'x','value':p['breakpoint_index'],'label':'ZA-разрыв'}] if p.get('breakpoint_index') is not None else []
        if tab=='series':m.chart(p['rolling'],'index',[('value','Исходный ряд','line'),('rolling_mean','Скользящее μ','line')],x_label='Наблюдение (порядковый номер)',references=refs)
        elif tab=='rolling_std':m.chart(p['rolling'],'index',[('rolling_std','Скользящее σ','line')],x_label='Наблюдение (порядковый номер)',references=refs)
        elif tab=='pvalues':m.chart([r for r in p['tests'] if r.get('p_value') is not None],'label',[('p_value','p-value','bar')],x_kind='category',unit=DIM,domain=[0,1],y_label='p-value',references=[{'axis':'y','value':p['alpha'],'label':'α'}])
        else:m.table(p['tests'])
    elif stop=='seasonality':
        if tab in ('fft','periodogram'):m.chart(p[tab],'frequency',[('amplitude' if tab=='fft' else 'power','Амплитуда' if tab=='fft' else 'Мощность','line')],x_label='Частота, циклов / наблюдение',y_label='Амплитуда' if tab=='fft' else 'Мощность',unit=m.unit if tab=='fft' else UNKNOWN)
        elif tab=='phase':m.chart(p['phase_profile'],'phase',[('mean','Среднее фазы','line'),('lower','Нижняя 95%','line'),('upper','Верхняя 95%','line')],x_label='Фаза')
        else:m.table(p['candidates'],['rank','period','power_share','autocorrelation','seasonal_strength','confirmed','calendar_hint','harmonic_of'])
    elif stop=='structural':
        if tab=='regimes':m.chart(p['series'],'index',[('value','Ряд','line'),('fitted','Кусочно-линейная оценка','line')],x_label='Наблюдение (порядковый номер)',references=[{'axis':'x','value':r['index'],'label':'Подтверждённый сдвиг' if r['supported'] else 'Кандидат'} for r in p['candidates']])
        elif tab=='cusum':m.chart(p['cusum_path'],'index',[('value','Накопленные остатки','line'),('upper','Верхняя граница CUSUM','line'),('lower','Нижняя граница CUSUM','line')],x_label='Наблюдение (порядковый номер)',unit=DIM)
        elif tab=='sensitivity':m.chart(p['sensitivity'],'index',[('penalty_multiplier','Множитель штрафа','scatter')],x_label='Наблюдение (порядковый номер)',y_label='Множитель штрафа',unit=DIM)
        elif tab=='segments':m.table([{**r,'period':f"{r['start_label'] or r['start_index']} … {r['end_label'] or r['end_index']}"} for r in p['segments']],['id','period','n_observations','mean','std','slope'])
        else:m.table(p['candidates'],['index','level_change','slope_change','rss_gain','chow_statistic','adjusted_p_value','stability_support','supported'])
    elif stop=='ih':
        if tab=='ranking':m.chart(list(reversed(p['results'])),'feature',[('r','R(Y|X)','bar'),('r_adjusted','R после baseline','bar')],x_kind='category',unit=DIM,horizontal=True,domain=[0,1],y_label='Доля информации')
        elif tab=='synergy':m.chart(list(reversed(p['synergies'][:8])),'pair',[('incremental_gain','Добавка к лучшему фактору','bar'),('interaction_delta','Interaction ΔR','bar')],x_kind='category',unit=DIM,horizontal=True,y_label='ΔR')
        elif tab=='conditional':
            labels=[f"{_bin_label(r['x_bin'])}; N={p['conditional_row_counts'][i]}" if p.get('conditional_row_counts') else _bin_label(r['x_bin']) for i,r in enumerate(p['conditional_matrix'])]
            m.heatmap(labels,[_bin_label(v) for v in p['conditional_y_bins']],[r['values'] for r in p['conditional_matrix']],legend='Условные вероятности; каждая строка = 1. NA-бины: '+str(p.get('conditional_missing_bins') or []));m.notes.append('Фактор: '+str(p.get('conditional_feature')))
        elif tab=='metrics':
            keys=['h_x','mi','r','r_adjusted']; rows=p['results']
            # Same per-column color normalization as the screen, with raw numeric annotations.
            maxima={key:max([r[key] for r in rows]+[1e-9]) if key in ('h_x','mi') else 1 for key in keys}
            m.heatmap([r['feature'] for r in rows],['H(X), bit','MI, bit','R','R baseline'],[[r[k]/maxima[k] for k in keys] for r in rows],annotations=[[r[k] for k in keys] for r in rows],legend='Числа — исходные метрики; цвет H(X), MI нормирован максимумом столбца. R — шкала 0–1.')
        else:m.table(p['results'],['feature','kind','n_observations','r','r_adjusted','mi','h_x','h_y','p_value','q_value','significant','error'])
        m.notes.append(f"Оценщик: {p.get('estimator') or 'не сообщён'}; baseline: {p.get('baseline_method') or 'не сообщён'}; FDR: {p.get('fdr_method') or 'не сообщён'}; permutations={p.get('permutations')}")
    elif stop=='feature_select':
        rows=p['features']
        if tab=='association':m.chart(rows,'name',[('pearson','Pearson','bar'),('spearman','Spearman','bar')],x_kind='category',unit=DIM,horizontal=True,domain=[-1,1]);m.notes.append('Связь не означает причинность или out-of-sample полезность.')
        elif tab=='matrix':
            method=selection.get('method') or 'pearson'
            if method not in ('pearson','spearman'):raise ValueError('invalid_selection: неизвестный метод матрицы')
            names=list(dict.fromkeys(r['row'] for r in p['correlation_matrix']));pairs={(r['row'],r['column']):r.get(method) for r in p['correlation_matrix']}
            m.heatmap(names,names,[[pairs.get((r,c)) for c in names] for r in names],domain=(-1,1),title='Матрица '+method)
        elif tab=='vif':
            chart=m.chart([{**r,'display_vif':p['vif_threshold']*2 if r['vif_infinite'] else r['vif']} for r in rows if r['vif_infinite'] or r['vif'] is not None],'name',[('display_vif','VIF (∞ ограничен 2×порогом)','bar')],x_kind='category',unit=DIM,horizontal=True,references=[{'axis':'y','value':p['vif_threshold'],'label':'Порог VIF'}])
            m.notes.append('∞ (не конечная оценка), цвет/длина ограничены 2×порогом: '+', '.join(r['name'] for r in rows if r['vif_infinite'])+'; NA исключены из графика (не 0).')
        elif tab=='granger':
            # Display transform only: exactly the screen's -log10(q), with explicit NA instead of fake zero.
            points=[{**r,'evidence':-math.log10(max(r['granger_adjusted_p_value'],1e-12)) if r['granger_adjusted_p_value'] is not None else None} for r in rows] if p['granger_available'] else []
            m.chart(points,'name',[('evidence','−log10(Granger q)','bar')],x_kind='category',unit=DIM,horizontal=True,references=[{'axis':'y','value':-math.log10(p['alpha']),'label':'−log10(α)'}]);m.notes.append(p.get('granger_reason') or 'Granger q после FDR; это не доказательство причинности. Нижний display floor q=1e−12.')
        else:m.table([{**r,'vif':'∞' if r['vif_infinite'] else r['vif']} for r in rows],['name','pearson','spearman','vif','granger_adjusted_p_value','decision','decision_reason'])
    elif stop=='validation_strategy':
        if tab=='folds':
            s=m.base('recharts_svg');s['axes']=[{'name':'X','label':'Наблюдение (порядковый номер)','units':DIM},{'name':'Y','label':'Fold','units':DIM}]
            s['shared_chart']={'kind':'eda-intervals/1','data':{'folds':deepcopy(p['folds']),'n_observations':p['n_observations'],'empty_reason':p.get('reason') or 'Нет folds'}};m.sections.append(s)
        elif tab=='train':m.chart(p['folds'],'fold',[('train_size','Train наблюдений','bar')],x_label='Fold',y_label='Число наблюдений',unit=DIM)
        elif tab=='alternatives':m.table(p['alternatives'])
        else:m.table([{'fold':r['fold'],**{stage:f"{r[stage+'_start']}…{r[stage+'_end']}; N={r[stage+'_size']}" for stage in ['train','gap','test']}} for r in p['folds']])
    elif stop=='model_matrix':
        rows=p['models'];compat={'candidate':'совместима','conditional':'с оговорками','blocked':'заблокирована'}
        if tab=='matrix':
            criteria=p['models'][0]['criteria'] if rows else []
            fields=['model_name','compatibility']+[r['id'] for r in criteria]
            statuses={'pass':'✓ выполнено','attention':'! нужно действие','fail':'× блокирует','unknown':'? неизвестно','not_required':'— не требуется'}
            table=m.table([{'model_name':r['model_name'],'compatibility':compat[r['compatibility']],**{c['id']:statuses[c['status']] for c in r['criteria']}} for r in rows],fields)
            for col in table['shared_table']['columns']:
                match=next((c for c in criteria if c['id']==col['id']),None)
                if match:col['label']=match['label']
            table['table_headings']={'row':[table['shared_table']['columns'][0]['label']],'column':[c['label'] for c in table['shared_table']['columns'][1:]]}
        elif tab=='families':m.chart(p['families'],'family_name',[('candidates','Совместимы','bar'),('conditional','С оговорками','bar'),('blocked','Заблокированы','bar')],x_kind='category',unit=DIM,horizontal=True,stacked=True,y_label='Число моделей')
        elif tab=='shortlist':
            chosen=[r for r in rows if r['model_id'] in p['shortlist']]
            m.table(chosen,['model_name','family_name','compatibility','platform_status','blocking_reasons','cautions'])
        else:m.table(rows,['model_name','compatibility','blocking_reasons','cautions','libraries'])
    else:raise ValueError('unknown EDA stop')
    if scene.get('series_keys') is not None:
        actual=[r['key'] for r in m.sections[0]['shared_chart']['data']['series']]
        if actual!=scene['series_keys']:raise ValueError('incomplete EDA plot series')
    if m.sections:m.sections[0]['notes']=list(dict.fromkeys(m.notes))
    return m.sections


def apply_snapshot(snapshot,data,scene,selection,source_refs=None):
    source=frozen_source(data,scene);p=source['response'];params=source['params'];sections=sections_for(data,scene,selection)
    snapshot['display'].update(presentation_version=VERSION,title=f"{STOP_LABELS[scene['stop']]}: {scene['label']}",sections=sections)
    metadata=snapshot['science_metadata'];subject=metadata['subject'];previous_name=subject.get('name')
    subject['name']=p.get('column') or selection.get('selected_column') or params.get('eda_column') or previous_name
    if subject['name']!=previous_name:
        description=((source_refs or {}).get('column_metadata') or {}).get(subject['name']) or {}
        subject['display_name']=(description.get('display_name') or {}).get('value')
    subject['date_column']=p.get('order_column') or params.get('eda_date_column');subject['units']=[p.get('units') or params.get('eda_units') or UNKNOWN]
    coverage=metadata['coverage'];coverage.update(input_rows=params.get('eda_input_rows'),valid_pairs=params.get('eda_valid_pairs'),selected_rows=p.get('n_observations',p.get('non_null_count',(p.get('profile') or {}).get('n_observations'))),observed_start=params.get('eda_observed_start'),observed_end=params.get('eda_observed_end'))
    charts=[s['shared_chart'].get('data',{}) for s in sections if s.get('shared_chart')]
    coverage['displayed_points']=sum(len(c.get('points',[])) for c in charts) if charts else None
    if scene['source']=='stats':
        subject['units']=[(params.get('eda_column_units') or {}).get(subject['name']) or UNKNOWN]
        coverage.update((params.get('eda_column_coverage') or {}).get(subject['name']) or {})

    times=[q['x'] for c in charts if c.get('x_kind')=='time' for q in c['points']]
    if p.get('order_source')=='time_column':
        times += [t for c in charts for q in c.get('points',[]) if (t:=_time(q.get('label'))) is not None]
    coverage['displayed_rows']=sum(len(s['shared_table']['rows']) for s in sections if s.get('shared_table')) if any(s.get('shared_table') for s in sections) else None
    matrices=[s['shared_heatmap']['matrix'] for s in sections if s.get('shared_heatmap')]
    coverage['matrix_rows']=len(matrices[0]['row_ids']) if matrices else None
    coverage['matrix_columns']=len(matrices[0]['column_ids']) if matrices else None

    coverage.update(displayed_start=min(times) if times else None,displayed_end=max(times) if times else None)
    snapshot['method']['method']=scene['source']
    settings={k:v for k,v in p.items() if not isinstance(v,(dict,list)) and k in ('alpha','max_lag','max_lags','rolling_window','sharpness','min_samples','top_k','permutations','bins','requested_bins','min_segment','penalty_multiplier','p_adjust_method','estimator','baseline_method','fdr_method','granger_fdr_method','difference_order','vif_threshold','strategy','horizon','gap','train_window','task','spec_version','detrend','window','rolling_window','ci_basis','acf_method','pacf_method','p_adjust_method')}
    metadata['notes'] += [f"Вкладка: {scene['label']}; source: {scene['source']}.",'Параметры расчёта: '+json.dumps(settings,ensure_ascii=False,sort_keys=True)]
    if selection.get('method'):metadata['notes'].append('Метод матрицы: '+str(selection['method']))
    return snapshot

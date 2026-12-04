/** SVIS-11: pure frozen caption frame; historical frames remain unchanged. */
import React from 'react';
import {formatUnitsText,formatSpNumber,formatUtcInstant,formatIsoAsUtcMs} from '../lib/scientificPresenters';
import {PRINT_PALETTE,PRINT_SPACING_PX,PRINT_TYPE_SCALE,ptToPx} from './printTheme';
export {printProfileLabel} from './printSchema';
import {printProfileLabel} from './printSchema';
import {CHART_VARS_LIGHT} from '../lib/chartVars';

export const SCIENCE_LAYOUT_VERSION='pgv.science_sheet/1';
export const SCIENCE_METADATA_VERSION='pgv.science_metadata/1';
export const METHOD_LABELS:Record<string,string>={distribution_triptych:'Точечный график, гистограмма и ядерная оценка плотности',timeseries_points:'Отображение сохранённых наблюдений',passport_history_read:'Сохранённые паспорта свойств ряда',passport_compare:'Сравнение сохранённых паспортов',histogram:'Гистограмма распределения',kde:'Ядерная оценка плотности',feature_matrix:'Матрица корреляций признаков',missing_matrix:'Карта пропусков'};
const SOURCE_LABELS:Record<string,string>={file:'загруженный файл; первоисточник не подтверждается именем файла',db:'подключение к базе данных',demo:'синтетический демонстрационный датасет'};
const STRUCTURE_LABELS:Record<string,string>={univariate:'одномерный временной ряд',panel:'панельные временные ряды'};
const PARAMETER_LABELS:Record<string,string>={horizon:'Горизонт',alpha:'Уровень значимости',window:'Окно',period:'Период',bins:'Интервалы группировки',method:'Метод',selected_column:'Исследуемый признак',column:'Исследуемый признак',date_column:'Временная колонка',selected_entity:'Выбранная сущность',entity:'Выбранная сущность',frequency:'Частота',max_lags:'Число лагов',lags:'Лаги',model:'Модель',models:'Модели',model_name:'Название модели',test:'Статистический тест',scaler:'Преобразование масштаба',strategy:'Стратегия',selected_method:'Выбранный метод',factor_column:'Фактор',indicator_column:'Индикатор',history_window:'Окно истории',row_window:'Окно строк',intervals:'Интервалы',metric:'Метрика',metric_set:'Набор метрик',fold:'Разбиение',folds:'Число разбиений',gap:'Зазор',lambda_value:'Параметр λ',detection_confidence:'Доверие к определению',cohort:'Когорта',per_entity:'Расчёт по сущностям',sampling:'Выборка',denominators:'Знаменатели'};

export function scienceTimestamp(value:unknown):string{
 if(typeof value!=='string'||!value)return 'время не зафиксировано';
 const time=formatIsoAsUtcMs(value);return Number.isFinite(time)?`${formatUtcInstant(time,'minute')} UTC`:'некорректная отметка времени';
}
function count(value:unknown):string{return typeof value==='number'&&Number.isFinite(value)?formatSpNumber(value,null):'не зафиксировано';}
function period(start:unknown,end:unknown,kind:unknown):string{
 if(typeof start!=='number'||typeof end!=='number')return 'не зафиксирован';
 const gran=kind==='year_only'?'year':kind==='datetime'||kind==='tz_aware'?'minute':'day';
 return `${formatUtcInstant(start,gran)} … ${formatUtcInstant(end,gran)}${gran==='year'?'':' (UTC)'}`;
}
export function ScienceDatasetLine({facts,compact=false}:{facts:any;compact?:boolean}){
 const d=facts?.dataset??{};
 return <p data-testid="science-dataset">Датасет: {d.name||'название не зафиксировано'}. Источник: {compact&&d.source_kind==='file'?'файл (первоисточник не подтверждён)':SOURCE_LABELS[d.source_kind]||'не зафиксирован в сохранённом результате'}.</p>;
}
function Fact({label,children}:{label:string;children:React.ReactNode}){return <p><strong>{label}: </strong>{children}</p>;}
export function ScienceSheetContents({snapshot,pageIndex,pageCount,documentMode,children}:{snapshot:any;pageIndex:number;pageCount:number;documentMode:boolean;children:React.ReactNode}){
 const m=snapshot.science_metadata??{},subject=m.subject??{},c=m.coverage??{};
 const currentCaption=m.caption_policy==='svis11.1/1';
 const compact=snapshot.print.profile_id==='figure-landscape';
 const units=[...new Set((subject.units??[]).map((u:any)=>formatUnitsText(u)).filter(Boolean))].join('; ')||'единицы не зафиксированы';
 const sameRange=c.observed_start!=null&&c.observed_start===c.displayed_start&&c.observed_end===c.displayed_end;
 const method=METHOD_LABELS[snapshot.method?.method]||'Сведения о методе сохранены в метаданных результата';
 const allParams=Object.entries(snapshot.method?.parameters??{});
 const params=allParams.filter(([k])=>PARAMETER_LABELS[k]&&!['selected_column','column','date_column'].includes(k));
 const extraParams=allParams.some(([k])=>!PARAMETER_LABELS[k]);
 const rawWarnings=[...(snapshot.warnings??[]),...(m.notes??[])];
 const warnings=[...new Set(rawWarnings.filter((v):v is string=>typeof v==='string'&&v.length>0))];
 const bodySize=compact?PRINT_TYPE_SCALE.small:PRINT_TYPE_SCALE.body;
 const rowStyle={margin:0,overflowWrap:'anywhere' as const};
 return <div data-testid="print-page-body" className="svis-print svis-science-sheet" style={{...Object.fromEntries(Object.entries(CHART_VARS_LIGHT).map(([k,v])=>['--'+k,v])),height:'100%',display:'flex',flexDirection:'column',padding:PRINT_SPACING_PX.page_margin,boxSizing:'border-box',gap:18,fontSize:bodySize,lineHeight:1.25,color:PRINT_PALETTE.ink}}>
  <style>{`.svis-science-sheet p{margin:0;overflow-wrap:anywhere}.svis-science-sheet strong{font-weight:600}.svis-science-sheet ul{margin:0;padding-left:44px}.svis-science-sheet [data-testid=shared-timeseries] .recharts-line-curve{stroke-width:3px}`}</style>
  <p data-testid="print-platform-notice" style={{...rowStyle,fontSize:PRINT_TYPE_SCALE.small,flexShrink:0,color:PRINT_PALETTE.ink_muted}}>{snapshot.platform_notice.text}</p>
  {!documentMode&&<header data-testid="print-header" style={{flexShrink:0,borderBottom:`1px solid ${PRINT_PALETTE.border}`,paddingBottom:12}}>
   <h1 style={{fontSize:compact?ptToPx(14):PRINT_TYPE_SCALE.title,lineHeight:1.15,margin:'0 0 12px',fontWeight:700}}>{snapshot.display.title}</h1>
   <div data-testid="print-meta" style={{display:'flex',flexDirection:'column',gap:6}}>
    <ScienceDatasetLine facts={m} compact={compact}/>
    <Fact label="Исследуемый признак">{currentCaption&&subject.display_name?`${subject.display_name} (${subject.name})`:subject.name||'не зафиксирован'}; {units}</Fact>
    <Fact label="Структура данных">{STRUCTURE_LABELS[subject.mode]||'не зафиксирована'}{subject.date_column?`; временная колонка: ${subject.date_column}`:''}{subject.entity_column?`; сущность: ${subject.entity_column}`:''}{subject.entity_id?`; выбрано: ${subject.entity_id}`:''}</Fact>
    <Fact label={sameRange?'Период наблюдений и показа':'Период наблюдений'}>{period(c.observed_start,c.observed_end,c.time_kind)}</Fact>
    {!sameRange&&<Fact label="Показанный период">{period(c.displayed_start,c.displayed_end,c.time_kind)}</Fact>}
    {c.matrix_rows!=null?<p data-testid="science-counts">Матрица: {c.matrix_rows} × {c.matrix_columns}. Все сохранённые ячейки включены в комплект.</p>:c.displayed_rows!=null?<p data-testid="science-counts">Всего в сохраняемой таблице: {c.displayed_rows} строк.</p>:<p data-testid="science-counts">Исходных строк: {count(c.input_rows)}; Валидных пар: {count(c.valid_pairs)}; Выбранных строк: {count(c.selected_rows)}; Показанных точек: {count(c.displayed_points)}.</p>}
    {snapshot.sampling?.applicable&&<p data-testid="print-sampling">{({full:'Выборка без сокращения',downsampled:'Выборка сокращена для отображения',windowed:'Показано выбранное окно',truncated:'Показан ограниченный фрагмент',aggregated:'Показаны агрегированные значения'} as Record<string,string>)[snapshot.sampling.mode]||'Способ выборки указан в метаданных'}{c.sampling_method==='lttb'?' (LTTB)':''}</p>}
   </div>
  </header>}
  <div data-testid="print-page-content" style={{flex:'1 1 auto',minHeight:0}}>{children}</div>
  <footer data-testid="print-footer" style={{flexShrink:0,borderTop:`1px solid ${PRINT_PALETTE.border}`,paddingTop:12,fontSize:PRINT_TYPE_SCALE.small,display:'flex',flexDirection:'column',gap:6}}>
   <p>Метод: {method}.{params.length>0?' '+params.map(([k,v])=>`${PARAMETER_LABELS[k]}: ${String(v)}`).join('; '):''}{extraParams?' Дополнительные параметры — в метаданных результата.':''}</p>
   {!documentMode&&<p>{currentCaption&&snapshot.method?.method==='timeseries_points'?'Представление сформировано: ':currentCaption?'Расчёт завершён: ':'Расчёт: '}{scienceTimestamp(currentCaption&&snapshot.method?.method==='timeseries_points'?m.timing?.prepared_at:snapshot.times.computed_at)}. Результат зафиксирован: {scienceTimestamp(snapshot.times.captured_at)}.</p>}
   {!compact&&<p>Печать запрошена: {scienceTimestamp(snapshot.times.render_requested_at)}.</p>}
   <p>Версия данных: {snapshot.refs?.data_revision??snapshot.expected_context?.data_revision??'не зафиксирована'}. Результат: {String(snapshot.result?.result_ref||snapshot.identity?.digest||'не зафиксирован').slice(0,16)}. {printProfileLabel(snapshot.print.profile_id)}.</p>
   {warnings.length>0&&<div data-testid="print-notes"><strong>Ограничения:</strong><ul>{warnings.map((note,i)=><li key={i}>{note}</li>)}</ul></div>}
   <span style={{alignSelf:'flex-end'}}>Стр. {pageIndex} из {pageCount}</span>
  </footer>
 </div>;
}

export const SCIENCE_STAGE_LABELS:Record<string,string>={start:'Загрузка',validation:'Валидация',exit:'Предобработка',modeling_entry:'Вход в моделирование',panel_entry:'Панельные данные'};
export function PassportScienceHeading({record}:{record:any}){
 const facts=record.science_facts??{};
 const units=(facts.subject?.units??[]).map((u:any)=>formatUnitsText(u)).filter(Boolean).join('; ')||'единицы не зафиксированы';
 return <>
  <h1 style={{fontSize:PRINT_TYPE_SCALE.title,lineHeight:1.15,margin:'0 0 12px'}}>Паспорт свойств ряда{record.stage?`: ${SCIENCE_STAGE_LABELS[record.stage]||'сохранённый этап'}`:''}</h1>
  <ScienceDatasetLine facts={facts}/>
  <p>Исследуемый признак: {record.target_column||facts.subject?.name||'не зафиксирован'}; {units}.</p>
  <p>Структура данных: {record.universe==='panel'?'панельные временные ряды':'одномерный временной ряд'}; временная колонка: {record.date_column||'не зафиксирована'}.</p>
  <p>Паспорт зафиксирован: {scienceTimestamp(record.captured_at)}. Версия данных: {record.data_revision??'не зафиксирована'}. Версия метода: {record.calculation_version||'не зафиксирована'}.</p>
 </>;
}
export function ComparisonScienceHeading({snapshot}:{snapshot:any}){
 const records=snapshot.method_versions?.records??[];
 return <>
  <h1 style={{fontSize:PRINT_TYPE_SCALE.title,lineHeight:1.15,margin:'0 0 12px'}}>Сравнение паспортов свойств ряда</h1>
  <p>Последовательность: {(snapshot.path??[]).map((s:string)=>SCIENCE_STAGE_LABELS[s]||'сохранённый этап').join(' → ')}.</p>
  {records.length?records.map((r:any,i:number)=><div key={i}><strong>Сохранённый источник {i+1}</strong><ScienceDatasetLine facts={r.science_facts}/>{r.science_facts?.subject?.name&&<p>Исследуемый признак: {r.science_facts.subject.name}; {(r.science_facts.subject.units??[]).map((u:any)=>formatUnitsText(u)).join('; ')||'единицы не зафиксированы'}.</p>}</div>):<p>Названия датасетов не зафиксированы в сохранённом сравнении.</p>}
  <p>Полнота: {snapshot.completeness==='complete'?'все выбранные источники доступны':'есть недоступные или повреждённые источники'}.</p>
  {snapshot.cross_context&&<p>Сравниваются разные исторические контексты; ограничения сопоставимости сохранены в результатах сравнения.</p>}
 </>;
}

export function scienceSheetError(snapshot:any):string|null{
 const layout=snapshot?.print?.layout_version;
 if(layout==null)return null;
 if(layout!==SCIENCE_LAYOUT_VERSION)return 'unknown science layout';
 if(snapshot.print.presenter_version!=='pgv.print_presenter/2')return 'science layout requires shared presenter';
 if(snapshot.schema_version!=='pgv.visual_print_snapshot/1')return null;
 const m=snapshot.science_metadata;
 if(!m||m.version!==SCIENCE_METADATA_VERSION)return 'missing frozen science metadata';
 if(!['dataset','subject','coverage'].every(k=>m[k]&&typeof m[k]==='object'&&!Array.isArray(m[k])))return 'invalid science metadata groups';
 if(!Array.isArray(m.notes)||m.notes.some((n:unknown)=>typeof n!=='string'))return 'invalid science notes';
 for(const k of ['input_rows','valid_pairs','selected_rows','displayed_points','displayed_rows','matrix_rows','matrix_columns']){
  const n=m.coverage[k];if(n!=null&&(!Number.isInteger(n)||n<0))return 'invalid science coverage';
 }
 if(m.caption_policy!=null&&m.caption_policy!=='svis11.1/1')return 'unknown science caption policy';
 if(m.caption_policy&&(!m.timing||typeof m.timing!=='object'||Array.isArray(m.timing)||(m.timing.prepared_at!=null&&typeof m.timing.prepared_at!=='string')))return 'invalid science timing';
 for(const [group,keys] of [['dataset',['name','dataset_id']],['subject',['name','display_name','date_column','entity_column','entity_id','mode']]] as const){
  if(keys.some(k=>m[group][k]!=null&&typeof m[group][k]!=='string'))return 'invalid science labels';
 }
 if(m.dataset.source_kind!=null&&!['file','db','demo'].includes(m.dataset.source_kind))return 'invalid science source kind';
 const units=m.subject.units;
 if(!Array.isArray(units)||!units.length||units.some((u:any)=>!u||!((typeof u.value==='string'&&u.value.length&&u.reason==null)||(u.value==null&&typeof u.reason==='string'&&u.reason.length))))return 'invalid science units';
 for(const prefix of ['observed','displayed']){
  const a=m.coverage[prefix+'_start'],b=m.coverage[prefix+'_end'];
  if((a==null)!==(b==null)||(a!=null&&(!Number.isFinite(a)||!Number.isFinite(b)||typeof a!=='number'||typeof b!=='number'||a>b)))return 'invalid science period';
 }
 return null;
}

"""SVIS-11 frozen caption policy. No session/DF reads when building a print input."""
from copy import deepcopy
import math
from typing import Any

SCIENCE_LAYOUT_VERSION = 'pgv.science_sheet/1'
SCIENCE_METADATA_VERSION = 'pgv.science_metadata/1'


def _dataset(identity: dict[str, Any]) -> dict[str, Any]:
    kind = identity.get('source_kind')
    if isinstance(kind, dict):
        kind = kind.get('value')
    from apps.api.scientific_dataset_meta import safe_source_description
    return {'name': identity.get('name') or None,
            'source_kind': kind if kind in ('file','db','demo') else None,
            'source_description': safe_source_description(kind),
            'dataset_id': identity.get('dataset_id') or None}


def capture_passport_facts(session: Any) -> dict[str, Any] | None:
    """Called at passport capture, never during export/history read."""
    if getattr(session, 'dataset', None) is None:
        return None
    from apps.api.scientific_dataset_meta import dataset_identity_block, column_units
    return {'dataset': _dataset(dataset_identity_block(session)),
            'subject': {'name': session.target_column,
                        'units': [column_units(session, session.target_column)],
                        'date_column': session.date_column}}


def _count(value: Any) -> int | None:
    if isinstance(value, dict):
        value = value.get('value')
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


def _time(value: Any) -> float | int | None:
    return value if isinstance(value, (int,float)) and not isinstance(value,bool) and math.isfinite(value) else None


def build_science_metadata(snapshot: dict[str, Any], data: dict[str, Any], refs: dict[str, Any]) -> dict[str, Any]:
    chart = data.get('shared_chart') or {}
    source = chart.get('data') or {} if chart.get('kind') in ('timeseries','distribution-triptych/1') else data
    dims = snapshot.get('dimensions') or {}
    units = source.get('units')
    if isinstance(units, dict):
        units = [units]
    if not isinstance(units, list):
        units=[]
        for section in (snapshot.get('display') or {}).get('sections',[]):
            chart_model=section.get('shared_chart') or {}
            if chart_model.get('kind')=='scientific':
                units.extend(series['units'] for series in chart_model['presentation']['series'])
            elif section.get('shared_table'):
                units.extend(column['units'] for column in section['shared_table']['columns'])
            elif section.get('shared_heatmap'):
                units.append(section['shared_heatmap']['descriptor']['units'])
            else:
                units.extend(section.get('units',[]))
    if not units:
        units = [{'value':None,'reason':'unknown'}]
    points = source.get('points') or []
    times = [p['t'] for p in points if isinstance(p,dict) and _time(p.get('t')) is not None]
    # Дефект печати декомпозиции (UI-приёмка 14.12.2026): kind=scientific
    # несёт ряды компонент в series_data -- показанный диапазон/число
    # точек считаются из НЕГО (честные показанные факты); observed из
    # ответа не фабрикуется.
    scientific = chart.get('kind') == 'scientific'
    if scientific:
        shown = sorted({
            p['t']
            for series_points in (chart.get('series_data') or {}).values()
            for p in (series_points or [])
            if isinstance(p,dict) and _time(p.get('t')) is not None
        })
        times = shown
        points_count = len(shown)
    else:
        points_count = len(points)
    counts = data.get('counts') or {}
    subject = {'name': source.get('column') or (snapshot.get('method') or {}).get('parameters',{}).get('selected_column') or dims.get('target_column') or snapshot.get('refs',{}).get('target_column'),
               'units': deepcopy(units), 'date_column': source.get('date_column') or dims.get('date_column') or snapshot.get('refs',{}).get('date_column'),
               'mode': dims.get('mode'), 'entity_column':dims.get('entity_column'),'entity_id':dims.get('entity_id')}
    description = (refs.get('column_metadata') or {}).get(subject['name']) or {}
    subject['display_name'] = source.get('display_name') or (description.get('display_name') or {}).get('value')
    notes=[]
    excluded=[(key,label) for key,label in [('excluded_bad_date','без даты'),('excluded_missing_value','без значения'),('excluded_non_finite_value','с бесконечным значением')] if _count(source.get(key))]
    if excluded:
        notes.append('Исключено: '+ '; '.join(f'{source[k]} {label}' for k,label in excluded))
    if source.get('was_resorted') is True:
        notes.append('Исходные строки отсортированы по времени; значения не изменены.')
    if source.get('render_mode') == 'scatter':
        notes.append('Повторяющиеся даты показаны отдельными точками без соединения; агрегация сущностей не выполнялась.')
    if source.get('gaps'):
        rule=source.get('gap_rule')
        notes.append(f"Разрывов: {len(source['gaps'])}. " + (rule if isinstance(rule,str) and rule.startswith('интервал') else 'Правило сохранено в метаданных результата.'))
    return {'version':SCIENCE_METADATA_VERSION,
            'caption_policy':'svis11.1/1',
            'timing':{'prepared_at':refs.get('presentation_generated_at')},
            'dataset':_dataset({'name':refs.get('dataset_name'),'source_kind':refs.get('dataset_source_kind'),'dataset_id':refs.get('dataset_id')}),
            'subject':subject,
            'coverage':{'input_rows':_count(source.get('input_count',counts.get('input_rows'))),
                        'valid_pairs':_count(source.get('valid_count',counts.get('valid_pairs'))),
                        'selected_rows':_count(source.get('selected_count',counts.get('selected_rows'))),
                        'displayed_points':points_count if chart.get('kind') in ('timeseries','scientific') else _count(counts.get('displayed_points')),
                        'displayed_rows':len(data['rows']) if isinstance(data.get('rows'),list) else None,
                        'matrix_rows':len(data['row_headings']) if isinstance(data.get('row_headings'),list) else None,
                        'matrix_columns':len(data['column_headings']) if isinstance(data.get('column_headings'),list) else None,
                        'sampling_method':source.get('sampling_method'),
                        'observed_start':_time(source.get('observed_start')),'observed_end':_time(source.get('observed_end')),
                        'displayed_start':min(times) if times else None,'displayed_end':max(times) if times else None,
                        'time_kind':source.get('time_kind')},
            'notes':notes}


def science_sheet_error(snapshot: dict[str, Any]) -> str | None:
    layout=(snapshot.get('print') or {}).get('layout_version')
    if layout is None:
        return None
    if layout != SCIENCE_LAYOUT_VERSION:
        return 'unknown science layout'
    if (snapshot.get('print') or {}).get('presenter_version') != 'pgv.print_presenter/2':
        return 'science layout requires shared presenter'
    if snapshot.get('schema_version') != 'pgv.visual_print_snapshot/1':
        return None
    m=snapshot.get('science_metadata')
    if not isinstance(m,dict) or m.get('version') != SCIENCE_METADATA_VERSION:
        return 'missing frozen science metadata'
    if not all(isinstance(m.get(k),dict) for k in ('dataset','subject','coverage')):
        return 'invalid science metadata groups'
    if not isinstance(m.get('notes'),list) or not all(isinstance(n,str) for n in m['notes']):
        return 'invalid science notes'
    for key in ('input_rows','valid_pairs','selected_rows','displayed_points','displayed_rows','matrix_rows','matrix_columns'):
        value=m['coverage'].get(key)
        if value is not None and _count(value) is None:
            return 'invalid science coverage'
    if m.get('caption_policy') not in (None,'svis11.1/1'):
        return 'unknown science caption policy'
    if m.get('caption_policy') and (not isinstance(m.get('timing'),dict) or (m['timing'].get('prepared_at') is not None and not isinstance(m['timing']['prepared_at'],str))):
        return 'invalid science timing'
    for group,keys in [('dataset',('name','dataset_id')),('subject',('name','display_name','date_column','entity_column','entity_id','mode'))]:
        if any(m[group].get(k) is not None and not isinstance(m[group][k],str) for k in keys):
            return 'invalid science labels'
    if m['dataset'].get('source_kind') not in (None,'file','db','demo'):
        return 'invalid science source kind'
    units=m['subject'].get('units')
    if not isinstance(units,list) or not units or any(not isinstance(u,dict) or not
        ((isinstance(u.get('value'),str) and bool(u['value']) and u.get('reason') is None) or
         (u.get('value') is None and isinstance(u.get('reason'),str) and bool(u['reason']))) for u in units):
        return 'invalid science units'
    for prefix in ('observed','displayed'):
        a,b=m['coverage'].get(prefix+'_start'),m['coverage'].get(prefix+'_end')
        if (a is None)!=(b is None) or (a is not None and (_time(a) is None or _time(b) is None or a>b)):
            return 'invalid science period'
    return None

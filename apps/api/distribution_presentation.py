"""Frozen distribution validation/transfer only; no scientific computation."""
from copy import deepcopy
import math

def frozen_triptych_source(data, selection):
    source = data.get('distribution')
    if not isinstance(source, dict) or not source.get('column') or source.get('column') != selection.get('selected_column'):
        raise ValueError('missing frozen source or selected column differs')
    finite=lambda x:isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
    count=lambda x:isinstance(x,int) and not isinstance(x,bool) and x>=0
    unit=source.get('units')
    if not isinstance(unit,dict) or not ((isinstance(unit.get('value'),str) and bool(unit['value']) and unit.get('reason') is None) or (unit.get('value') is None and isinstance(unit.get('reason'),str) and bool(unit['reason']))):
        raise ValueError('invalid units')
    for key in ('scatter','histogram'):
        if not isinstance(source.get(key),list):raise ValueError('missing '+key)
    if any(not isinstance(p,dict) or not finite(p.get('x')) or not finite(p.get('y')) for p in source['scatter']):raise ValueError('bad scatter')
    if any(not isinstance(b,dict) or not finite(b.get('x0')) or not finite(b.get('x1')) or b['x0']>=b['x1'] or not count(b.get('count')) for b in source['histogram']):raise ValueError('bad histogram')
    n=source.get('non_null_count')
    if not count(n) or not count(source.get('scatter_original_count')) or source['scatter_original_count']!=n or len(source['scatter'])>n or sum(b['count'] for b in source['histogram'])!=n:raise ValueError('inconsistent counts')
    kde=source.get('kde')
    if kde is None:
        if not isinstance(source.get('kde_not_applicable_reason'),str) or not source['kde_not_applicable_reason']:raise ValueError('missing KDE reason')
    elif not isinstance(kde,list) or not kde or any(not isinstance(p,dict) or not finite(p.get('x')) or not finite(p.get('y')) or p['y']<0 for p in kde):raise ValueError('bad KDE')
    return deepcopy(source)

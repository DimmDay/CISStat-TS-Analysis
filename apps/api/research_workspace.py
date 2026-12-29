"""PA-07 durable, non-executable workspaces. No model execution or quota claims.

Every mutation locks the existing run, as worker admission/publication does.
Tombstones keep accounting/audit and shared sources; they cannot resurrect runs.
"""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import json
import math
from uuid import uuid4

import numpy as np
import pandas as pd

from apps.api.session_store import (
    SESSION_SCHEMA_VERSION, session_to_dict, session_from_dict,
)

SCHEMA = 'research.workspace/1'
MAX_BYTES = 64 * 1024 * 1024


class WorkspaceConflict(ValueError):
    pass


def _encode(value):
    # Tagged scalars retain float precision, missing values, dates and dtypes.
    if value is pd.NA: return {'$scalar': 'NA'}
    if value is pd.NaT: return {'$scalar': 'NaT'}
    if isinstance(value, (pd.Timestamp, datetime)):
        return {'$scalar': 'timestamp', 'value': value.isoformat()}
    if isinstance(value, np.generic): return _encode(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return {'$scalar': 'float', 'value': str(value)}
    if value is None or isinstance(value, (str, bool, int, float)): return value
    if isinstance(value, dict):
        if any(not isinstance(k, str) for k in value):
            raise WorkspaceConflict('Состояние содержит неподдерживаемые ключи.')
        # Wrap dictionaries to avoid collisions with application-owned keys.
        return {'$map': {k: _encode(v) for k, v in value.items()}}
    if isinstance(value, (list, tuple)): return [_encode(v) for v in value]
    raise WorkspaceConflict('Состояние содержит неподдерживаемый тип; сохранение отменено.')


def _decode(value):
    if isinstance(value, list): return [_decode(v) for v in value]
    if not isinstance(value, dict): return value
    if '$map' in value: return {k: _decode(v) for k, v in value['$map'].items()}
    kind = value.get('$scalar')
    if kind == 'NA': return pd.NA
    if kind == 'NaT': return pd.NaT
    if kind == 'timestamp': return pd.Timestamp(value['value'])
    if kind == 'float' and value['value'] in ('nan', 'inf', '-inf'):
        return float(value['value'])
    raise WorkspaceConflict('Повреждённое сохранённое состояние.')


def encode_workspace(session):
    if session.dataset is None or session.dataframe is None:
        raise WorkspaceConflict('Рабочие данные отсутствуют.')
    doc = session_to_dict(session)
    doc.pop('dataframe_json', None)
    frame = session.dataframe
    if isinstance(frame.index, pd.MultiIndex) or isinstance(frame.columns, pd.MultiIndex):
        raise WorkspaceConflict('Многоуровневый индекс пока не поддерживает сохранение.')
    dtypes = []
    for dtype in frame.dtypes:
        if isinstance(dtype, pd.CategoricalDtype):
            dtypes.append({'category': list(dtype.categories), 'ordered': dtype.ordered})
        else: dtypes.append(str(dtype))
    raw = {'schema': SCHEMA, 'session': _encode(doc),
           'frame': _encode({'data': frame.to_numpy(dtype=object).tolist(),
               'columns': frame.columns.tolist(), 'index': frame.index.tolist(),
               'index_name': frame.index.name, 'columns_name': frame.columns.name,
               'index_dtype': str(frame.index.dtype), 'dtypes': dtypes})}
    # Strict JSON, no pickle, executable objects, NaN literals or default=str.
    wire = json.dumps(raw, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    if len(wire.encode('utf-8')) > MAX_BYTES:
        raise WorkspaceConflict('Рабочее состояние превышает лимит сохранения 64 МиБ.')
    return json.loads(wire)


def decode_workspace(raw):
    if not isinstance(raw, dict) or raw.get('schema') != SCHEMA:
        raise WorkspaceConflict('Версия рабочего состояния не поддерживается.')
    doc, frame = _decode(raw['session']), _decode(raw['frame'])
    if doc.get('session_schema_version') != SESSION_SCHEMA_VERSION:
        raise WorkspaceConflict('Версия сохранённой сессии не поддерживается.')
    result = session_from_dict(doc)
    df = pd.DataFrame(frame['data'], columns=frame['columns'])
    for i, dtype in enumerate(frame['dtypes']):
        if isinstance(dtype, dict):
            dtype = pd.CategoricalDtype(dtype['category'], ordered=dtype['ordered'])
        df.isetitem(i, df.iloc[:, i].astype(dtype))
    df.index = pd.Index(frame['index'], dtype=frame['index_dtype'], name=frame['index_name'])
    df.columns.name = frame['columns_name']
    result.dataframe = df
    return result


def workspace_info(store, run_id):
    if hasattr(store, '_workspace_records'):
        with store._lock:
            row = store._workspace_records.get(run_id, {})
            return {k: row.get(k) for k in ('saved_at', 'deleted_at')}
    with store._connect() as conn:
        row = conn.execute('SELECT saved_at,deleted_at FROM research_run_workspaces WHERE run_id=%s', (run_id,)).fetchone()
        return dict(zip(('saved_at', 'deleted_at'), row)) if row else {}


def _session_matches(run, session):
    return (session is not None and session.run_id == run.run_id
            and session.owner_account_id == run.owner_account_id
            and session.tenant_id == run.tenant_id
            and session.dataset is not None and session.dataframe is not None)


def _idle(session, ignored_ids=()):
    if session is None: return
    for family in ('model_jobs', 'tuning_jobs'):
        jobs = session.modeling_artifacts.get(family) or {}
        if any(j.get('status') in ('queued', 'pending', 'running', 'in_progress', 'cancelling', 'uncertain')
               for key,j in jobs.items() if isinstance(j, dict) and key not in ignored_ids):
            raise WorkspaceConflict('Есть выполняющиеся или неподтверждённые задания. Дождитесь их завершения.')


class WorkspaceTransaction:
    def __init__(self, store, run, cursor=None):
        self.store, self.run, self.cursor = store, run, cursor
        self.archived_worker_ids = set()

    def load(self):
        if self.cursor is None:
            return deepcopy(self.store._workspace_records.get(self.run.run_id, {}).get('payload'))
        self.cursor.execute('SELECT payload FROM research_run_workspaces WHERE run_id=%s', (self.run.run_id,))
        row = self.cursor.fetchone()
        return row[0] if row else None

    def save(self, payload):
        saved = datetime.now(timezone.utc).isoformat()
        if self.cursor is None:
            self.store._workspace_records[self.run.run_id] = dict(payload=deepcopy(payload), saved_at=saved)
            self.store._runs[self.run.run_id] = replace(self.store._runs[self.run.run_id], last_active_at=saved)
        else:
            self.cursor.execute('''INSERT INTO research_run_workspaces(run_id,payload,saved_at)
                VALUES (%s,%s::jsonb,%s) ON CONFLICT(run_id) DO UPDATE
                SET payload=EXCLUDED.payload,saved_at=EXCLUDED.saved_at
                WHERE research_run_workspaces.deleted_at IS NULL''', (self.run.run_id,json.dumps(payload),saved))
            self.cursor.execute('UPDATE research_runs SET last_active_at=%s WHERE run_id=%s', (saved,self.run.run_id))
        return saved

    def activate(self, session):
        from types import SimpleNamespace
        from apps.api.trace_events import make_trace_event, KNOWN_STAGES
        from apps.api.research_runs import CommitEventBatch
        from apps.api.delivery_outbox import layer1_mirror_task
        from apps.api.workers.connection import bind_connection
        stage = session.last_active_stage if session.last_active_stage in KNOWN_STAGES else 'upload'
        event = make_trace_event('run_resumed', stage=stage, node_id=None,
            run_id=self.run.run_id, payload={'mode': 'workspace'})
        task = layer1_mirror_task(session_id=session.session_id, run_id=self.run.run_id,
            events=[event], operation_id=event.event_id, idempotency_key=event.event_id)
        batch = CommitEventBatch(run=replace(self.run, session_id=session.session_id,
            status='active', last_active_at=event.ts), events=(event,),
            expected_context_id=self.run.context_id, idempotency_key=event.event_id,
            delivery_task=task)
        if self.cursor is None:
            self.store.commit_event_batch(batch)
        else:
            # Reuse the locked transaction for run + ledger + durable outbox.
            with bind_connection(self.cursor.connection, SimpleNamespace(_dsn=self.store._dsn, schema='public')):
                self.store.commit_event_batch(batch)
        session.append_trace_event(event)

    def delete(self, actor):
        now = datetime.now(timezone.utc).isoformat()
        if self.cursor is None:
            self.store._workspace_records[self.run.run_id] = dict(payload=None, deleted_at=now, deleted_by=actor)
        else:
            self.cursor.execute('''INSERT INTO research_run_workspaces(run_id,deleted_at,deleted_by)
                VALUES (%s,%s,%s) ON CONFLICT(run_id) DO UPDATE
                SET payload=NULL,deleted_at=EXCLUDED.deleted_at,deleted_by=EXCLUDED.deleted_by''', (self.run.run_id,now,actor))


@contextmanager
def run_guard(store, run_id):
    if hasattr(store, '_workspace_records'):
        with store._lock:
            run = store.get_run(run_id)
            if run is None: raise WorkspaceConflict('Исследование недоступно.')
            snapshots = {name: getattr(store, name).copy() for name in
                ('_runs', '_workspace_records', '_events', '_receipts', '_sequences')}
            try:
                with store._outbox.transaction():
                    yield WorkspaceTransaction(store, run)
            except BaseException:
                for name, value in snapshots.items(): setattr(store, name, value)
                raise
        return
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f'SELECT {store._RUN_COLUMNS} FROM research_runs WHERE run_id=%s FOR UPDATE', (run_id,))
        row = cur.fetchone()
        cur.execute('SELECT deleted_at FROM research_run_workspaces WHERE run_id=%s', (run_id,))
        tombstone = cur.fetchone()
        if not row or (tombstone and tombstone[0]):
            raise WorkspaceConflict('Исследование недоступно.')
        # Worker admission takes FOR SHARE on this same row. A concurrent new
        # job must observe the tombstone before it can commit its reservation.
        cur.execute("SELECT to_regclass('auth_worker_jobs')")
        ignored=set()
        if cur.fetchone()[0]:
            from apps.api.billing.operation_migrations import schema_ready
            ready=schema_ready(conn)
            exclusion="AND NOT EXISTS(SELECT 1 FROM auth_worker_operation_deletions d WHERE d.worker_id=j.worker_id AND d.account_id=j.account_id AND j.state='uncertain' AND j.fence>=d.fence_after)" if ready else ''
            cur.execute("SELECT 1 FROM auth_worker_jobs j WHERE run_id=%s AND kind<>'delivery' AND state IN ('queued','running','uncertain') "+exclusion+" LIMIT 1", (run_id,))
            if cur.fetchone(): raise WorkspaceConflict('Есть выполняющиеся или неподтверждённые задания.')
            if ready:
                cur.execute("SELECT j.external_id FROM auth_worker_jobs j JOIN auth_worker_operation_deletions d USING(worker_id) JOIN research_runs r ON r.run_id=j.run_id WHERE j.run_id=%s AND j.account_id=d.account_id AND j.account_id::text=r.owner_account_id::text AND j.fence>=d.fence_after AND j.kind='modeling'",(run_id,))
                ignored={r[0] for r in cur.fetchall()}
        tx=WorkspaceTransaction(store, store._run_from_row(row), cur)
        tx.archived_worker_ids=ignored
        yield tx


def _current_state(tx, sessions):
    session = sessions.get(tx.run.session_id) if tx.run.session_id else None
    if not _session_matches(tx.run, session): return None
    _idle(session, tx.archived_worker_ids)
    return session


def _fresh(run, session):
    if (run.context_id is not None and session.current_context_id() != run.context_id
            or run.data_revision is not None and session.data_revision != run.data_revision):
        raise WorkspaceConflict('Рабочее состояние устарело; данные исследования изменились.')


def save_current(store, sessions, run_id, pointer):
    with run_guard(store, run_id) as tx:
        if tx.run.session_id != pointer or tx.run.status == 'completed':
            raise WorkspaceConflict('Откройте актуальную рабочую сессию исследования.')
        session = _current_state(tx, sessions)
        if session is None: raise WorkspaceConflict('Рабочая сессия отсутствует.')
        _fresh(tx.run, session)
        return tx.save(encode_workspace(session))


def restore_workspace(store, sessions, run_id, validate=lambda session: None):
    with run_guard(store, run_id) as tx:
        if tx.run.status == 'completed':
            raise WorkspaceConflict('Завершённое исследование доступно только для просмотра.')
        session = _current_state(tx, sessions)
        payload = encode_workspace(session) if session is not None else tx.load()
        if payload is None:
            raise WorkspaceConflict('Рабочее состояние не сохранилось. Используйте восстановление исходного файла.')
        restored = decode_workspace(payload)
        if not _session_matches(tx.run, restored): raise WorkspaceConflict('Рабочее состояние недоступно.')
        _fresh(tx.run, restored)
        validate(restored)  # Current capabilities/actual frame before all writes.
        restored.session_id = uuid4().hex
        restored.storage_revision = 0
        # Historical trace stays in the same run; no model jobs are restarted.
        tx.activate(restored)
        sessions.save(restored)
        tx.save(encode_workspace(restored))
        return restored


def delete_research(store, sessions, run_id, actor):
    with run_guard(store, run_id) as tx:
        session = _current_state(tx, sessions)
        tx.delete(actor)
    # Tombstone is the access barrier even if cache deletion is unavailable.
    if session is not None:
        try: sessions.delete(session.session_id)
        except Exception: pass

"""Explicit additive 0042. A removal never substitutes for signed stop evidence."""
import hashlib
from pathlib import Path
from apps.api.accounts.personal_access_migrations import apply_migration as previous_apply
from apps.api.authentication.errors import AuthSchemaNotReady

VERSION = '0042_admin_worker_deletions'
SQL_TEXT = (Path(__file__).resolve().parents[1]/'migrations'/(VERSION+'.sql')).read_text(encoding='utf-8-sig').replace('\r\n','\n')
CHECKSUM = hashlib.sha256(SQL_TEXT.encode()).hexdigest()

def scalar(row, key):
    return row[key] if isinstance(row, dict) else row[0]

def readiness(c):
    def result(code):
        return {'contract':'admin.operation-removal/1','ready':code=='ready','code':code}
    row=c.execute("SELECT to_regclass('auth_schema_versions')").fetchone()
    if not row or not scalar(row,'to_regclass'):return result('auth_schema_missing')
    row=c.execute('SELECT checksum FROM auth_schema_versions WHERE version=%s',(VERSION,)).fetchone()
    table=c.execute("SELECT to_regclass('auth_worker_operation_deletions')").fetchone()
    exists=bool(table and scalar(table,'to_regclass'))
    if not row:
        fn=c.execute("SELECT to_regprocedure('auth_worker_operation_deletion_guard()')").fetchone()
        return result('unregistered_schema' if exists or (fn and scalar(fn,'to_regprocedure')) else 'migration_not_applied')
    if scalar(row,'checksum')!=CHECKSUM:return result('checksum_mismatch')
    if not exists:return result('table_missing')
    row=c.execute("SELECT count(*) AS n FROM pg_trigger WHERE NOT tgisinternal AND tgrelid='auth_worker_operation_deletions'::regclass AND tgname='auth_worker_operation_deletion_guard' AND tgenabled IN ('O','A')").fetchone()
    if scalar(row,'n')!=1:return result('guard_disabled')
    required={'worker_id','account_id','command_id','deleted_by','deleted_at','reason','prior_state','fence_before','fence_after','hold_retained','retained_micro_cu'}
    rows=c.execute("SELECT attname FROM pg_attribute WHERE attrelid='auth_worker_operation_deletions'::regclass AND attnum>0 AND NOT attisdropped").fetchall()
    if not required<={scalar(r,'attname') for r in rows}:return result('columns_missing')
    return result('ready')


def schema_ready(c):
    return readiness(c)['ready']

def check_schema(c):
    if not schema_ready(c): raise AuthSchemaNotReady()
    c.execute('SELECT worker_id,account_id,command_id,deleted_by,deleted_at,reason,prior_state,fence_before,fence_after,hold_retained,retained_micro_cu FROM auth_worker_operation_deletions LIMIT 0')
    row=c.execute("SELECT count(*) AS n FROM pg_trigger WHERE NOT tgisinternal AND tgrelid='auth_worker_operation_deletions'::regclass AND tgname='auth_worker_operation_deletion_guard' AND tgenabled IN ('O','A')").fetchone()
    if scalar(row,'n')!=1: raise AuthSchemaNotReady()

def apply_migration(c):
    with c.transaction():
        previous_apply(c)
        row=c.execute('SELECT checksum FROM auth_schema_versions WHERE version=%s',(VERSION,)).fetchone()
        if row:
            if scalar(row,'checksum')!=CHECKSUM: raise AuthSchemaNotReady()
            check_schema(c)
            return False
        c.execute(SQL_TEXT,prepare=False)
        c.execute('INSERT INTO auth_schema_versions(version,checksum) VALUES(%s,%s)',(VERSION,CHECKSUM))
        check_schema(c)
        return True

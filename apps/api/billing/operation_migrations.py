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

def schema_ready(c):
    row=c.execute("SELECT to_regclass('auth_schema_versions')").fetchone()
    if not row or not scalar(row,'to_regclass'): return False
    row=c.execute('SELECT checksum FROM auth_schema_versions WHERE version=%s',(VERSION,)).fetchone()
    if not row or scalar(row,'checksum')!=CHECKSUM: return False
    row=c.execute("SELECT to_regclass('auth_worker_operation_deletions')").fetchone()
    if not row or not scalar(row,'to_regclass'): return False
    row=c.execute("SELECT count(*) AS n FROM pg_trigger WHERE NOT tgisinternal AND tgrelid='auth_worker_operation_deletions'::regclass AND tgname='auth_worker_operation_deletion_guard' AND tgenabled IN ('O','A')").fetchone()
    return scalar(row,'n')==1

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

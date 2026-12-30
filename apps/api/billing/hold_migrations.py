"""Additive 0043, explicit release-time DDL; never invoked by HTTP commands."""
import hashlib
from pathlib import Path
from apps.api.billing.operation_migrations import apply_migration as previous_apply, readiness as previous_readiness, scalar
from apps.api.authentication.errors import AuthSchemaNotReady

VERSION='0043_admin_hold_decisions'
SQL_TEXT=(Path(__file__).resolve().parents[1]/'migrations'/(VERSION+'.sql')).read_text(encoding='utf-8-sig').replace('\r\n','\n')
CHECKSUM=hashlib.sha256(SQL_TEXT.encode()).hexdigest()

def readiness(c):
    def result(code):return dict(contract='admin.hold-decision/1',ready=code=='ready',code=code,migration=VERSION)
    if not previous_readiness(c)['ready']:return result('operation_schema_not_ready')
    row=c.execute('SELECT checksum FROM auth_schema_versions WHERE version=%s',(VERSION,)).fetchone()
    table=scalar(c.execute("SELECT to_regclass('auth_worker_hold_decisions')").fetchone(),'to_regclass')
    if not row:
        fn=scalar(c.execute("SELECT to_regprocedure('auth_worker_hold_decision_guard()')").fetchone(),'to_regprocedure')
        return result('unregistered_schema' if table or fn else 'migration_not_applied')
    if scalar(row,'checksum')!=CHECKSUM:return result('checksum_mismatch')
    if not table:return result('table_missing')
    guard=c.execute("SELECT 1 FROM pg_trigger WHERE tgrelid='auth_worker_hold_decisions'::regclass AND tgname='auth_worker_hold_decision_guard' AND NOT tgisinternal AND tgenabled IN ('O','A')").fetchone()
    if not guard:return result('guard_disabled')
    required={'worker_id','account_id','reservation_id','command_id','decided_by','closed_at','reason','decision','risk_accepted','fence_before','fence_after','reservation_version_before','held_micro_cu','charged_micro_cu','released_slots'}
    cols=c.execute("SELECT attname FROM pg_attribute WHERE attrelid='auth_worker_hold_decisions'::regclass AND attnum>0 AND NOT attisdropped").fetchall()
    if not required<={scalar(x,'attname') for x in cols}:return result('columns_missing')
    return result('ready')

def apply_migration(c):
    with c.transaction():
        previous_apply(c)
        status=readiness(c)
        if status['ready']:return False
        if status['code']!='migration_not_applied':raise AuthSchemaNotReady()
        c.execute(SQL_TEXT,prepare=False)
        c.execute('INSERT INTO auth_schema_versions(version,checksum) VALUES(%s,%s)',(VERSION,CHECKSUM))
        if not readiness(c)['ready']:raise AuthSchemaNotReady()
        return True

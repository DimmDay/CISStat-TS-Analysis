"""Pinned-image one-shot schema probe/apply. No container environment inspection."""
import json

CONTRACT='admin.operation-removal/1'
PROBE="""import json
apply_requested=__APPLY__
try:
 from apps.api.authentication.storage import PostgresAccessStore
 from apps.api.billing.operation_migrations import readiness,apply_migration
 from apps.api.billing.hold_migrations import readiness as hold_readiness,apply_migration as apply_hold_migration
 with PostgresAccessStore.from_env().transaction(readonly=not apply_requested) as tx:
  status=readiness(tx.connection)
  changed=False
  if apply_requested and status['code']=='migration_not_applied':
   changed=apply_migration(tx.connection)
   status=readiness(tx.connection)
  hold=hold_readiness(tx.connection)
  if status['ready']:
   if apply_requested and hold['code']=='migration_not_applied':
    changed=apply_hold_migration(tx.connection) or changed
    hold=hold_readiness(tx.connection)
   if not hold['ready']:status={**status,'ready':False,'code':hold['code']}
  status['hold_schema']=hold
  status['migration_applied']=changed
 print(json.dumps(status))
except Exception:
 print(json.dumps({'contract':'admin.operation-removal/1','ready':False,'code':'probe_or_migration_failed'}))
"""


def probe(compose,command,*,apply=False):
    raw=command(compose+['run','--rm','--no-deps','--pull','never','-T','--entrypoint','python','api','-c',PROBE.replace('__APPLY__','True' if apply else 'False')])
    try:result=json.loads(raw)
    except (TypeError,ValueError):raise ValueError('Operation schema probe returned no valid result') from None
    if not isinstance(result,dict) or result.get('contract')!=CONTRACT or type(result.get('ready')) is not bool:
        raise ValueError('Operation schema probe contract mismatch')
    hold=result.get('hold_schema')
    codes={'ready','migration_not_applied','operation_schema_not_ready','checksum_mismatch','table_missing','columns_missing','guard_disabled','unregistered_schema'}
    if not isinstance(hold,dict) or hold.get('contract')!='admin.hold-decision/1' or hold.get('migration')!='0043_admin_hold_decisions' or type(hold.get('ready')) is not bool or hold.get('code') not in codes or hold['ready']!=(hold['code']=='ready') or (result['ready'] and not hold['ready']):
        raise ValueError('Hold decision schema probe contract/status mismatch; no services were started')
    code=result.get('code')
    if code not in {'ready','migration_not_applied','auth_schema_missing','checksum_mismatch','table_missing','columns_missing','guard_disabled','unregistered_schema','probe_or_migration_failed'} or result['ready']!=(code=='ready'):
        raise ValueError('Operation schema probe status mismatch')
    if (apply and not result['ready']) or (not apply and not result['ready'] and code!='migration_not_applied'):
        raise ValueError('Operation deletion schema is not ready: '+code+'; no services were started')
    return result

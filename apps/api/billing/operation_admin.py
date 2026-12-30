"""Administrative removal fences computation; it never certifies process death."""
import json
from uuid import uuid4, UUID
from apps.api.authentication.context import auth_error
from apps.api.authentication.sessions import boundary
from apps.api.billing.resource_admin import ResourceAdminService, _check_schema, digest
from apps.api.billing.operation_migrations import schema_ready, readiness
from apps.api.billing.operation_context import context
from apps.api.workers.authority import WorkerAuthority
from apps.api.security_audit import build_audit_record


def require_schema(c):
    if not schema_ready(c): auth_error(503, 'operation_schema_not_ready')


def operation_view(c, account_id, worker_id, *, ready=None, hold_ready=None):
    from apps.api.billing.hold_migrations import readiness as hold_readiness
    if hold_ready is None:hold_ready=hold_readiness(c)['ready']
    if ready is None:ready=schema_ready(c)
    archived="d.deleted_at,d.reason,d.command_id" if ready else "NULL AS deleted_at,NULL AS reason,NULL AS command_id"
    join=" LEFT JOIN auth_worker_operation_deletions d USING(worker_id)" if ready else ''
    row=c.execute('SELECT j.*,'+archived+",r.state AS reservation_state,r.version AS reservation_version,CASE WHEN r.state IN ('pending','running') THEN r.held_cu ELSE 0 END AS retained_micro_cu FROM auth_worker_jobs j"+join+' LEFT JOIN auth_reservations r ON r.reservation_id=j.reservation_id WHERE j.worker_id=%s AND j.account_id=%s',(worker_id,account_id)).fetchone()
    if not row:auth_error(404,'operation_not_found')
    public=('worker_id','external_id','run_id','kind','state','fence','error_code','created_at','deadline','lease_until','deleted_at','reason','command_id','reservation_state')
    result={k:str(row[k]) if isinstance(row[k],UUID) else row[k].isoformat() if hasattr(row[k],'isoformat') else row[k] for k in public}
    result['reservation_version']=row['reservation_version']
    result['accrued_micro_cu']=str(row['accrued_cu'])
    result['deleted']=row['deleted_at'] is not None
    result['hold_retained']=row['reservation_state'] in ('pending','running')
    result['retained_micro_cu']=str(row['retained_micro_cu'] or 0)
    slots=c.execute("SELECT COALESCE(max(units),0) AS n FROM auth_reservation_allocations WHERE reservation_id=%s AND metric='concurrency'",(row['reservation_id'],)).fetchone()['n'] if row['reservation_id'] and result['hold_retained'] else 0
    result['retained_slots']=int(slots)
    result['can_delete']=ready and not result['deleted'] and row['kind'] in ('modeling','render') and row['state'] in ('queued','running','uncertain')
    decision=c.execute('SELECT r.response FROM auth_worker_hold_decisions h JOIN auth_resource_commands r USING(command_id) WHERE h.worker_id=%s AND h.account_id=%s',(worker_id,account_id)).fetchone() if hold_ready else None
    result['hold_decision']=decision['response'] if decision else None
    result['can_close_hold']=bool(hold_ready and result['deleted'] and result['hold_retained'] and row['kind'] in ('render','modeling') and row['state']=='uncertain' and not decision)
    result.update(context(c,row))
    if result['deleted']:result['blocks_research_deletion']=False
    return result


def operations_view(c, account_id, run_id=None):
    from apps.api.billing.hold_migrations import readiness as hold_readiness
    schema=readiness(c);ready=schema['ready'];hold_schema=hold_readiness(c);hold_ready=hold_schema['ready']
    exclusion='AND NOT EXISTS(SELECT 1 FROM auth_worker_operation_deletions d WHERE d.worker_id=j.worker_id)' if ready else ''
    query="FROM auth_worker_jobs j WHERE j.account_id=%s AND j.state IN ('queued','running','uncertain') "+exclusion
    params=(account_id,)
    if run_id is not None:query+=' AND j.run_id=%s';params+=(run_id,)
    count=c.execute('SELECT count(*) AS n '+query,params).fetchone()['n']
    ids=c.execute('SELECT j.worker_id '+query+' ORDER BY j.created_at,j.worker_id LIMIT 50',params).fetchall()
    jobs=[operation_view(c,account_id,r['worker_id'],ready=ready,hold_ready=hold_ready) for r in ids]
    history=[];total=0
    if ready:
        total=c.execute('SELECT count(*) AS n FROM auth_worker_operation_deletions WHERE account_id=%s',(account_id,)).fetchone()['n']
        history_query=('SELECT d.worker_id FROM auth_worker_operation_deletions d LEFT JOIN auth_worker_hold_decisions h USING(worker_id) WHERE d.account_id=%s ORDER BY COALESCE(h.closed_at,d.deleted_at) DESC,d.worker_id LIMIT 50' if hold_ready else 'SELECT worker_id FROM auth_worker_operation_deletions WHERE account_id=%s ORDER BY deleted_at DESC,worker_id LIMIT 50')
        archived=c.execute(history_query,(account_id,)).fetchall()
        history=[operation_view(c,account_id,r['worker_id'],ready=True,hold_ready=hold_ready) for r in archived]
    retained=[];retained_total=0
    if ready:
        q="FROM auth_worker_operation_deletions d JOIN auth_worker_jobs j USING(worker_id) JOIN auth_reservations r ON r.reservation_id=j.reservation_id WHERE d.account_id=%s AND r.state IN ('pending','running')"
        args=(account_id,)
        if run_id is not None:q+=' AND j.run_id=%s';args+=(run_id,)
        retained_total=c.execute('SELECT count(*) AS n '+q,args).fetchone()['n']
        ids=c.execute('SELECT j.worker_id '+q+' ORDER BY j.created_at,j.worker_id LIMIT 50',args).fetchall()
        retained=[operation_view(c,account_id,r['worker_id'],ready=True,hold_ready=hold_ready) for r in ids]
    return dict(jobs=jobs,jobs_total=count,deleted_operations=history,deleted_operations_total=total,operation_deletion_ready=ready,operation_schema=schema,hold_schema=hold_schema,retained_operations=retained,retained_operations_total=retained_total)


class OperationAdminService(ResourceAdminService):
    @boundary
    def read(self, token, origin, aid, wid):
        with self._tx() as tx:
            c=tx.connection; _check_schema(c)
            actor=self._admin(c,token,origin)
            if self._identity(c,actor['subject_id'])['kind']!='person': auth_error(403,'admin_role_required')
            self._target(c,aid);require_schema(c)
            return operation_view(c,aid,wid)

    @boundary
    def remove(self, token, origin, aid, wid, body):
        with self._tx() as tx:
            c=tx.connection;_check_schema(c)
            hint=self._admin(c,token,origin,lock=False)
            for account in sorted({UUID(str(aid)),hint['account_id']},key=str):
                c.execute('SELECT account_id FROM auth_accounts WHERE account_id=%s FOR UPDATE',(account,)).fetchone()
            actor=self._admin(c,token,origin,mutation=True)
            if self._identity(c,actor['subject_id'])['kind']!='person': auth_error(403,'admin_role_required')
            target=self._target(c,aid,lock=True);require_schema(c)
            key=digest(['admin.operation.remove/1',body.idempotency_key])
            payload=digest([str(aid),str(wid),body.model_dump(mode='json')])
            old=c.execute('SELECT payload_digest,response FROM auth_resource_commands WHERE account_id=%s AND actor_id=%s AND key_digest=%s',(aid,actor['subject_id'],key)).fetchone()
            if old:
                if old['payload_digest']!=payload: auth_error(409,'idempotency_conflict')
                return old['response']
            job=c.execute('SELECT * FROM auth_worker_jobs WHERE worker_id=%s AND account_id=%s FOR UPDATE',(wid,aid)).fetchone()
            if not job: auth_error(404,'operation_not_found')
            if job['kind'] not in ('modeling','render'): auth_error(409,'operation_service_managed')
            if job['fence']!=body.expected_fence or job['state'] not in ('queued','running','uncertain') or c.execute('SELECT 1 FROM auth_worker_operation_deletions WHERE worker_id=%s',(wid,)).fetchone():
                auth_error(409,'operation_changed')
            now=self._now(c); command=uuid4(); authority=WorkerAuthority(self.store,key='')
            # Locked queued state is the existing no-start/checkpoint boundary.
            # Running/uncertain are NEVER settled here, even after lease expiry.
            if job['state']=='queued':
                authority._settle(c,job,job['accrued_cu'])
                from apps.api.billing.wallet import settle_reservation, release_reservation
                settle_reservation(c,aid,job['reservation_id'],job['accrued_cu'],now)
                release_reservation(c,aid,job['reservation_id'],now)
            state='cancelled' if job['state']=='queued' else 'uncertain'
            c.execute('UPDATE auth_worker_jobs SET state=%s,fence=fence+1,error_code=%s WHERE worker_id=%s',(state,'admin_removed',wid))
            table='document_jobs' if job['kind']=='render' else 'analysis_sessions'
            if c.execute('SELECT to_regclass(%s) AS relation',(table,)).fetchone()['relation']:
                authority._terminal_projection(c,job,'admin_removed')
            reservation=c.execute('SELECT state,held_cu FROM auth_reservations WHERE reservation_id=%s',(job['reservation_id'],)).fetchone()
            held=bool(reservation and reservation['state'] in ('pending','running'))
            receipt=dict(deleted=True,worker_id=str(wid),account_id=str(aid),command_id=str(command),fence=job['fence']+1,hold_retained=held,retained_micro_cu=str(reservation['held_cu'] if held else 0),deleted_at=now.isoformat())
            c.execute('INSERT INTO auth_resource_commands VALUES(%s,%s,%s,%s,%s,%s::jsonb,%s)',(command,aid,actor['subject_id'],key,payload,json.dumps(receipt),now))
            c.execute('''INSERT INTO auth_worker_operation_deletions(worker_id,account_id,command_id,deleted_by,deleted_at,reason,prior_state,fence_before,fence_after,hold_retained,retained_micro_cu)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''',(wid,aid,command,actor['subject_id'],now,body.reason,job['state'],job['fence'],job['fence']+1,held,int(receipt['retained_micro_cu'])))
            record=build_audit_record('auth_worker_changed','allowed',actor_subject=str(actor['subject_id']),actor_via='auth_session',tenant_id=str(target['tenant_id']),resource_kind='worker_operation',resource_id=str(wid),policy_basis='PA-11 named ADMIN/MFA',details={'transition':'admin_removed','command_id':str(command),'reason':body.reason,'hold_retained':held,'fence':job['fence']+1})
            c.execute('INSERT INTO auth_audit_outbox(audit_id,payload) VALUES(%s,%s::jsonb)',(record['audit_id'],json.dumps(record)))
            return receipt

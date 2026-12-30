"""Audited risk acceptance. This never certifies that a process has stopped."""
import json
from uuid import UUID,uuid4
from apps.api.authentication.context import auth_error
from apps.api.authentication.sessions import boundary
from apps.api.billing.resource_admin import ResourceAdminService,_check_schema,digest
from apps.api.billing.hold_migrations import readiness
from apps.api.workers.authority import WorkerAuthority
from apps.api.billing.wallet import _pinned,settle_distribution,_posting
from apps.api.security_audit import build_audit_record


def settle_wallet(c,aid,rid,held,actual,now):
    allocations=_pinned(c,aid,rid)
    if not allocations:return  # Legacy budget-only reservations have no wallet allocation.
    if sum(units for _,units in allocations)!=held:auth_error(409,'hold_accounting_mismatch')
    for row,units in allocations:
        net=c.execute('SELECT COALESCE(sum(reserved_delta),0) AS n FROM auth_wallet_postings WHERE reservation_id=%s AND lot_id=%s',(rid,row['lot_id'])).fetchone()['n']
        if net!=units:auth_error(409,'hold_accounting_mismatch')
    spends,tails=settle_distribution(allocations,actual,now=now)
    for lid,units in spends:_posting(c,lid,'settle',reservation_id=rid,reserved_delta=-units,spent_delta=units)
    for lid,(destination,units) in tails:
        _posting(c,lid,'release',reservation_id=rid,reserved_delta=-units,**{('expired_delta' if destination=='expired' else 'available_delta'):units})


class HoldAdminService(ResourceAdminService):
    @boundary
    def decide(self,token,origin,aid,wid,body):
        with self._tx() as tx:
            c=tx.connection;_check_schema(c)
            hint=self._admin(c,token,origin,lock=False)
            for account in sorted({UUID(str(aid)),hint['account_id']},key=str):
                c.execute('SELECT account_id FROM auth_accounts WHERE account_id=%s FOR UPDATE',(account,)).fetchone()
            actor=self._admin(c,token,origin,mutation=True)
            if self._identity(c,actor['subject_id'])['kind']!='person':auth_error(403,'admin_role_required')
            target=self._target(c,aid,lock=True)
            if not readiness(c)['ready']:auth_error(503,'hold_schema_not_ready')
            key=digest(['admin.hold.decide/1',body.idempotency_key])
            payload=digest([str(aid),str(wid),body.model_dump(mode='json')])
            old=c.execute('SELECT payload_digest,response FROM auth_resource_commands WHERE account_id=%s AND actor_id=%s AND key_digest=%s',(aid,actor['subject_id'],key)).fetchone()
            if old:
                if old['payload_digest']!=payload:auth_error(409,'idempotency_conflict')
                return old['response']
            job=c.execute('SELECT * FROM auth_worker_jobs WHERE worker_id=%s AND account_id=%s FOR UPDATE',(wid,aid)).fetchone()
            if not job or str(job['tenant_id'])!=str(target['tenant_id']):auth_error(404,'operation_not_found')
            if job['kind'] not in ('render','modeling'):auth_error(409,'operation_service_managed')
            removed=c.execute('SELECT 1 FROM auth_worker_operation_deletions WHERE worker_id=%s AND account_id=%s',(wid,aid)).fetchone()
            if not removed or job['state']!='uncertain' or job['fence']!=body.expected_fence:auth_error(409,'hold_changed')
            reservation=c.execute('SELECT * FROM auth_reservations WHERE reservation_id=%s AND account_id=%s FOR UPDATE',(job['reservation_id'],aid)).fetchone()
            if not reservation or reservation['state'] not in ('pending','running') or reservation['version']!=body.expected_reservation_version:auth_error(409,'hold_changed')
            if reservation['tenant_id']!=job['tenant_id'] or reservation['subject_id']!=job['subject_id']:auth_error(409,'hold_accounting_mismatch')
            held=int(reservation['held_cu']);actual=int(job['accrued_cu']) if body.decision=='release' else held
            if actual>held or (reservation['state']=='pending' and actual):auth_error(409,'hold_changed')
            slots=c.execute("SELECT COALESCE(max(units),0) AS n FROM auth_reservation_allocations WHERE reservation_id=%s AND metric='concurrency'",(job['reservation_id'],)).fetchone()['n']
            now=self._now(c);command=uuid4()
            # Existing additive postings preserve scope chains, wallet sources and expiry.
            WorkerAuthority(self.store,key='')._settle(c,job,actual,'admin-hold:'+str(command))
            settle_wallet(c,aid,job['reservation_id'],held,actual,now)
            # Terminal state removes the global logical slot too; no stop_proof invented.
            c.execute("UPDATE auth_worker_jobs SET state='cancelled',fence=fence+1,error_code='admin_hold_closed',lease_until=NULL WHERE worker_id=%s",(wid,))
            receipt=dict(hold_closed=True,worker_id=str(wid),account_id=str(aid),command_id=str(command),decision=body.decision,reason=body.reason,closed_at=now.isoformat(),released_slots=int(slots),held_micro_cu=str(held),charged_micro_cu=str(actual),released_micro_cu=str(held-actual),execution_stop_confirmed=False,fence=job['fence']+1)
            c.execute('INSERT INTO auth_resource_commands VALUES(%s,%s,%s,%s,%s,%s::jsonb,%s)',(command,aid,actor['subject_id'],key,payload,json.dumps(receipt),now))
            c.execute('''INSERT INTO auth_worker_hold_decisions(worker_id,account_id,reservation_id,command_id,decided_by,closed_at,reason,decision,risk_accepted,fence_before,fence_after,reservation_version_before,held_micro_cu,charged_micro_cu,released_slots)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,true,%s,%s,%s,%s,%s,%s)''',(wid,aid,job['reservation_id'],command,actor['subject_id'],now,body.reason,body.decision,job['fence'],job['fence']+1,reservation['version'],held,actual,slots))
            record=build_audit_record('auth_worker_changed','allowed',actor_subject=str(actor['subject_id']),actor_via='auth_session',tenant_id=str(target['tenant_id']),resource_kind='worker_hold',resource_id=str(wid),policy_basis='PA-13 named ADMIN/MFA explicit risk acceptance',details={'transition':'admin_hold_closed','command_id':str(command),'decision':body.decision,'reason':body.reason,'charged_micro_cu':str(actual),'released_micro_cu':str(held-actual),'released_slots':int(slots),'execution_stop_confirmed':False})
            c.execute('INSERT INTO auth_audit_outbox(audit_id,payload) VALUES(%s,%s::jsonb)',(record['audit_id'],json.dumps(record)))
            return receipt

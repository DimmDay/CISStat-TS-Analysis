"""Named administrative risk decisions, using real PostgreSQL and HTTP/MFA."""
import os
import unittest
from uuid import uuid4
from unittest.mock import patch

@unittest.skipUnless(os.environ.get('CISSTAT_AUTH_TEST_DSN'), 'disposable PostgreSQL required')
class AdminHoldTests(unittest.TestCase):
    def test_legacy_mismatched_tenant_is_refused_without_financial_changes(self):
        with self.dep.http() as c:
            aid,job,claim,j=self.archived(c);before=self.o.finance()
            with self.dep.store.transaction() as tx:
                tx.connection.execute('ALTER TABLE auth_worker_jobs DISABLE TRIGGER auth13_job_guard')
                tx.connection.execute('UPDATE auth_worker_jobs SET tenant_id=%s WHERE worker_id=%s',(uuid4(),job['worker_id']))
                tx.connection.execute('ALTER TABLE auth_worker_jobs ENABLE TRIGGER auth13_job_guard')
            self.assertEqual(self.close(c,aid,j).status_code,404)
            self.assertEqual(self.o.finance(),before)
            self.assertFalse(self.dep.rows('auth_worker_hold_decisions'))

    def setUp(self):
        from tests.integration.test_admin_operations import AdminOperationTests
        from apps.api.billing.hold_migrations import apply_migration
        self.o=AdminOperationTests('test_queued_cancel_releases_reservation_and_tombstone_is_immutable')
        self.o.setUp();self.addCleanup(self.o.doCleanups)
        self.dep=self.o.dep;self.f=self.o.f
        with self.dep.store.transaction() as tx:apply_migration(tx.connection)

    def archived(self,c,paid=False,accrued=0):
        from apps.api.workers.authority import WorkerAuthority
        authority=WorkerAuthority(self.dep.store,self.dep.worker_key)
        if not paid:aid,job=self.o.prepare(c)
        else:
            from datetime import UTC,datetime,timedelta
            from apps.api.authentication.sessions import SessionService
            from apps.api.authentication.context import RequestContext
            from apps.api.billing.contract import Admission,Cost
            from tests.integration.authcert_harness import Deployment as D
            self.dep.admin_client(c)
            login='hold-paid-'+uuid4().hex
            identity,account=self.f.user(login);aid=str(account.account_id)
            allocated=self.f.allocate(c,self.f.view(c,aid),credit_micro_cu=100,concurrency=2,expand_parent_budgets=True)
            self.assertEqual(allocated.status_code,200,allocated.text)
            with self.dep.http() as user:
                D.login(user,login);D.upload(user)
                run=user.get('/v1/progress/trace').json()['run_id']
                e=SessionService(self.dep.store).verify(user.cookies.get('__Host-cisstat_auth'))
                with self.dep.store.transaction(readonly=True) as tx:
                    a=tx.accounts.get(e.account_id);u=tx.identities.get(e.subject_id)
                ctx=RequestContext(subject_id=e.subject_id,account_id=e.account_id,tenant_id=str(a.tenant_id),auth_method=e.auth_method,credential_id=e.credential_id,auth_session_id=e.auth_session_id,subject_version=u.subject_version,entitlement_version=a.entitlement_version)
                request=Admission(entry_id='api:GET:/v1/internal/rules/templates',resource_kind='run',resource_id=run,idempotency_key=uuid4().hex,payload={'test':'hold'},cost=Cost(micro_cu=10,version='native/1'),deadline=datetime.now(UTC)+timedelta(minutes=10),slots=1)
                job=authority.admit(ctx,request,kind='render',external_id='hold-native-'+uuid4().hex,run_id=run)
        claim=authority.claim(job['worker_id'])
        if accrued:
            import operator
            from apps.api.workers.process import run_bounded
            _,proof=run_bounded(operator.add,(1,1),timeout=5)
            proof=authority.seal_stop(claim,proof)
            authority.publish(claim,proof,publisher=lambda _:None,result_digest='1'*64,final=False,actual_cu=accrued)
            claim=authority.claim(job['worker_id'],phase=1)
        response=self.o.delete(c,aid,{**job,'fence':claim.fence});self.assertEqual(response.status_code,200,response.text)
        current=c.get(f'/v1/admin/resources/accounts/{aid}/operations/{job["worker_id"]}').json()
        return aid,job,claim,current

    def body(self,j,**kwargs):
        return dict(expected_fence=j['fence'],expected_reservation_version=j['reservation_version'],decision='release',accept_risk=True,reason='Исполнитель больше не нужен, принимаю риск',idempotency_key=uuid4().hex,**kwargs)

    def close(self,c,aid,j,body=None,csrf=True):
        from tests.integration.authcert_harness import Deployment as D,STANDALONE
        headers={'Origin':STANDALONE}
        if csrf:headers['X-CSRF-Token']=D.csrf(c)
        return c.post(f'/v1/admin/resources/accounts/{aid}/operations/{j["worker_id"]}/hold-decision',headers=headers,json=body or self.body(j))

    def test_zero_cu_deleted_research_releases_slot_without_forging_stop_and_replay_is_exact(self):
        from tests.integration.authcert_harness import Deployment as D,STANDALONE
        with self.dep.http() as c:
            aid,job,claim,j=self.archived(c)
            self.assertTrue(j['can_close_hold']);self.assertEqual(j['retained_slots'],1)
            deleted=c.delete('/v1/progress/runs/'+job['run_id'],headers={'Origin':STANDALONE,'X-CSRF-Token':D.csrf(c)})
            self.assertEqual(deleted.status_code,200,deleted.text)
            before=self.dep.rows('auth_usage_postings');body=self.body(j)
            first=self.close(c,aid,j,body);self.assertEqual(first.status_code,200,first.text)
            receipt=first.json();self.assertTrue(receipt['hold_closed']);self.assertEqual(receipt['charged_micro_cu'],'0');self.assertEqual(receipt['released_slots'],1)
            after=self.dep.rows('auth_usage_postings');self.assertGreater(len(after),len(before))
            self.assertEqual(self.close(c,aid,j,body).json(),receipt)
            self.assertEqual(after,self.dep.rows('auth_usage_postings'))
            v=self.f.view(c,aid);self.assertEqual(v['retained_operations_total'],0)
            row=next(x for x in self.dep.rows('auth_worker_jobs') if x['worker_id']==job['worker_id'])
            self.assertEqual(row['state'],'cancelled');self.assertIsNone(row['stop_proof']);self.assertEqual(row['error_code'],'admin_hold_closed')
            b=next(b for b in v['budgets'] if b['metric']=='concurrency');self.assertEqual(b['reserved'],'0')
            read=c.get(f'/v1/admin/resources/accounts/{aid}/operations/{job["worker_id"]}').json()
            self.assertEqual(read['hold_decision'],receipt);self.assertFalse(read['hold_retained'])

    def test_nonzero_cu_release_returns_unspent_reserve_to_pinned_wallet(self):
        with self.dep.http() as c:
            aid,job,claim,j=self.archived(c,paid=True)
            self.assertEqual(j['retained_micro_cu'],'10')
            response=self.close(c,aid,j);self.assertEqual(response.status_code,200,response.text)
            self.assertEqual(response.json()['released_micro_cu'],'10')
            lot=self.dep.rows('auth_wallet_lots')[0];self.assertEqual((lot['available'],lot['reserved'],lot['spent']),(100,0,0))

    def test_nonzero_cu_charge_spends_exact_reserve_once(self):
        with self.dep.http() as c:
            aid,job,claim,j=self.archived(c,paid=True);body={**self.body(j),'decision':'charge'}
            response=self.close(c,aid,j,body);self.assertEqual(response.status_code,200,response.text)
            self.assertEqual(response.json()['charged_micro_cu'],'10');self.assertEqual(response.json()['released_micro_cu'],'0')
            lot=self.dep.rows('auth_wallet_lots')[0];self.assertEqual((lot['available'],lot['reserved'],lot['spent']),(90,0,10))
            self.assertEqual(self.close(c,aid,j,body).json(),response.json())
            self.assertEqual(self.dep.rows('auth_wallet_lots')[0],lot)

    def test_requires_named_auth_csrf_risk_reason_and_exact_snapshot(self):
        with self.dep.http() as c:
            aid,job,claim,j=self.archived(c);before=self.o.finance()
            self.assertEqual(self.close(c,aid,j,csrf=False).status_code,403)
            for change,status in [({'accept_risk':False},422),({'accept_risk':1},422),({'reason':' '},422),({'actor':'someone'},422),({'expected_fence':j['fence']-1},409),({'expected_reservation_version':j['reservation_version']+1},409)]:
                self.assertEqual(self.close(c,aid,j,{**self.body(j),**change}).status_code,status,change)
            self.assertEqual(self.close(c,uuid4(),j).status_code,404)
            self.assertEqual(self.o.finance(),before)

    def test_missing_or_damaged_migration_refuses_and_does_not_change_finance(self):
        from apps.api.billing.hold_migrations import VERSION
        with self.dep.http() as c:
            aid,job,claim,j=self.archived(c);before=self.o.finance()
            with self.dep.store.transaction() as tx:tx.connection.execute('ALTER TABLE auth_worker_hold_decisions DISABLE TRIGGER auth_worker_hold_decision_guard')
            self.assertEqual(self.close(c,aid,j).status_code,503)
            self.assertEqual(self.o.finance(),before)
            self.assertFalse(self.f.view(c,aid)['hold_schema']['ready'])

    def test_audit_failure_rolls_back_slot_wallet_fence_and_receipt(self):
        with self.dep.http() as c:
            aid,job,claim,j=self.archived(c,paid=True);before=self.o.finance()
            with patch('apps.api.billing.hold_admin.build_audit_record',side_effect=RuntimeError('test audit failure')):
                self.assertEqual(self.close(c,aid,j).status_code,503)
            self.assertEqual(self.o.finance(),before);self.assertFalse(self.dep.rows('auth_worker_hold_decisions'))
            now=c.get(f'/v1/admin/resources/accounts/{aid}/operations/{job["worker_id"]}').json()
            self.assertEqual(now['fence'],j['fence']);self.assertTrue(now['hold_retained'])

    def test_late_publication_and_stop_cannot_charge_after_admin_decision(self):
        import operator
        from fastapi import HTTPException
        from apps.api.workers.authority import WorkerAuthority
        from apps.api.workers.process import run_bounded
        with self.dep.http() as c:
            aid,job,claim,j=self.archived(c,paid=True)
            authority=WorkerAuthority(self.dep.store,self.dep.worker_key)
            _,proof=run_bounded(operator.add,(1,1),timeout=5);proof=authority.seal_stop(claim,proof)
            self.assertEqual(self.close(c,aid,j).status_code,200)
            before=self.o.finance();published=[]
            with self.assertRaises(HTTPException):authority.publish(claim,proof,publisher=lambda _:published.append(True),result_digest='0'*64)
            authority.stopped(claim,proof,actual_cu=8)
            self.assertFalse(published);self.assertEqual(self.o.finance(),before)

    def test_decision_is_immutable_and_different_key_cannot_charge_twice(self):
        from apps.api.authentication.errors import RepositoryConflict
        with self.dep.http() as c:
            aid,job,claim,j=self.archived(c)
            body=self.body(j);self.assertEqual(self.close(c,aid,j,body).status_code,200)
            before=self.o.finance()
            self.assertEqual(self.close(c,aid,j,{**body,'decision':'charge'}).status_code,409)
            self.assertEqual(self.close(c,aid,j).status_code,409)
            for sql in ['DELETE FROM auth_worker_hold_decisions',"UPDATE auth_worker_hold_decisions SET reason='rewritten'"]:
                with self.assertRaises(RepositoryConflict):
                    with self.dep.store.transaction() as tx:tx.connection.execute(sql)
            self.assertEqual(self.o.finance(),before)

    def test_release_keeps_accrued_cost_and_returns_only_unspent_tail(self):
        with self.dep.http() as c:
            aid,job,claim,j=self.archived(c,paid=True,accrued=3)
            self.assertEqual(j['accrued_micro_cu'],'3')
            r=self.close(c,aid,j);self.assertEqual(r.status_code,200,r.text)
            self.assertEqual((r.json()['charged_micro_cu'],r.json()['released_micro_cu']),('3','7'))
            lot=self.dep.rows('auth_wallet_lots')[0];self.assertEqual((lot['available'],lot['reserved'],lot['spent']),(97,0,3))

    def test_exact_release_probe_installs_missing_0043_once_and_damaged_schema_refuses(self):
        import io,json,contextlib
        from scripts.pa12.operation_schema import PROBE
        from apps.api.billing.hold_migrations import VERSION
        with self.dep.http() as c:
            aid,job=self.o.prepare(c);before=self.o.finance()
            with self.dep.store.transaction() as tx:
                tx.connection.execute('DROP TABLE auth_worker_hold_decisions')
                tx.connection.execute('DROP FUNCTION auth_worker_hold_decision_guard()')
                tx.connection.execute('DELETE FROM auth_schema_versions WHERE version=%s',(VERSION,))
            def probe(apply):
                stream=io.StringIO()
                with contextlib.redirect_stdout(stream):exec(PROBE.replace('__APPLY__','True' if apply else 'False'),{})
                return json.loads(stream.getvalue())
            self.assertEqual(probe(False)['hold_schema']['code'],'migration_not_applied');self.assertEqual(self.o.finance(),before)
            self.assertTrue(probe(True)['hold_schema']['ready']);self.assertEqual(self.o.finance(),before)
            self.assertFalse(probe(True)['migration_applied'])
            with self.dep.store.transaction() as tx:tx.connection.execute('ALTER TABLE auth_worker_hold_decisions DISABLE TRIGGER auth_worker_hold_decision_guard')
            result=probe(True);self.assertFalse(result['ready']);self.assertEqual(result['hold_schema']['code'],'guard_disabled')

    def test_two_admin_decisions_serialize_one_posting_and_one_immutable_receipt(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from fastapi import HTTPException
        from apps.api.billing.hold_admin import HoldAdminService
        from apps.api.billing.resource_contract import HoldDecision
        from tests.integration.authcert_harness import STANDALONE
        with self.dep.http() as c:
            aid,job,claim,j=self.archived(c,paid=True);barrier=Barrier(2)
            service=HoldAdminService(self.dep.store);token=c.cookies.get('__Host-cisstat_auth')
            def decide(choice):
                body=HoldDecision(**{**self.body(j),'decision':choice});barrier.wait()
                try:return ('ok',service.decide(token,STANDALONE,aid,j['worker_id'],body))
                except HTTPException as e:return ('error',e.status_code)
            with ThreadPoolExecutor(max_workers=2) as pool:
                a=pool.submit(decide,'release');b=pool.submit(decide,'charge');results=[a.result(timeout=20),b.result(timeout=20)]
            self.assertEqual(sorted(x[0] for x in results),['error','ok']);self.assertEqual(next(x[1] for x in results if x[0]=='error'),409)
            self.assertEqual(len(self.dep.rows('auth_worker_hold_decisions')),1)
            lot=self.dep.rows('auth_wallet_lots')[0];self.assertEqual(lot['reserved'],0);self.assertIn(lot['spent'],(0,10));self.assertEqual(lot['available']+lot['spent'],100)

    def test_retained_queue_is_not_limited_to_latest_fifty_deletions(self):
        from apps.api.workers.authority import WorkerAuthority
        from apps.api.billing.contract import Admission,Cost
        with self.dep.http() as c:
            aid,job,claim,j=self.archived(c)
            self.assertEqual(self.f.allocate(c,self.f.view(c,aid),concurrency=None,limits={}).status_code,200)
            authority=WorkerAuthority(self.dep.store,self.dep.worker_key)
            ctx=authority._ctx(job)
            for i in range(50):
                request=Admission(entry_id='api:GET:/v1/internal/rules/templates',resource_kind='run',resource_id=job['run_id'],idempotency_key=uuid4().hex,payload={'test':i},cost=Cost(micro_cu=0,version='native/1'),deadline=job['deadline'],slots=0)
                later=authority.admit(ctx,request,kind='render',external_id='later-'+uuid4().hex,run_id=job['run_id'])
                self.assertEqual(self.o.delete(c,aid,later).status_code,200)
            v=self.f.view(c,aid)
            self.assertEqual(v['deleted_operations_total'],51)
            self.assertNotIn(str(job['worker_id']),{x['worker_id'] for x in v['deleted_operations']})
            self.assertEqual([x['worker_id'] for x in v['retained_operations']],[str(job['worker_id'])])
            self.assertEqual(self.close(c,aid,j).status_code,200)
            final=self.f.view(c,aid)
            self.assertEqual(final['retained_operations_total'],0)
            self.assertEqual(final['deleted_operations'][0]['worker_id'],str(job['worker_id']))
            self.assertTrue(final['deleted_operations'][0]['hold_decision']['hold_closed'])

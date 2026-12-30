"""Real named ADMIN/MFA worker removal; held usage is never guessed or erased."""
import os
import unittest
from uuid import uuid4

@unittest.skipUnless(os.environ.get('CISSTAT_AUTH_TEST_DSN'),'disposable PostgreSQL required')
class AdminOperationTests(unittest.TestCase):
    def setUp(self):
        from tests.integration.test_admin_resources import AdminResourceTests
        from apps.api.billing.operation_migrations import apply_migration
        self.f=AdminResourceTests('test_self_numeric_analysis_cap_enforced_without_trial_and_no_failed_charge')
        self.f.setUp();self.addCleanup(self.f.doCleanups);self.dep=self.f.dep
        with self.dep.store.transaction() as tx: apply_migration(tx.connection)

    def delete(self,c,aid,job,body=None,csrf=True):
        from tests.integration.authcert_harness import Deployment as D, STANDALONE
        h={'Origin':STANDALONE}
        if csrf:h['X-CSRF-Token']=D.csrf(c)
        return c.request('DELETE',f'/v1/admin/resources/accounts/{aid}/operations/{job["worker_id"]}',headers=h,
            json=body or {'expected_fence':job['fence'],'idempotency_key':uuid4().hex,'reason':'Исследование больше не актуально'})

    def finance(self):
        return {t:self.dep.rows(t) for t in ('auth_reservations','auth_usage_postings','auth_resource_budgets','auth_wallet_lots')}

    def test_same_worker_blocks_research_then_removal_preserves_holds_and_allows_delete(self):
        from tests.integration.authcert_harness import Deployment as D, STANDALONE
        with self.dep.http() as c:
            aid,_=self.f.held_admin(c)
            jobs=self.dep.rows('auth_worker_jobs');run=jobs[0]['run_id']
            v=self.f.view(c,aid)
            self.assertEqual({j['worker_id'] for j in v['jobs']},{str(j['worker_id']) for j in jobs})
            def delete_run():return c.delete('/v1/progress/runs/'+run,headers={'Origin':STANDALONE,'X-CSRF-Token':D.csrf(c)})
            self.assertEqual(delete_run().status_code,409)
            before=self.finance()
            for job in jobs:
                result=self.delete(c,aid,job)
                self.assertEqual(result.status_code,200,result.text)
                self.assertTrue(result.json()['deleted']);self.assertTrue(result.json()['hold_retained'])
            self.assertEqual(before,self.finance())
            self.assertEqual(self.f.view(c,aid)['jobs'],[])
            named=[r['payload'] for r in self.dep.rows('auth_audit_outbox') if r['payload'].get('details',{}).get('transition')=='admin_removed']
            self.assertEqual(len(named),2);self.assertTrue(all(r['actor_via']=='auth_session' for r in named))
            self.assertEqual(delete_run().status_code,200)
            from apps.api.research_runs import get_research_run_store
            self.assertIsNone(get_research_run_store().get_run(run))

    def test_csrf_stale_fence_and_idempotency_are_enforced(self):
        with self.dep.http() as c:
            aid,_=self.f.held_admin(c);job=self.dep.rows('auth_worker_jobs')[0];before=self.finance()
            self.assertEqual(self.delete(c,aid,job,csrf=False).status_code,403)
            body={'expected_fence':job['fence']-1,'idempotency_key':uuid4().hex,'reason':'Удалить ненужную операцию'}
            self.assertEqual(self.delete(c,aid,job,body).status_code,409)
            body['expected_fence']=job['fence']
            a=self.delete(c,aid,job,body);self.assertEqual(a.status_code,200,a.text)
            b=self.delete(c,aid,job,body);self.assertEqual(a.json(),b.json())
            body['reason']='Другая причина'
            self.assertEqual(self.delete(c,aid,job,body).status_code,409)
            self.assertEqual(before,self.finance())
            self.assertEqual(len(self.dep.rows('auth_worker_operation_deletions')),1)

    def prepare(self,c):
        from tests.integration.authcert_harness import Deployment as D
        self.dep.admin_client(c)
        aid=self.f.lookup(c,self=True)['accounts'][0]['account_id']
        D.upload(c);D.post(c,'/v1/session/date-column',json={'column':'date','confirmed':True})
        shown=c.get('/v1/session/dataset');run=c.get('/v1/progress/trace').json()['run_id']
        self.assertEqual(self.f.allocate(c,self.f.view(c,aid),concurrency=2).status_code,200)
        accepted=D.post(c,f'/v1/documentation/runs/{run}/visuals',json={'view_id':'upload.overview.tech_table','expected_context_id':shown.headers['X-Visual-Context-Id']})
        self.assertEqual(accepted.status_code,202,accepted.text)
        job=next(j for j in self.dep.rows('auth_worker_jobs') if j['external_id']==accepted.json()['job']['job_id'])
        return aid,job

    def test_queued_cancel_releases_reservation_and_tombstone_is_immutable(self):
        from apps.api.authentication.errors import RepositoryConflict
        with self.dep.http() as c:
            aid,job=self.prepare(c)
            result=self.delete(c,aid,job);self.assertEqual(result.status_code,200,result.text)
            self.assertFalse(result.json()['hold_retained'])
            reservation=next(r for r in self.dep.rows('auth_reservations') if r['reservation_id']==job['reservation_id'])
            self.assertEqual(reservation['state'],'released')
            self.assertTrue(all(b['reserved']==0 for b in self.dep.rows('auth_resource_budgets')))
            with self.assertRaises(RepositoryConflict):
                with self.dep.store.transaction() as tx:tx.connection.execute('DELETE FROM auth_worker_operation_deletions')
            with self.assertRaises(RepositoryConflict):
                with self.dep.store.transaction() as tx:tx.connection.execute("UPDATE auth_worker_operation_deletions SET reason='rewritten'")

    def test_running_fenced_late_publication_refused_genuine_stop_still_settles(self):
        import operator
        from fastapi import HTTPException
        from apps.api.workers.authority import WorkerAuthority
        from apps.api.workers.process import run_bounded
        with self.dep.http() as c:
            aid,job=self.prepare(c);worker=WorkerAuthority(self.dep.store,self.dep.worker_key)
            claim=worker.claim(job['worker_id']);job={**job,'fence':claim.fence}
            before=self.finance();response=self.delete(c,aid,job)
            self.assertEqual(response.status_code,200,response.text);self.assertTrue(response.json()['hold_retained'])
            self.assertEqual(before,self.finance())
            _,proof=run_bounded(operator.add,(1,1),timeout=5);proof=worker.seal_stop(claim,proof)
            called=[]
            with self.assertRaises(HTTPException) as error:
                worker.publish(claim,proof,publisher=lambda _:called.append(True),result_digest='0'*64)
            self.assertEqual(error.exception.status_code,409);self.assertFalse(called)
            self.assertEqual(before,self.finance())
            from tests.integration.authcert_harness import Deployment as D, STANDALONE
            deleted=c.delete('/v1/progress/runs/'+job['run_id'],headers={'Origin':STANDALONE,'X-CSRF-Token':D.csrf(c)})
            self.assertEqual(deleted.status_code,200,deleted.text)
            worker.stopped(claim,proof)
            state=c.get(f'/v1/admin/resources/accounts/{aid}/operations/{job["worker_id"]}')
            self.assertEqual(state.status_code,200,state.text);self.assertTrue(state.json()['deleted']);self.assertFalse(state.json()['hold_retained'])
            self.assertEqual(len(self.dep.rows('auth_worker_operation_deletions')),1)

    def test_mismatch_unknown_fields_duplicate_json_and_missing_migration_fail_closed(self):
        from tests.integration.authcert_harness import Deployment as D, STANDALONE
        with self.dep.http() as c:
            aid,job=self.prepare(c);before=self.finance()
            self.assertEqual(self.delete(c,uuid4(),job).status_code,404)
            _,other=self.dep.personal_user('pa11-other-'+uuid4().hex)
            self.assertEqual(self.delete(c,other.account_id,job).status_code,404)
            body={'expected_fence':job['fence'],'idempotency_key':uuid4().hex,'reason':'Удалить','actor':'admin'}
            self.assertEqual(self.delete(c,aid,job,body).status_code,422)
            response=c.request('DELETE',f'/v1/admin/resources/accounts/{aid}/operations/{job["worker_id"]}',headers={'Origin':STANDALONE,'X-CSRF-Token':D.csrf(c),'Content-Type':'application/json'},content='{"expected_fence":1,"expected_fence":2,"idempotency_key":"duplicate","reason":"test"}')
            self.assertEqual(response.status_code,422)
            with self.dep.store.transaction() as tx:tx.connection.execute('ALTER TABLE auth_worker_operation_deletions DISABLE TRIGGER auth_worker_operation_deletion_guard')
            self.assertEqual(self.delete(c,aid,job).status_code,503)
            response=c.delete('/v1/progress/runs/'+job['run_id'],headers={'Origin':STANDALONE,'X-CSRF-Token':D.csrf(c)})
            self.assertEqual(response.status_code,409)
            self.assertEqual(before,self.finance());self.assertEqual(self.dep.rows('auth_worker_operation_deletions'),[])

    def test_worker_claim_and_admin_removal_serialize_without_unfenced_result(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from fastapi import HTTPException
        from apps.api.workers.authority import WorkerAuthority
        from apps.api.billing.operation_admin import OperationAdminService
        from apps.api.billing.resource_contract import OperationRemoval
        from tests.integration.authcert_harness import STANDALONE
        with self.dep.http() as c:
            aid,job=self.prepare(c);gate=Barrier(2)
            worker=WorkerAuthority(self.dep.store,self.dep.worker_key)
            service=OperationAdminService(self.dep.store)
            token=c.cookies.get('__Host-cisstat_auth')
            body=OperationRemoval(expected_fence=job['fence'],idempotency_key=uuid4().hex,reason='Гонка удаления с запуском')
            def invoke(fn):
                gate.wait()
                try:return ('ok',fn())
                except HTTPException as e:return ('error',e.status_code)
            with ThreadPoolExecutor(max_workers=2) as pool:
                claim=pool.submit(invoke,lambda:worker.claim(job['worker_id']))
                remove=pool.submit(invoke,lambda:service.remove(token,STANDALONE,aid,job['worker_id'],body))
                results=[claim.result(timeout=15),remove.result(timeout=15)]
            self.assertEqual(sorted(r[0] for r in results),['error','ok'],results)
            self.assertEqual(next(r[1] for r in results if r[0]=='error'),409)
            row=next(j for j in self.dep.rows('auth_worker_jobs') if j['worker_id']==job['worker_id'])
            self.assertIn(row['state'],('running','cancelled'))
            if row['state']=='cancelled':
                self.assertEqual(len(self.dep.rows('auth_worker_operation_deletions')),1)
            else:self.assertEqual(self.dep.rows('auth_worker_operation_deletions'),[])

    def test_named_audit_failure_rolls_back_queued_refund_fence_and_receipt(self):
        from unittest.mock import patch
        with self.dep.http() as c:
            aid,job=self.prepare(c);before=self.finance()
            with patch('apps.api.billing.operation_admin.build_audit_record',side_effect=RuntimeError('test audit failure')):
                self.assertEqual(self.delete(c,aid,job).status_code,503)
            self.assertEqual(before,self.finance())
            self.assertEqual(self.dep.rows('auth_worker_operation_deletions'),[])
            current=next(j for j in self.dep.rows('auth_worker_jobs') if j['worker_id']==job['worker_id'])
            self.assertEqual(current['state'],'queued');self.assertEqual(current['fence'],job['fence'])

    def test_context_identifies_render_and_missing_schema_has_exact_reason(self):
        from apps.api.billing.operation_migrations import VERSION,apply_migration
        with self.dep.http() as c:
            aid,job=self.prepare(c)
            with self.dep.store.transaction() as tx:
                tx.connection.execute('DROP TABLE auth_worker_operation_deletions')
                tx.connection.execute('DROP FUNCTION auth_worker_operation_deletion_guard()')
                tx.connection.execute('DELETE FROM auth_schema_versions WHERE version=%s',(VERSION,))
            view=self.f.view(c,aid)
            self.assertFalse(view['operation_deletion_ready'])
            self.assertEqual(view['operation_schema']['code'],'migration_not_applied')
            item=next(j for j in view['jobs'] if j['worker_id']==str(job['worker_id']))
            self.assertEqual(item['research']['dataset_name'],'cert-monthly.csv')
            self.assertEqual(item['operation']['format'],'png')
            self.assertIn('Техническая информация',item['operation']['title'])
            self.assertEqual(item['operation']['view_id'],'upload.overview.tech_table')
            self.assertTrue(item['created_at']);self.assertFalse(item['can_delete'])
            before=self.finance()
            import io,json,contextlib
            from scripts.pa12.operation_schema import PROBE
            def probe(apply):
                output=io.StringIO()
                with contextlib.redirect_stdout(output):exec(PROBE.replace('__APPLY__','True' if apply else 'False'),{})
                return json.loads(output.getvalue())
            self.assertEqual(probe(False)['code'],'migration_not_applied');self.assertEqual(before,self.finance())
            self.assertTrue(probe(True)['ready']);self.assertEqual(before,self.finance())
            self.assertFalse(probe(True)['migration_applied'])
            view=self.f.view(c,aid);self.assertTrue(view['operation_schema']['ready'])
            item=next(j for j in view['jobs'] if j['worker_id']==str(job['worker_id']))
            self.assertTrue(item['can_delete']);self.assertEqual(self.delete(c,aid,job).status_code,200)
            self.assertEqual(self.f.view(c,aid)['jobs'],[])
            self.assertTrue(self.dep.rows('auth_worker_operation_deletions'))

    def test_disabled_guard_is_not_reported_as_missing_migration(self):
        with self.dep.http() as c:
            aid,job=self.prepare(c)
            with self.dep.store.transaction() as tx:tx.connection.execute('ALTER TABLE auth_worker_operation_deletions DISABLE TRIGGER auth_worker_operation_deletion_guard')
            v=self.f.view(c,aid)
            self.assertEqual(v['operation_schema']['code'],'guard_disabled')
            self.assertFalse(v['operation_deletion_ready'])
            self.assertEqual(self.delete(c,aid,job).status_code,503)

    def test_context_never_borrows_another_accounts_research_or_raw_descriptor(self):
        import json
        with self.dep.http() as c:
            aid,job=self.prepare(c)
            _,other=self.dep.personal_user('context-other-'+uuid4().hex)
            wid=uuid4()
            with self.dep.store.transaction() as tx:
                tx.connection.execute("INSERT INTO auth_worker_jobs(worker_id,kind,external_id,account_id,tenant_id,delegation,descriptor,input_digest,run_id,state,deadline,created_at) VALUES(%s,'delivery',%s,%s,%s,'{}',%s::jsonb,%s,%s,'queued',%s,%s)",(wid,'legacy-other-'+uuid4().hex,other.account_id,other.tenant_id,json.dumps({'provider_token':'DO-NOT-EXPOSE','model_id':'foreign-secret'}),'0'*64,job['run_id'],job['deadline'],job['created_at']))
            v=self.f.view(c,str(other.account_id));item=next(j for j in v['jobs'] if j['worker_id']==str(wid))
            self.assertIsNone(item['research']);self.assertFalse(item['context_available'])
            self.assertNotIn('DO-NOT-EXPOSE',json.dumps(v));self.assertNotIn('cert-monthly.csv',json.dumps(v));self.assertNotIn('foreign-secret',json.dumps(v))

    def test_readiness_distinguishes_checksum_mismatch_without_rewriting_history(self):
        from apps.api.billing.operation_migrations import VERSION,apply_migration
        from apps.api.authentication.errors import AuthSchemaNotReady
        with self.dep.http() as c:
            aid,job=self.prepare(c);before=self.finance()
            with self.dep.store.transaction() as tx:tx.connection.execute('UPDATE auth_schema_versions SET checksum=%s WHERE version=%s',('0'*64,VERSION))
            self.assertEqual(self.f.view(c,aid)['operation_schema']['code'],'checksum_mismatch')
            with self.assertRaises(AuthSchemaNotReady):
                with self.dep.store.transaction() as tx:apply_migration(tx.connection)
            self.assertEqual(before,self.finance())

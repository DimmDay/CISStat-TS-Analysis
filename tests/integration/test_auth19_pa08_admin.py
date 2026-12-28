"""PA-08: real named ADMIN/MFA sees its current Account and uses PA-07 commands."""
import os
import unittest
from dataclasses import replace
from uuid import uuid4

@unittest.skipUnless(os.environ.get("CISSTAT_AUTH_TEST_DSN"),"disposable PostgreSQL required")
class AdminResearchHTTPTests(unittest.TestCase):
    def setUp(self):
        from tests.integration import test_admin_resources as previous
        self.fixture=previous.AdminResourceTests("test_internal_unlimited_preserves_two_uncertain_holds_and_admits_png")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.dep=self.fixture.dep

    def get(self,c,path):
        from tests.integration.authcert_harness import STANDALONE
        return c.get(path,headers={"Origin":STANDALONE})

    def test_internal_admin_reads_only_current_account_without_spend(self):
        from tests.integration.authcert_harness import Deployment as D
        from apps.api.research_runs import PostgresResearchRunStore
        with self.dep.http() as c:
            self.dep.admin_client(c)
            D.upload(c,name="admin-owned.csv")
            own=self.get(c,"/v1/personal-account/runs").json()["rows"][0]
            store=PostgresResearchRunStore(self.dep.dsn)
            run=store.get_run(own["run_id"])
            identity,foreign=self.dep.personal_user("foreign-pa08",plan="professional")
            foreign_run=replace(run,run_id="pa08-foreign-"+uuid4().hex,
                owner_subject=str(identity.subject_id),
                owner_account_id=str(foreign.account_id),tenant_id=str(foreign.tenant_id))
            store.upsert_run(foreign_run)
            tables=("auth_analysis_claims","auth_resource_budgets","auth_reservations")
            before={t:self.dep.rows(t) for t in tables}
            overview=self.get(c,"/v1/personal-account/overview")
            listing=self.get(c,"/v1/personal-account/runs")
            self.assertEqual(overview.status_code,200,overview.text)
            self.assertEqual(listing.status_code,200,listing.text)
            self.assertEqual(overview.json()["context"]["plan"],"internal")
            self.assertTrue(overview.json()["capabilities"]["can_save_history"])
            self.assertEqual([r["run_id"] for r in listing.json()["rows"]],[run.run_id])
            self.assertNotIn(foreign_run.run_id,listing.text)
            self.assertEqual(before,{t:self.dep.rows(t) for t in tables})
            # The projection service is no-touch. HTTP entry uses the existing
            # common named-session verifier; that authenticated request may touch idle.
            from apps.api.authentication.csrf import AUTH_COOKIE
            from apps.api.personal_account.readers import PersonalAccountReadService
            reader=PersonalAccountReadService(self.dep.store,run_store=store)
            sessions=self.dep.rows("auth_sessions")
            from tests.integration.authcert_harness import STANDALONE
            reader.overview(c.cookies.get(AUTH_COOKIE),STANDALONE)
            reader.runs(c.cookies.get(AUTH_COOKIE),STANDALONE)
            self.assertEqual(sessions,self.dep.rows("auth_sessions"))
            for suffix in ("/workspace","/workspace/restore"):
                denied=D.post(c,f"/v1/progress/runs/{foreign_run.run_id}"+suffix)
                self.assertEqual(denied.status_code,404,denied.text)

    def test_admin_can_save_continue_and_delete_own_research_with_csrf(self):
        from tests.integration.authcert_harness import Deployment as D, STANDALONE
        with self.dep.http() as c:
            self.dep.admin_client(c)
            D.upload(c,name="admin-lifecycle.csv")
            run=self.get(c,"/v1/personal-account/runs").json()["rows"][0]["run_id"]
            base=f"/v1/progress/runs/{run}"
            saved=D.post(c,base+"/workspace")
            self.assertEqual(saved.status_code,200,saved.text)
            restored=D.post(c,base+"/workspace/restore")
            self.assertEqual(restored.status_code,200,restored.text)
            self.assertEqual(restored.json()["run_id"],run)
            self.assertEqual(restored.json()["mode"],"workspace")
            denied=c.delete(base,headers={"Origin":STANDALONE})
            self.assertEqual(denied.status_code,403,denied.text)
            deleted=c.delete(base,headers={"Origin":STANDALONE,"X-CSRF-Token":D.csrf(c)})
            self.assertEqual(deleted.status_code,200,deleted.text)
            self.assertFalse(deleted.json()["quota_refunded"])
            self.assertEqual(self.get(c,"/v1/personal-account/runs").json()["rows"],[])
            self.assertEqual(D.post(c,base+"/workspace/restore").status_code,404)

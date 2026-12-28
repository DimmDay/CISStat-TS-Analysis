"""Real named ADMIN deletion across the 20-row boundary, on disposable PG."""
import os
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode


@unittest.skipUnless(os.environ.get("CISSTAT_AUTH_TEST_DSN"),"disposable PG required")
class AdminDeletePagingTests(unittest.TestCase):
    def setUp(self):
        from tests.integration.test_auth19_pa08_admin import AdminResearchHTTPTests
        self.fixture=AdminResearchHTTPTests("test_admin_can_save_continue_and_delete_own_research_with_csrf")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.dep=self.fixture.dep

    def test_delete_second_page_then_all_twenty_including_current_run(self):
        from tests.integration.authcert_harness import Deployment as D, STANDALONE
        from apps.api.research_runs import PostgresResearchRunStore
        with self.dep.http() as c:
            self.dep.admin_client(c)
            D.upload(c,name="delete-pages.csv")
            def listing(**query):
                result=c.get('/v1/personal-account/runs?'+urlencode(query),headers={'Origin':STANDALONE})
                self.assertEqual(result.status_code,200,result.text)
                return result.json()
            store=PostgresResearchRunStore(self.dep.dsn)
            original=store.get_run(listing()['rows'][0]['run_id'])
            for i in range(22):
                date=(datetime.now(timezone.utc)-timedelta(days=i+1)).isoformat()
                store.upsert_run(replace(original,run_id=f'pa09-old-{i}',session_id=f'pa09-session-{i}',created_at=date,last_active_at=date))
            first=listing(limit=20)
            self.assertEqual(len(first['rows']),20)
            self.assertIsNotNone(first['next_cursor'])
            second=listing(limit=20,cursor=first['next_cursor'])
            self.assertEqual(len(second['rows']),3)
            for row in second['rows']+first['rows']:
                response=c.delete('/v1/progress/runs/'+row['run_id'],headers={'Origin':STANDALONE,'X-CSRF-Token':D.csrf(c)})
                self.assertEqual(response.status_code,200,response.text)
                self.assertTrue(response.json()['deleted'])
                self.assertFalse(response.json()['quota_refunded'])
                self.assertNotIn(row['run_id'],[r['run_id'] for r in listing(limit=20)['rows']])
            self.assertEqual(listing(limit=20)['rows'],[])

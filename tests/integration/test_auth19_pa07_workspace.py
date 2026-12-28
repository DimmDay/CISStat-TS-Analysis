"""PA-07 native PostgreSQL roundtrip, locking and storage/admission fences."""
import os
import threading
import unittest
from dataclasses import replace
from uuid import uuid4

import psycopg
from psycopg.conninfo import make_conninfo

from tests.unit.test_auth19_pa07_workspace import WorkspaceTests
from apps.api.research_runs import PostgresResearchRunStore
from apps.api.research_workspace import run_guard, delete_research, WorkspaceConflict


class NativeWorkspaceTests(WorkspaceTests):
    def setUp(self):
        super().setUp()
        dsn = os.environ.get('CISSTAT_AUTH_TEST_DSN')
        if not dsn:
            self.fail('PA-07 native tests require a disposable CISSTAT_AUTH_TEST_DSN')
        # Isolated schema; no existing data/authority tables are modified.
        self.schema = 'pa07_' + uuid4().hex[:16]
        with psycopg.connect(dsn, autocommit=True) as conn:
            conn.execute('CREATE SCHEMA ' + self.schema)
        self.dsn = make_conninfo(dsn, options='-csearch_path=' + self.schema)
        self.addCleanup(self.drop_schema, dsn)
        self.runs = PostgresResearchRunStore(self.dsn)
        self.runs.upsert_run(self.run)
        self.run = self.runs.get_run(self.run.run_id)

    def drop_schema(self, dsn):
        with psycopg.connect(dsn, autocommit=True) as conn:
            conn.execute('DROP SCHEMA ' + self.schema + ' CASCADE')

    def test_delete_blocks_every_read_and_resurrection(self):
        from apps.api.research_workspace import save_current, restore_workspace
        save_current(self.runs, self.sessions, self.run.run_id, 'original')
        delete_research(self.runs, self.sessions, self.run.run_id, 'author')
        self.assertIsNone(self.runs.get_run(self.run.run_id))
        self.assertEqual(self.runs.list_runs(), [])
        self.assertEqual(self.runs.list_runs_scoped(account_id=self.run.owner_account_id,tenant_id='tenant')[0], [])
        with self.assertRaises(psycopg.errors.CheckViolation):
            self.runs.upsert_run(self.run)
        with self.assertRaises(WorkspaceConflict):
            restore_workspace(self.runs,self.sessions,self.run.run_id)

    def test_tombstone_survives_repeat_migration_and_cannot_be_removed(self):
        from apps.api.research_runs import run_migrations
        delete_research(self.runs,self.sessions,self.run.run_id,'author')
        with psycopg.connect(self.dsn) as conn: run_migrations(conn)
        for statement in ('DELETE FROM research_run_workspaces WHERE run_id=%s',
                          "UPDATE research_run_workspaces SET deleted_at=NULL WHERE run_id=%s"):
            with self.assertRaises(psycopg.errors.CheckViolation):
                with psycopg.connect(self.dsn) as conn: conn.execute(statement,(self.run.run_id,))
        self.assertIsNone(self.runs.get_run(self.run.run_id))

    def test_active_authority_job_blocks_deletion_even_without_session_job_hint(self):
        with psycopg.connect(self.dsn) as conn:
            conn.execute('CREATE TABLE auth_worker_jobs(run_id text,kind text,state text)')
            conn.execute("INSERT INTO auth_worker_jobs VALUES (%s,'modeling','uncertain')", (self.run.run_id,))
        with self.assertRaises(WorkspaceConflict):
            delete_research(self.runs,self.sessions,self.run.run_id,'author')
        self.assertIsNotNone(self.runs.get_run(self.run.run_id))

    def test_run_lock_serializes_concurrent_writes_and_tombstone_is_authoritative(self):
        finished = threading.Event()
        failures = []
        def writer():
            try:
                self.runs.upsert_run(self.run)
            except psycopg.errors.CheckViolation:
                failures.append('deleted')
            finally: finished.set()
        with run_guard(self.runs, self.run.run_id) as tx:
            tx.delete('author')
            thread = threading.Thread(target=writer)
            thread.start()
            self.assertFalse(finished.wait(0.1))
        thread.join(5)
        self.assertTrue(finished.is_set())
        self.assertEqual(failures, ['deleted'])
        self.assertIsNone(self.runs.get_run(self.run.run_id))



# Real cookie/CSRF/Account/ownership HTTP path, with isolated PostgreSQL.
from tests.integration.test_auth09_objects import OwnershipSQLTests, ORIGIN
from apps.api.research_workspace import workspace_info


class WorkspaceHTTPTests(OwnershipSQLTests):
    def test_save_expire_continue_keeps_run_and_never_issues_a_new_claim(self):
        client = self.client()
        session, run = self.demo(client)
        before = session.dataframe.copy(deep=True)
        saved = self.post(client, f'/v1/progress/runs/{run.run_id}/workspace')
        self.assertEqual(saved.status_code, 200, saved.text)
        self.sessions.delete(session.session_id)
        # Removing the expired pointer mirrors a new browser session.
        client.cookies.delete('cisstat_session_id', domain='ownership.example', path='/')
        restored = self.post(client, f'/v1/progress/runs/{run.run_id}/workspace/restore')
        self.assertEqual(restored.status_code, 200, restored.text)
        self.assertEqual(restored.json()['run_id'], run.run_id)
        self.assertEqual(restored.json()['mode'], 'workspace')
        state = self.sessions.get(client.cookies.get('cisstat_session_id'))
        import pandas as pd
        pd.testing.assert_frame_equal(state.dataframe, before)
        self.assertEqual(state.run_id, run.run_id)
        self.assertEqual(len([r for r in self.runs.list_runs() if r.run_id == run.run_id]), 1)
        self.assertEqual(self.runs.list_events(run.run_id)[-1].event_type, 'run_resumed')

    def delete_http(self, client, run_id):
        proof = client.get('/v1/auth/csrf', headers={'Origin': ORIGIN}).json()['csrf_token']
        return client.delete(f'/v1/progress/runs/{run_id}', headers={'Origin':ORIGIN,'X-CSRF-Token':proof})

    def test_delete_closes_named_and_stale_cookie_reads(self):
        client = self.client()
        session, run = self.demo(client)
        result = self.delete_http(client, run.run_id)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertFalse(result.json()['quota_refunded'])
        self.assertIsNone(self.runs.get_run(run.run_id))
        client.cookies.set('cisstat_session_id', session.session_id, domain='ownership.example', path='/')
        for path in (f'/v1/progress/runs/{run.run_id}', f'/v1/progress/runs/{run.run_id}/report'):
            self.assertEqual(client.get(path).status_code, 404)
        self.assertEqual(self.post(client,f'/v1/progress/runs/{run.run_id}/workspace/restore').status_code,404)

    def test_other_account_denied_for_every_workspace_mutation(self):
        owner = self.client()
        session, run = self.demo(owner)
        foreign = self.client(self.other)
        for suffix in ('workspace', 'workspace/restore'):
            result = self.post(foreign, f'/v1/progress/runs/{run.run_id}/{suffix}')
            self.assertEqual(result.status_code,404,result.text)
        result = self.delete_http(foreign,run.run_id)
        self.assertEqual(result.status_code,404,result.text)
        self.assertIsNotNone(self.runs.get_run(run.run_id))

    def test_member_cannot_delete_a_colleagues_research(self):
        session, run = self.demo(self.client())
        result = self.delete_http(self.client(member=True),run.run_id)
        self.assertEqual(result.status_code,403,result.text)
        self.assertIsNotNone(self.runs.get_run(run.run_id))

    def test_commands_require_csrf_before_any_state_change(self):
        client = self.client()
        session, run = self.demo(client)
        for suffix in ('workspace','workspace/restore'):
            result = client.post(f'/v1/progress/runs/{run.run_id}/{suffix}',json={})
            self.assertEqual(result.status_code,403,result.text)
        self.assertEqual(client.delete(f'/v1/progress/runs/{run.run_id}').status_code,403)
        self.assertEqual(workspace_info(self.runs,run.run_id),{})




from tests.integration.test_auth13_workers import WorkerSQLTests


class WorkspaceWorkerTests(WorkerSQLTests):
    def test_old_session_cannot_admit_a_job_after_workspace_switch(self):
        from apps.api.research_workspace import restore_workspace
        restore_workspace(self.runs,self.sessions,self.r.run_id)
        self.error(lambda:self.queued('late-after-switch'),409,'worker_fenced')
        self.assertEqual(self.rows('auth_worker_jobs'),[])
        self.assertEqual(self.rows('auth_reservations'),[])

    def test_deleted_run_cannot_admit_a_late_job_or_reserve_budget(self):
        delete_research(self.runs,self.sessions,self.r.run_id,self.ctx.subject_id)
        self.error(lambda:self.queued('late-after-delete'),404,'scientific_object_not_found')
        self.assertEqual(self.rows('auth_worker_jobs'),[])
        self.assertEqual(self.rows('auth_reservations'),[])

    def test_real_queued_job_blocks_delete_and_workspace_switch(self):
        from apps.api.research_workspace import restore_workspace
        self.queued('busy-real')
        for action in (lambda:restore_workspace(self.runs,self.sessions,self.r.run_id),
                       lambda:delete_research(self.runs,self.sessions,self.r.run_id,self.ctx.subject_id)):
            with self.assertRaises(WorkspaceConflict): action()
        self.assertIsNotNone(self.runs.get_run(self.r.run_id))
        self.assertEqual(len(self.rows('auth_worker_jobs')),1)


def load_tests(loader, tests, pattern):
    suite = loader.loadTestsFromTestCase(NativeWorkspaceTests)
    for cls in (WorkspaceHTTPTests, WorkspaceWorkerTests):
        suite.addTests(cls(name) for name in cls.__dict__ if name.startswith('test_'))
    return suite

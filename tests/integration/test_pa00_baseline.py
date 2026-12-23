"""PA-00 observed behavior on real SQL, with existing synthetic AUTH fixtures.

No production DSN, real IdP/mail, new endpoints or patched runtime authority.
Known gaps are explicit versioned observations, not the desired future behavior.
"""
from datetime import datetime, timedelta
import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from apps.api.accounts.team import TeamService
from apps.api.authentication.context import resolve_verified_context
from scripts.pa00.verify_postgres import load_catalog
from tests.integration import test_auth04_sessions as person_fixture
from tests.integration import test_auth15_demo as demo_fixture
from tests.integration import test_auth19_email_oidc as external_fixture
from tests.integration import test_auth09_objects as history_fixture

OBSERVATIONS = {}
EXPECTED = {c['id']:c['expected'] for c in load_catalog()['cases']}
DSN = os.environ.get('CISSTAT_AUTH_TEST_DSN')


def observe(case, value):
    OBSERVATIONS[case] = value
    if value != EXPECTED[case]:
        raise AssertionError(f'PA-00 observation changed: {case}: {value!r} != {EXPECTED[case]!r}; review decision/catalog')


def denial(work):
    try:
        work()
    except HTTPException as exc:
        return exc.status_code, exc.detail.get('code') if isinstance(exc.detail, dict) else None
    raise AssertionError('Expected refusal did not occur')


def minutes(a, b):
    return int((a-b).total_seconds() // 60)


@unittest.skipUnless(DSN, 'mandatory PA-00 runner requires disposable PostgreSQL')
class PersonBaselineTests(unittest.TestCase):
    setUp = person_fixture.SessionSQLTests.setUp
    cleanup = person_fixture.SessionSQLTests.cleanup
    login = person_fixture.SessionSQLTests.login
    rows = person_fixture.SessionSQLTests.rows

    def test_issue_touch_and_absolute_cap(self):
        issued = self.login()
        start = self.now
        initial = self.rows('auth_sessions')[0]
        for hour in range(1, 12):
            self.now = start + timedelta(hours=hour)
            self.service.verify(issued.token)
        row = self.rows('auth_sessions')[0]
        observe('PERSON-01', dict(issued_idle=minutes(initial['idle_expires_at'],start),
                absolute=minutes(initial['absolute_expires_at'],start),
                touch_capped=row['idle_expires_at']==row['absolute_expires_at'],
                absolute_unchanged=row['absolute_expires_at']==initial['absolute_expires_at']))

    def test_no_touch_and_inclusive_idle_expiry(self):
        issued = self.login()
        before = self.rows('auth_sessions')[0]
        self.now += timedelta(minutes=5)
        self.service.verify(issued.token, touch=False)
        after = self.rows('auth_sessions')[0]
        self.now = before['idle_expires_at']
        status, code = denial(lambda:self.service.verify(issued.token, touch=False))
        observe('PERSON-02', dict(no_touch_unchanged=before==after, status=status, code=code))

    def test_expired_account_wallet_denial(self):
        from apps.api.billing.topup_migrations import apply_migration
        from apps.api.billing.wallet_views import WalletReadService
        with self.store.transaction() as tx:
            apply_migration(tx.connection)
            account = tx.accounts.get(self.account.account_id)
            tx.accounts.update(account.account_id, expected_version=account.entitlement_version,
                               plan="starter", plan_expires_at=self.now+timedelta(minutes=1))
        from apps.api.billing.wallet import WalletService
        from apps.api.accounts.team_migrations import apply_migration as apply_team
        with self.store.transaction() as tx:
            apply_team(tx.connection)
        wallet=WalletService(self.store)
        wallet.create_wallet(self.account.account_id, reason='PA00 synthetic wallet')
        wallet.issue_promotional(self.account.account_id, 1000000, origin_ref='pa00-test',
                                 expires_at=None, reason='PA00 synthetic credit')
        issued = self.login()
        active=WalletReadService(self.store, clock=lambda:self.now).wallet(
            issued.token,person_fixture.ORIGIN,self.account.account_id)
        before=self.rows('auth_wallet_lots')
        self.now += timedelta(minutes=1)
        status,code = denial(lambda:WalletReadService(self.store, clock=lambda:self.now).wallet(
            issued.token, person_fixture.ORIGIN, self.account.account_id))
        observe('WALLET-01', dict(active_available=active['available'],status=status,code=code,balance_unchanged=before==self.rows('auth_wallet_lots')))


@unittest.skipUnless(DSN, 'mandatory PA-00 runner requires disposable PostgreSQL')
class DemoBaselineTests(unittest.TestCase):
    setUp = demo_fixture.CampaignSQLTests.setUp
    cmd = demo_fixture.CampaignSQLTests.cmd
    enter = demo_fixture.CampaignSQLTests.enter
    rows = demo_fixture.CampaignSQLTests.rows

    def test_demo_issue_then_touch_gap(self):
        issued, _ = self.enter()
        initial = next(r for r in self.rows('auth_sessions') if r.get('demo_grant_id'))
        grant = self.rows('auth_demo_grants')[0]
        self.now += timedelta(minutes=1)
        self.sessions.verify(issued.token, touch=False)
        no_touch = next(r for r in self.rows('auth_sessions') if r.get('demo_grant_id'))
        self.sessions.verify(issued.token)
        after = next(r for r in self.rows('auth_sessions') if r.get('demo_grant_id'))
        observe('DEMO-01',dict(issued_idle=minutes(initial['idle_expires_at'],initial['issued_at']),
            grant_minutes=minutes(initial['absolute_expires_at'],initial['issued_at']),
            no_touch_unchanged=initial==no_touch,
            touched_idle_remaining=minutes(after['idle_expires_at'],self.now),
            touched_idle_equals_absolute=after['idle_expires_at']==after['absolute_expires_at'],
            grant_unchanged=grant==self.rows('auth_demo_grants')[0]))

    def test_demo_resume_preserves_grant_and_absolute_end(self):
        issued, marker = self.enter()
        before = self.rows('auth_demo_grants')[0]
        self.now += timedelta(minutes=15)
        status,_ = denial(lambda:self.sessions.verify(issued.token, touch=False))
        resumed = self.demo.resume(marker, demo_fixture.ORIGIN, old_token=issued.token)
        after = self.rows('auth_demo_grants')[0]
        self.now = before['expires_at']
        end_status,end_code=denial(lambda:self.demo.resume(marker, demo_fixture.ORIGIN))
        observe('DEMO-02',dict(idle_boundary_status=status, same_grant=before==after,
            same_absolute=datetime.fromisoformat(resumed.session['absolute_expires_at'])==before['expires_at'],
            end_status=end_status,end_code=end_code))

    def test_named_admin_mfa_and_participant_refusal(self):
        from apps.api.authentication.mfa import IssuedChallenge
        evidence=self.sessions.verify(self.token, touch=False)
        ctx=resolve_verified_context(evidence,store=self.store)
        challenge=self.sessions.login('admin15',demo_fixture.PASS,
            evidence.account_id, origin=demo_fixture.ORIGIN)
        participant,_=self.enter()
        denied,_=denial(lambda:self.demo.list(participant.token,demo_fixture.ORIGIN))
        observe('ADMIN-01',dict(role=ctx.role.value, mfa=ctx.mfa_verified_at is not None,
            password_requires_challenge=isinstance(challenge,IssuedChallenge),participant_status=denied))


@unittest.skipUnless(DSN, 'mandatory PA-00 runner requires disposable PostgreSQL')
class SelectBaselineTests(external_fixture.Auth19SQLTests):
    def setUp(self):
        super().setUp()
        from apps.api.accounts.team_migrations import apply_migration
        with self.store.transaction() as tx:
            apply_migration(tx.connection)
    cleanup = person_fixture.SessionSQLTests.cleanup
    login = person_fixture.SessionSQLTests.login
    rows = person_fixture.SessionSQLTests.rows
    begin_email = external_fixture.Auth19SQLTests.begin_email
    consume_email_token = external_fixture.Auth19SQLTests.consume_email_token
    begin_oidc = external_fixture.Auth19SQLTests.begin_oidc
    finish_oidc = external_fixture.Auth19SQLTests.finish_oidc
    linked_identity = external_fixture.Auth19SQLTests.linked_identity

    def target(self, issued):
        evidence=self.service.verify(issued.token,touch=False)
        with self.store.transaction() as tx:
            target=tx.accounts.create(evidence.subject_id,account_type='multi',plan='starter',seats=2)
        return target

    def test_password_selection_preserves_absolute(self):
        issued=self.login();target=self.target(issued)
        self.now+=timedelta(minutes=1)
        selected=TeamService(self.store,clock=lambda:self.now).select(issued.token,person_fixture.ORIGIN,target.account_id)
        status,_=denial(lambda:self.service.verify(issued.token,touch=False))
        observe('SELECT-01',dict(selected=selected.session['account_id']==str(target.account_id),
            same_absolute=selected.session['absolute_expires_at']==issued.session['absolute_expires_at'],
            same_family=selected.session['family_id']==issued.session['family_id'],old_status=status))

    def external_gap(self,case,issued):
        # PA03 reviewed transition: historical TypeError is repaired. Keep the
        # original case ids so regressions cannot silently drop from the suite.
        target=self.target(issued)
        before=next(r for r in self.rows('auth_sessions') if str(r['session_id'])==issued.session['session_id'])
        self.now += timedelta(minutes=1)
        selected=TeamService(self.store,clock=lambda:self.now).select(issued.token,person_fixture.ORIGIN,target.account_id)
        after=next(r for r in self.rows('auth_sessions') if str(r['session_id'])==selected.session['session_id'])
        status,_=denial(lambda:self.service.verify(issued.token,touch=False))
        observe(case,dict(credential_id_absent=before['credential_id'] is None and after['credential_id'] is None,
            selected=after['account_id']==target.account_id,
            same_absolute=after['absolute_expires_at']==before['absolute_expires_at'],
            same_family=after['family_id']==before['family_id'],
            same_auth_time=after['auth_time']==before['auth_time'],old_status=status))

    def test_passwordless_selection_gap(self):
        self.begin_email('pa00@example.test')
        issued=self.consume_email_token('pa00@example.test')
        self.external_gap('SELECT-02',issued)

    def test_oidc_selection_gap(self):
        self.linked_identity('pa00-oidc')
        query,_=self.finish_oidc(subject='pa00-oidc')
        issued=self.oidc.callback('pa00-code',query['state'],person_fixture.ORIGIN,'203.0.113.9')
        self.external_gap('SELECT-03',issued)


@unittest.skipUnless(DSN, 'mandatory PA-00 runner requires disposable PostgreSQL')
class HistoryBaselineTests(unittest.TestCase):
    setUp = history_fixture.OwnershipSQLTests.setUp
    cleanup = history_fixture.OwnershipSQLTests.cleanup
    client = history_fixture.OwnershipSQLTests.client
    post = history_fixture.OwnershipSQLTests.post
    demo = history_fixture.OwnershipSQLTests.demo

    def test_current_session_only_history(self):
        from apps.api.accounts.lifecycle import AccountChange,AccountLifecycle
        client=self.client();session,run=self.demo(client)
        with self.access.transaction(readonly=True) as tx:
            account=tx.accounts.get(self.account.account_id)
        AccountLifecycle(self.access).change(account.account_id,expected_version=account.entitlement_version,
            change=AccountChange(plan='demo'),reason='PA00 current-session-only baseline')
        path=f'/v1/progress/runs/{run.run_id}'
        current=client.get(path)
        restore=self.post(client,path+'/restore')
        client.cookies.delete('cisstat_session_id',domain='ownership.example',path='/')
        cross=client.get(path)
        observe('HISTORY-01',dict(current=current.status_code,restore=restore.status_code,
            cross_session=cross.status_code,restore_code=restore.json()['detail']['code']))

    def test_missing_source_preserves_run_and_pointer(self):
        from apps.api.research_runs import get_dataset_file_store
        client=self.client();session,run=self.demo(client)
        files=get_dataset_file_store()
        for p in files.uploads_dir.glob(run.dataset_fingerprint+'*'):
            p.unlink()
        self.assertIsNone(files.load(run.dataset_fingerprint))
        before=self.runs.get_run(run.run_id)
        pointer=client.cookies.get('cisstat_session_id')
        with self.access.transaction(readonly=True) as tx:
            count=tx.connection.execute('SELECT count(*) AS n FROM analysis_sessions').fetchone()['n']
        response=self.post(client,f'/v1/progress/runs/{run.run_id}/restore')
        with self.access.transaction(readonly=True) as tx:
            after=tx.connection.execute('SELECT count(*) AS n FROM analysis_sessions').fetchone()['n']
        observe('HISTORY-02',dict(status=response.status_code,missing_source='Исходный файл' in response.text,
            run_unchanged=self.runs.get_run(run.run_id)==before,
            pointer_unchanged=client.cookies.get('cisstat_session_id')==pointer,
            no_new_session=count==after))

    def test_raw_restore_preserves_run_and_ownership(self):
        client=self.client();session,run=self.demo(client)
        total=len(self.runs.list_runs())
        response=self.post(client,f'/v1/progress/runs/{run.run_id}/restore')
        self.assertEqual(response.status_code,200,response.text)
        body=response.json();after=self.runs.get_run(run.run_id)
        observe('HISTORY-03',dict(status=response.status_code,mode=body['mode'],
            same_run=body['run_id']==run.run_id,new_session=after.session_id!=session.session_id,
            same_owner=after.owner_subject==run.owner_subject and after.owner_account_id==run.owner_account_id,
            no_new_run=len(self.runs.list_runs())==total))

    def test_completed_and_abandoned_restore(self):
        client=self.client();_,run=self.demo(client)
        path=f'/v1/progress/runs/{run.run_id}/restore'
        self.runs.set_run_status(run.run_id,'completed')
        completed=self.post(client,path)
        self.runs.set_run_status(run.run_id,'abandoned')
        abandoned=self.post(client,path)
        observe('HISTORY-04',dict(completed=completed.status_code,abandoned=abandoned.status_code,
            resumed_status=self.runs.get_run(run.run_id).status))

    def test_foreign_account_and_missing_run_are_uniform(self):
        _,run=self.demo(self.client())
        foreign=self.client(self.other)
        existing=foreign.get(f'/v1/progress/runs/{run.run_id}')
        missing=foreign.get('/v1/progress/runs/RUN-00000000')
        observe('HISTORY-05',dict(existing=existing.status_code,missing=missing.status_code,
            same_code=existing.json()['detail']['code']==missing.json()['detail']['code']))

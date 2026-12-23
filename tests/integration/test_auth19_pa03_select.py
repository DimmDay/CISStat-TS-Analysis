"""PA03 rotation regressions; real disposable SQL and AUTH19 entry fixtures."""
from datetime import timedelta
from unittest.mock import patch
import unittest
from uuid import uuid4, UUID
from fastapi import HTTPException
from apps.api.accounts.team import TeamService
from tests.integration.test_auth19_email_oidc import Auth19SQLTests
from tests.integration.test_auth04_sessions import ORIGIN

class PA03SelectTests(Auth19SQLTests):
    def setUp(self):
        super().setUp()
        from apps.api.accounts.team_migrations import apply_migration
        with self.store.transaction() as tx:
            apply_migration(tx.connection)
        self.team = TeamService(self.store, clock=lambda:self.now)

    def email_session(self):
        self.begin_email('pa03@example.test')
        return self.consume_email_token('pa03@example.test')

    def target(self, issued):
        evidence=self.service.verify(issued.token,touch=False)
        with self.store.transaction() as tx:
            return tx.accounts.create(evidence.subject_id,account_type='multi',plan='starter',seats=2)

    def rotated(self, issued, *, mfa=False):
        target=self.target(issued)
        before=next(r for r in self.rows('auth_sessions') if str(r['session_id'])==issued.session['session_id'])
        if mfa:
            factor=uuid4()
            with self.store.transaction() as tx:
                c=tx.connection
                c.execute("INSERT INTO auth_mfa_factors(factor_id,subject_id,key_id,secret_cipher,last_step,created_at) VALUES (%s,%s,%s,%s,%s,%s)",(factor,before['subject_id'],'pa03-test',b'synthetic-unused-cipher',1,self.now))
                c.execute("INSERT INTO auth_session_mfa(session_id,factor_id,verified_at) VALUES (%s,%s,%s)",(before['session_id'],factor,self.now))
        self.now += timedelta(minutes=119)
        selected=self.team.select(issued.token,ORIGIN,target.account_id)
        after=next(r for r in self.rows('auth_sessions') if str(r['session_id'])==selected.session['session_id'])
        for key in ('family_id','absolute_expires_at','auth_time','session_epoch','subject_version','scopes','credential_id','credential_version','origin'):
            self.assertEqual(after[key],before[key],key)
        self.assertNotEqual(selected.token,issued.token)
        self.assertEqual(after['account_id'],target.account_id)
        self.assertLessEqual(after['idle_expires_at'],after['absolute_expires_at'])
        self.assertEqual(self.service.verify(selected.token,touch=False).account_id,str(target.account_id))
        self.error(lambda:self.service.verify(issued.token,touch=False),401)
        if mfa:
            proof=next(r for r in self.rows('auth_session_mfa') if r['session_id']==after['session_id'])
            self.assertEqual(proof['factor_id'],factor)
            self.assertEqual(proof['verified_at'],before['issued_at'])
        self.now=after['absolute_expires_at']
        self.error(lambda:self.service.verify(selected.token,touch=False),401)

    def test_email_rotation_preserves_mfa_and_family(self):
        self.rotated(self.email_session(),mfa=True)

    def test_oidc_rotation_preserves_family(self):
        self.linked_identity('pa03-oidc')
        query,_=self.finish_oidc(subject='pa03-oidc')
        issued=self.oidc.callback('pa03-code',query['state'],ORIGIN,'203.0.113.9')
        self.rotated(issued)

    def test_password_rotation_preserves_family(self):
        self.rotated(self.login())

    def test_external_refusals_and_transaction_rollback(self):
        issued=self.email_session(); target=self.target(issued)
        before=self.rows('auth_sessions')
        self.now += timedelta(minutes=1)
        self.error(lambda:self.team.select(issued.token,ORIGIN,uuid4()),404)
        self.assertEqual(before,self.rows('auth_sessions'))
        with patch.object(self.team,'_audit',side_effect=RuntimeError('synthetic rollback')):
            self.error(lambda:self.team.select(issued.token,ORIGIN,target.account_id),503)
        self.assertEqual(before,self.rows('auth_sessions'))
        self.assertEqual(self.service.verify(issued.token,touch=False).account_id,issued.session['account_id'])
        self.error(lambda:self.team.select(issued.token,'https://foreign.example',target.account_id),401)
        self.assertEqual(before,self.rows('auth_sessions'))

def load_tests(loader, tests, pattern):
    # AUTH19 fixtures are inherited, but their own module already runs them.
    return unittest.TestSuite(PA03SelectTests(name) for name in sorted(vars(PA03SelectTests)) if name.startswith('test_'))

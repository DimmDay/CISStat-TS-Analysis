"""PA04 real SQL projection/privacy/no-touch and historical origin regressions."""
from datetime import timedelta
import unittest
from apps.api.personal_account.readers import PersonalAccountReadService
from apps.api.accounts.team_migrations import apply_migration as apply_team
from tests.integration.test_auth04_sessions import ORIGIN
from tests.integration.test_pa01_readers import Pa01Fixture, DemoRunsTests
from tests.integration.test_personal_demo import PersonalDemoSQLTests
from tests.integration.test_personal_demo_http import STANDALONE
from tests.integration.test_arp04_resources import PersonalPeriodTests, D

class MultiProjectionTests(Pa01Fixture):
    def test_owner_member_share_resources_without_owner_detail(self):
        before=self.snapshot('auth_sessions','auth_wallet_lots','auth_resource_budgets')
        owner=self.reader.overview(self.token,ORIGIN)
        member=self.reader.overview(self.member_token,ORIGIN)
        self.assertEqual(owner['demo'],{'personal_trial':None,'campaign':None})
        self.assertEqual(member['demo'],owner['demo'])
        self.assertEqual(self.metric(owner,'team_seats'),self.metric(member,'team_seats'))
        self.assertEqual(self.cu_row(owner)['available'],self.cu_row(member)['available'])
        self.assertEqual(self.cu_row(member)['source_labels'],[])
        self.assertEqual(before,self.snapshot(*before))

class CampaignProjectionTests(DemoRunsTests):
    def setUp(self):
        super().setUp()
        with self.store.transaction() as tx:apply_team(tx.connection)

    def test_campaign_window_grant_retention_are_own_and_no_touch(self):
        before={t:self.rows(t) for t in ('auth_sessions','auth_demo_grants','auth_resource_budgets')}
        view=self.reader.overview(self.token,ORIGIN)
        demo=view['demo'];grant=before['auth_demo_grants'][0]
        self.assertIsNone(demo['personal_trial'])
        self.assertEqual(demo['campaign']['issued_at'],grant['issued_at'].isoformat())
        self.assertEqual(demo['campaign']['expires_at'],grant['expires_at'].isoformat())
        self.assertEqual(demo['campaign']['campaign_ends_at'],self.policy.ends_at.isoformat())
        self.assertEqual(demo['campaign']['cleanup_not_before'],(grant['expires_at']+timedelta(hours=self.policy.retention_hours)).isoformat())
        self.assertEqual(before,{t:self.rows(t) for t in before})
        self.assertFalse(any(k in str(demo) for k in ('grant_id','secret','password','email','campaign_id')))
        self.assertTrue(any(r['metric']=='demo_requests' for r in view['resources']))

    def test_other_participant_not_projected_and_resume_keeps_terms(self):
        first=self.reader.overview(self.token,ORIGIN)
        second,_=self.enter()
        other=self.reader.overview(second.token,ORIGIN)
        self.assertNotEqual(first['context']['account_id'],other['context']['account_id'])
        self.assertEqual(first['demo']['campaign']['expires_at'],other['demo']['campaign']['expires_at'])
        self.assertNotIn(other['context']['account_id'],str(first['demo']))
        self.now += timedelta(minutes=1)
        again=self.reader.overview(self.token,ORIGIN)
        self.assertEqual(first['demo'],again['demo'])

class PersonalTrialProjectionTests(PersonalDemoSQLTests):
    def test_trial_is_record_bound_and_preserves_no_touch(self):
        issued=self.signup('pa04@example.test')
        with self.store.transaction() as tx:apply_team(tx.connection)
        reader=PersonalAccountReadService(self.store,clock=lambda:self.f.now)
        before=self.rows('auth_sessions');records=self.rows('auth_personal_trials')
        view=reader.overview(issued.token,ORIGIN)
        trial=view['demo']['personal_trial']
        self.assertEqual(trial['state'],'active');self.assertEqual(view['access_origin']['origin'],'personal_trial')
        self.assertEqual(trial['expires_at'],records[0]['expires_at'].isoformat())
        self.assertIsNone(view['demo']['campaign'])
        self.assertEqual(before,self.rows('auth_sessions'));self.assertEqual(records,self.rows('auth_personal_trials'))

class PeriodProjectionTests(PersonalPeriodTests):
    def test_new_access_period_keeps_old_trial_historical(self):
        _,account,_,edit,issue=self.initialize()
        with self.dep.http() as admin:
            self.dep.admin_client(admin)
            self.assertEqual(D.post(admin,'/v1/admin/resources/lifecycle',json=edit).status_code,200)
            self.assertEqual(D.post(admin,'/v1/admin/resources/lifecycle',json=issue).status_code,200)
        from apps.api.authentication.csrf import AUTH_COOKIE
        with self.dep.http() as participant:
            self.dep.login(participant,'target')
            token=participant.cookies.get(AUTH_COOKIE)
            reader=PersonalAccountReadService(self.dep.store,clock=lambda:self.dep.now)
            before=self.dep.rows('auth_personal_trials')
            view=reader.overview(token,STANDALONE)
            self.assertEqual(view['access_origin']['origin'],'personal_access_period')
            self.assertEqual(view['demo']['personal_trial']['state'],'superseded')
            self.assertEqual(before,self.dep.rows('auth_personal_trials'))

def load_tests(loader,tests,pattern):
    return unittest.TestSuite(cls(name) for cls in (MultiProjectionTests,CampaignProjectionTests,PersonalTrialProjectionTests,PeriodProjectionTests) for name in sorted(vars(cls)) if name.startswith('test_'))

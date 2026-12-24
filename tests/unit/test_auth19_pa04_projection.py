"""PA04 additive demo projection and source/DTO contracts."""
import unittest
from pydantic import ValidationError
from apps.api.personal_account import contracts as pc

class ProjectionContracts(unittest.TestCase):
    def test_closed_demo_models_and_no_identity_or_credentials(self):
        wire=pc.DemoProjection(personal_trial=pc.PersonalTrialProjection(
            state='superseded',issued_at='2026-12-01T10:00:00Z',expires_at='2026-12-15T10:00:00Z'),campaign=None)
        self.assertEqual(wire.personal_trial.state,'superseded')
        for extra in ('email','subject_id','grant_id','credential','secret'):
            with self.subTest(extra=extra),self.assertRaises(ValidationError):
                pc.DemoProjection.model_validate(dict(wire.model_dump(),**{extra:'private'}))
        with self.assertRaises(ValidationError):
            pc.PersonalTrialProjection(state='available_again',issued_at='x',expires_at='y')

    def test_campaign_dates_and_retention_are_bounded(self):
        data=dict(issued_at='2026-12-24T10:00:00Z',expires_at='2026-12-24T10:30:00Z',campaign_starts_at='2026-12-24T09:00:00Z',campaign_ends_at='2026-12-24T18:00:00Z',retention_hours=24,cleanup_not_before='2026-12-25T10:30:00Z')
        self.assertEqual(pc.CampaignDemoProjection(**data).retention_hours,24)
        for change in ({'retention_hours':0},{'retention_hours':721},{'cleanup_not_before':'bad'},{'expires_at':'2026-12-24T09:00:00Z'}):
            with self.subTest(change=change),self.assertRaises(ValidationError):
                pc.CampaignDemoProjection(**(data|change))

    def test_trial_budget_with_unlimited_plan_ceiling_is_finite(self):
        view=pc.analyses_row(limit=None,spent=2,levels=[dict(kind='own',limit_units=10,spent=2,reserved=1),dict(kind='shared',limit_units=1000,spent=994,reserved=0)])
        self.assertEqual(view['issued']['value'],10)
        self.assertEqual(view['available']['value'],6)
        self.assertEqual(view['used']['value'],2)

    def test_only_shared_ceiling_does_not_invent_an_own_grant(self):
        view=pc.analyses_row(limit=None,spent=0,levels=[dict(kind='shared',limit_units=10,spent=2,reserved=1)])
        self.assertEqual(view['issued']['state'],'unlimited')
        self.assertEqual(view['available']['value'],7)
        self.assertEqual(view['bottleneck']['level'],'shared')

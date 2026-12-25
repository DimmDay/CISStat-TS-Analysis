"""PA06 native internal MONO: real Account policy, no role-derived unlimited."""
import unittest
from apps.api.billing.policy import BudgetPolicy
from tests.integration.test_pa01_readers import Pa01Fixture
from tests.integration.test_auth04_sessions import ORIGIN, PASS

class InternalMonoTests(Pa01Fixture):
    def test_internal_mono_scope_is_proven_and_read_is_no_touch(self):
        from apps.api.billing.unlimited_migrations import apply_migration
        with self.store.transaction() as tx:
            apply_migration(tx.connection)  # explicit fixture setup, never a GET
        with self.store.transaction() as tx:
            person=tx.identities.create(platform_role='internal_analyst')
            account=tx.accounts.create(person.subject_id,plan='internal',account_type='mono')
        self.service.set_password(person.subject_id,'pa06-internal',PASS)
        issued=self.service.login('pa06-internal',PASS,account.account_id,origin=ORIGIN)
        before=self.snapshot('auth_sessions','auth_analysis_claims','auth_wallet_lots','auth_resource_budgets')
        view=self.reader.overview(issued.token,ORIGIN)
        self.assertEqual(view['context']['account_type'],'mono')
        self.assertEqual(view['context']['plan'],'internal')
        self.assertEqual(view['access_origin']['origin'],'standard')
        self.assertEqual(before,self.snapshot(*before))
        # A missing wallet remains not configured, never a fabricated personal balance.
        cu=self.cu_row(view)
        self.assertEqual(cu['available']['state'],'not_configured')
        policy=BudgetPolicy(self.store)
        policy.create_scope('account',account_id=account.account_id,scope_id=account.account_id,reason='PA06 fixture internal root')
        policy.set_budget(account.account_id,'concurrency',limit_units=None,reason='PA06 fixture explicit concurrency policy')
        before=self.snapshot('auth_sessions','auth_analysis_claims','auth_wallet_lots','auth_resource_budgets')
        proven=self.reader.overview(issued.token,ORIGIN)
        self.assertEqual(self.metric(proven,'concurrent_computations')['issued']['state'],'unlimited')
        self.assertEqual(before,self.snapshot(*before))

def load_tests(loader,tests,pattern):
    return unittest.TestSuite([InternalMonoTests('test_internal_mono_scope_is_proven_and_read_is_no_touch')])

"""ARP06: actual PostgreSQL/ASGI and signed OIDC, no production identity or DB."""

import os
import unittest
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests.integration import test_auth19_email_oidc as external
from tests.integration import test_auth04_sessions as password_fixture
from tests.integration import test_admin_resources as resources
from tests.integration import test_arp02_diagnostics as diagnostics

ORIGIN = password_fixture.ORIGIN
PASS = password_fixture.PASS


@unittest.skipUnless(
    os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PostgreSQL required"
)
class EntryRefusalHTTPTests(unittest.TestCase):
    def setUp(self):
        fixture = external.Auth19SQLTests("test_trial_start_uniform_and_hash_only")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        for name in (
            "store",
            "now",
            "service",
            "email",
            "oidc",
            "owner",
            "account",
            "delivery",
            "idp",
            "pg",
            "sql",
        ):
            setattr(self, name, getattr(fixture, name))
        for s in (self.service, self.email, self.oidc):
            s.clock = lambda: self.now
        env = patch.dict(
            os.environ,
            {
                "CISSTAT_AUTH_ALLOWED_ORIGINS": ORIGIN,
                "CISSTAT_AUTH_CSRF_KEY": "arp06-test-csrf-" + "x" * 40,
                "CISSTAT_PERSONAL_DEMO_ENABLED": "0",
            },
        )
        env.start()
        self.addCleanup(env.stop)
        from apps.api.routers.authentication import router

        self.app = FastAPI()
        self.app.state.auth_access_store = self.store
        self.app.state.auth_session_service = self.service
        self.app.state.auth_email_service = self.email
        self.app.state.auth_oidc_service = self.oidc
        self.app.include_router(router, prefix="/v1/auth")
        self.client = TestClient(self.app, base_url=ORIGIN)
        self.addCleanup(self.client.close)

    rows = password_fixture.SessionSQLTests.rows
    begin_oidc = external.Auth19SQLTests.begin_oidc
    finish_oidc = external.Auth19SQLTests.finish_oidc

    def post(self, path, body, client=None, origin=ORIGIN):
        c = client or self.client
        r = c.get("/v1/auth/csrf", headers={"Origin": ORIGIN})
        self.assertEqual(r.status_code, 200, r.text)
        return c.post(
            "/v1/auth/" + path,
            json=body,
            headers={"Origin": origin, "X-CSRF-Token": r.json()["csrf_token"]},
        )

    def login_response(self, **changes):
        return self.post("login", dict(login="alice04", password=PASS, **changes))

    def change(self, aid=None, **changes):
        with self.store.transaction() as tx:
            a = tx.accounts.get(aid or self.account.account_id)
            return tx.accounts.update(
                a.account_id, expected_version=a.entitlement_version, **changes
            )

    def deny(self, r, code, status=403):
        self.assertEqual(r.status_code, status, r.text)
        self.assertEqual(r.json()["detail"]["code"], code)
        self.assertEqual(set(r.json()["detail"]), {"code", "message", "request_id"})
        self.assertEqual(r.headers.get("cache-control"), "private, no-store")
        self.assertNotIn("__Host-cisstat_auth", r.headers.get("set-cookie", ""))
        for value in (
            str(self.owner.subject_id),
            str(self.account.account_id),
            PASS,
            "password_hash",
            "plan_expires_at",
            "token_hash",
        ):
            self.assertNotIn(value, r.text)

    def bind_email(self, email="bound06@example.test"):
        with self.store.transaction() as tx:
            tx.identities.link_external(
                self.owner.subject_id,
                "cisstat.email/1",
                email,
                email=email,
                email_verified=True,
            )
        return email

    def email_proof(self, email):
        started = self.post("email/start", {"email": email})
        self.assertEqual(started.json(), {"status": "email_sent"})
        body = [x for x in self.delivery.letters if x["to"] == email][-1]["body"]
        return (
            body.split("email_challenge=")[1].splitlines()[0],
            body.split("Код подтверждения входа: ")[1].splitlines()[0],
        )

    def bind_oidc(self):
        with self.store.transaction() as tx:
            tx.identities.link_external(
                self.owner.subject_id,
                external.ISSUER,
                "bound06",
                email="bound06@example.test",
                email_verified=True,
            )

    def oidc_response(self, subject="bound06"):
        q, _ = self.finish_oidc(subject=subject)
        return (
            self.post(
                "oidc/callback",
                {"state": q["state"], "code": "controlled-provider-code"},
            ),
            q,
        )

    def test_password_implicit_and_explicit_expiry_suspension_closure(self):
        before = self.rows("auth_sessions")
        for changes, code in [
            (dict(plan_expires_at=self.now), "account_expired"),
            (dict(status="suspended"), "account_suspended"),
            (dict(status="closed"), "account_closed"),
        ]:
            self.change(**changes)
            for explicit in (False, True):
                self.deny(
                    self.login_response(
                        **(
                            {"account_id": str(self.account.account_id)}
                            if explicit
                            else {}
                        )
                    ),
                    code,
                )
        self.assertEqual(self.rows("auth_sessions"), before)

    def test_invalid_password_credential_identity_and_foreign_uuid_stay_uniform(self):
        self.change(plan_expires_at=self.now)
        self.deny(
            self.post("login", {"login": "alice04", "password": "wrong-password"}),
            "invalid_credential",
            401,
        )
        self.deny(
            self.post("login", {"login": "unknown06", "password": PASS}),
            "invalid_credential",
            401,
        )
        with self.store.transaction() as tx:
            stranger = tx.identities.create()
            other = tx.accounts.create(
                stranger.subject_id, plan_expires_at=self.now - timedelta(days=1)
            )
        for aid in (other.account_id, uuid4()):
            self.deny(self.login_response(account_id=str(aid)), "account_access_denied")
        self.service.revoke_password(self.owner.subject_id, expected_version=1)
        self.deny(self.login_response(), "invalid_credential", 401)
        self.assertFalse(self.rows("auth_sessions"))

    def test_no_membership_and_own_revoked_membership_are_explained(self):
        with self.store.transaction() as tx:
            missing = tx.identities.create()
            a = tx.accounts.get(self.account.account_id)
            a = tx.accounts.update(
                a.account_id,
                expected_version=a.entitlement_version,
                account_type="multi",
                seats=2,
            )
            second = tx.identities.create()
            tx.accounts.add_member(
                a.account_id,
                second.subject_id,
                expected_version=a.entitlement_version,
                account_role="owner",
            )
            a = tx.accounts.get(a.account_id)
            tx.accounts.update_member(
                a.account_id,
                self.owner.subject_id,
                expected_version=a.entitlement_version,
                status="revoked",
            )
        self.service.set_password(missing.subject_id, "missing06", PASS)
        self.deny(
            self.post("login", {"login": "missing06", "password": PASS}),
            "login_account_missing",
        )
        self.deny(self.login_response(), "login_membership_revoked")
        self.deny(
            self.login_response(account_id=str(self.account.account_id)),
            "login_membership_revoked",
        )

    def test_mixed_blockers_and_active_multiple_choices_are_distinct(self):
        self.change(plan_expires_at=self.now)
        with self.store.transaction() as tx:
            other = tx.accounts.create(
                self.owner.subject_id, account_type="multi", seats=2
            )
        self.change(other.account_id, status="suspended")
        self.deny(self.login_response(), "login_accounts_unavailable")
        with self.store.transaction() as tx:
            active = tx.accounts.create(self.owner.subject_id, plan="starter")
        one = self.login_response()
        self.assertEqual(one.status_code, 200, one.text)
        self.assertEqual(one.json()["session"]["account_id"], str(active.account_id))
        with self.store.transaction() as tx:
            active2 = tx.accounts.create(self.owner.subject_id, plan="starter")
        many = self.login_response()
        self.assertEqual(many.status_code, 200, many.text)
        self.assertEqual(
            {x["account_id"] for x in many.json()["accounts"]},
            {str(active.account_id), str(active2.account_id)},
        )
        self.assertNotIn(str(self.account.account_id), many.text)

    def test_email_valid_token_and_otp_show_expiry_bad_proofs_do_not(self):
        email = self.bind_email()
        self.change(plan_expires_at=self.now)
        token, code = self.email_proof(email)
        self.deny(
            self.post(
                "email/consume",
                {
                    "email": email,
                    "code": "00000000" if code != "00000000" else "11111111",
                },
            ),
            "invalid_credential",
            401,
        )
        self.deny(
            self.post("email/consume", {"email": email, "code": code}),
            "account_expired",
        )
        self.deny(self.post("email/consume", {"token": token}), "account_expired")
        self.deny(
            self.post("email/consume", {"token": "e1_" + "A" * 43}),
            "invalid_credential",
            401,
        )
        self.deny(
            self.post(
                "email/consume", {"token": token}, origin="https://untrusted.example"
            ),
            "csrf_invalid",
        )
        self.now += timedelta(minutes=16)
        self.deny(
            self.post("email/consume", {"token": token}), "invalid_credential", 401
        )
        self.assertFalse(self.rows("auth_sessions"))

    def test_oidc_signature_and_subject_binding_precede_account_reasons(self):
        self.bind_oidc()
        self.change(plan_expires_at=self.now)
        r, q = self.oidc_response()
        self.deny(r, "account_expired")
        self.deny(
            self.post("oidc/callback", {"state": q["state"], "code": "replay"}),
            "invalid_credential",
            401,
        )
        r, _ = self.oidc_response("unbound06")
        self.deny(r, "invalid_credential", 401)
        q, _ = self.finish_oidc(subject="bound06")
        # Real RS256 provider validation rejects a wrong audience before classification.
        self.idp.id_token = external.make_id_token(
            {
                "iss": external.ISSUER,
                "sub": "bound06",
                "aud": "foreign-client",
                "exp": int(self.now.timestamp()) + 300,
                "nonce": q["nonce"],
            }
        )
        self.deny(
            self.post("oidc/callback", {"state": q["state"], "code": "bad-aud"}),
            "invalid_credential",
            401,
        )
        self.assertFalse(self.rows("auth_sessions"))

    def test_inactive_identity_and_csrf_do_not_disclose_account_state(self):
        email = self.bind_email()
        self.bind_oidc()
        self.change(plan_expires_at=self.now)
        self.deny(
            self.post(
                "login",
                {"login": "alice04", "password": PASS},
                origin="https://untrusted.example",
            ),
            "csrf_invalid",
        )
        self.deny(
            self.client.post(
                "/v1/auth/login",
                json={"login": "alice04", "password": PASS},
                headers={"Origin": ORIGIN},
            ),
            "csrf_invalid",
        )
        token, _ = self.email_proof(email)
        with self.store.transaction() as tx:
            u = tx.identities.get(self.owner.subject_id)
            tx.identities.set_status(
                u.subject_id, "suspended", expected_version=u.subject_version
            )
        self.deny(self.login_response(), "invalid_credential", 401)
        self.deny(
            self.post("email/consume", {"token": token}), "invalid_credential", 401
        )
        r, _ = self.oidc_response()
        self.deny(r, "invalid_credential", 401)
        self.assertFalse(self.rows("auth_sessions"))

    def test_external_selection_rechecks_bound_expiry_and_never_explains_foreign_uuid(
        self,
    ):
        email = self.bind_email()
        self.bind_oidc()
        with self.store.transaction() as tx:
            other = tx.accounts.create(self.owner.subject_id, plan="starter")
            stranger = tx.identities.create()
            foreign = tx.accounts.create(stranger.subject_id)
        for source in ("email", "oidc"):
            self.change(plan_expires_at=self.now + timedelta(hours=1))
            if source == "email":
                token, _ = self.email_proof(email)
                start = self.post("email/consume", {"token": token})
            else:
                start, _ = self.oidc_response()
            self.assertEqual(start.status_code, 200, start.text)
            selection = start.json()["selection_token"]
            path = "email/consume" if source == "email" else "oidc/callback"
            self.change(plan_expires_at=self.now)
            for aid in (foreign.account_id, uuid4()):
                self.deny(
                    self.post(path, {"selection": selection, "account_id": str(aid)}),
                    "account_access_denied",
                )
            self.deny(
                self.post(
                    path,
                    {
                        "selection": selection,
                        "account_id": str(self.account.account_id),
                    },
                ),
                "account_expired",
            )
            self.deny(
                self.post(
                    path,
                    {
                        "selection": "k1_" + "B" * 43,
                        "account_id": str(self.account.account_id),
                    },
                ),
                "invalid_credential",
                401,
            )
            good = self.post(
                path, {"selection": selection, "account_id": str(other.account_id)}
            )
            self.assertEqual(good.status_code, 200, good.text)
            self.deny(
                self.post(
                    path, {"selection": selection, "account_id": str(other.account_id)}
                ),
                "invalid_credential",
                401,
            )


@unittest.skipUnless(
    os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PostgreSQL required"
)
class TrialRefusalHTTPTests(unittest.TestCase):
    setUp = resources.AdminResourceTests.setUp
    user = resources.AdminResourceTests.user

    def test_repeated_verified_email_never_renews_expired_trial_or_credits(self):
        identity, account = self.user()
        with self.dep.store.transaction() as tx:
            tx.identities.link_external(
                identity.subject_id,
                "cisstat.email/1",
                "target@example.test",
                email="target@example.test",
                email_verified=True,
            )
        diagnostics.AdminDiagnosticsTests.seed_trial(
            self, account.account_id, identity.subject_id
        )
        diagnostics.AdminDiagnosticsTests.historical_analyses(
            self, account.account_id, identity.subject_id
        )
        tables = (
            "auth_identities",
            "auth_external_identities",
            "auth_accounts",
            "auth_memberships",
            "auth_personal_trials",
            "auth_budget_scopes",
            "auth_resource_budgets",
            "auth_wallet_lots",
            "auth_usage_postings",
            "auth_analysis_claims",
            "auth_reservations",
            "auth_worker_jobs",
            "auth_sessions",
        )
        before = {t: self.dep.rows(t) for t in tables}
        letters = []
        from types import SimpleNamespace

        with patch.dict(
            os.environ,
            {
                "CISSTAT_PERSONAL_DEMO_ENABLED": "1",
                "CISSTAT_AUTH_EMAIL_KEY": "arp06-test-email-" + "x" * 40,
            },
        ), patch(
            "apps.api.authentication.providers.email_delivery.SmtpEmailDelivery.from_env",
            return_value=SimpleNamespace(
                send=lambda to, subject, body: letters.append(body)
            ),
        ), self.dep.http() as c:
            start = resources.D.post(
                c, "/v1/auth/email/start", json={"email": "target@example.test"}
            )
            self.assertEqual(start.json(), {"status": "email_sent"})
            token = (
                letters[-1].split("email_challenge=")[1].split("&")[0].splitlines()[0]
            )
            unknown = resources.D.post(
                c, "/v1/auth/email/start", json={"email": "unknown-arp06@example.test"}
            )
            self.assertEqual(unknown.status_code, start.status_code)
            self.assertEqual(unknown.json(), start.json())
            for _ in range(2):
                r = resources.D.post(c, "/v1/auth/email/consume", json={"token": token})
                self.assertEqual(r.status_code, 403, r.text)
                self.assertEqual(r.json()["detail"]["code"], "account_expired")
        self.assertEqual(before, {t: self.dep.rows(t) for t in tables})

    def test_active_account_expired_grant_can_login_but_cannot_upload(self):
        identity, account = self.user()
        diagnostics.AdminDiagnosticsTests.seed_trial(
            self, account.account_id, identity.subject_id
        )
        with self.dep.store.transaction() as tx:
            a = tx.accounts.get(account.account_id)
            tx.accounts.update(
                a.account_id,
                expected_version=a.entitlement_version,
                plan_expires_at=self.dep.now + timedelta(days=3),
            )
        with self.dep.http() as c:
            self.dep.login(c, "target")
            r = resources.AdminResourceTests.raw_upload(self, c)
            self.assertEqual(r.status_code, 403, r.text)
            self.assertEqual(r.json()["detail"]["code"], "budget_scope_inactive")

"""Exact reviewed additions must not turn into a permissive route-drift check."""

import copy
import unittest
from scripts.pgv_png_overflow.check_routes import validate_changes


def documents():
    shared = dict(
        id="api:GET:/shared",
        kind="api",
        method="GET",
        path="/shared",
        stage="platform",
        stage_namespace="service",
        policy="protected",
        effects=["read"],
        canonical_operation="shared.read",
        admission="named authority",
    )
    additions = [
        dict(id=x, kind="api", method=x.split(":", 2)[1], path=x.split(":", 2)[-1])
        for x in (
            "api:POST:/v1/documentation/runs/{run_id}/passport-sources/recover",
            "api:POST:/v1/admin/resources/diagnostics",
            "api:POST:/v1/admin/resources/lifecycle",
        "api:POST:/v1/admin/resources/access-preview",
        "api:POST:/v1/admin/resources/access-context",
        # PA-02 hotfix (route review 23.12.2026): reviewed additive user
        # service READ routes; the reviewed set stays in sync with
        # scripts/pgv_png_overflow/check_routes.py EXPECTED_ADDITIONS.
        "api:GET:/v1/personal-account/overview",
        "api:GET:/v1/personal-account/runs",
        "api:POST:/v1/progress/runs/{run_id}/workspace",
        "api:POST:/v1/progress/runs/{run_id}/workspace/restore",
        "api:DELETE:/v1/progress/runs/{run_id}",
        # PA-11 account-bound operation read/removal; the baseline stays exact.
        "api:GET:/v1/admin/resources/accounts/{account_id}/operations/{worker_id}",
        "api:DELETE:/v1/admin/resources/accounts/{account_id}/operations/{worker_id}",
        # PA-13: explicitly reviewed administrative hold decision.
        "api:POST:/v1/admin/resources/accounts/{account_id}/operations/{worker_id}/hold-decision",
        )
    ]
    additions += [dict(id=f"page:{shell}:/admin/research", kind="page", method="GET", path="/admin/research") for shell in ("standalone", "embedded")]
    # ACCESS-TARIFFS-PAGE (02.01.2027): reviewed standalone public navigation
    # page «Доступ и тарифы»; the fixture stays in sync with
    # scripts/pgv_png_overflow/check_routes.py EXPECTED_ADDITIONS.
    additions.append(dict(id="page:standalone:/pricing", kind="page", method="GET", path="/pricing"))
    return {"entries": [shared]}, {"entries": [copy.deepcopy(shared), *additions]}


class ReviewedRouteDelta(unittest.TestCase):
    def test_pa13_hold_decision_is_mandatory_and_its_path_is_exact(self):
        route = "api:POST:/v1/admin/resources/accounts/{account_id}/operations/{worker_id}/hold-decision"
        base, current = documents()
        for change in ("missing", "renamed"):
            mutated = copy.deepcopy(current)
            entry = next(e for e in mutated["entries"] if e["id"] == route)
            if change == "missing":
                mutated["entries"].remove(entry)
            else:
                entry["id"] = route + "-unreviewed"
                entry["path"] += "-unreviewed"
            with self.subTest(change=change), self.assertRaises(AssertionError) as failure:
                validate_changes(base, mutated)
            self.assertIn(route, str(failure.exception))

    def test_exact_reviewed_additions_are_accepted(self):
        base, current = documents()
        self.assertEqual(
            validate_changes(base, current),
            sorted(x["id"] for x in current["entries"][1:]),
        )

    def test_unknown_addition_and_missing_expected_addition_are_rejected(self):
        base, current = documents()
        for change in ("unknown", "missing"):
            mutated = copy.deepcopy(current)
            if change == "unknown":
                mutated["entries"].append(dict(id="api:POST:/unreviewed", kind="api"))
            else:
                mutated["entries"].pop()
            with self.subTest(change=change), self.assertRaises(
                AssertionError
            ) as failure:
                validate_changes(base, mutated)
            self.assertIn("added", str(failure.exception))

    def test_removed_and_reclassified_baseline_route_are_rejected(self):
        base, current = documents()
        removed = copy.deepcopy(current)
        removed["entries"].pop(0)
        with self.assertRaises(AssertionError):
            validate_changes(base, removed)
        for field in (
            "method",
            "path",
            "stage",
            "stage_namespace",
            "policy",
            "effects",
            "canonical_operation",
            "admission",
        ):
            mutated = copy.deepcopy(current)
            mutated["entries"][0][field] = "changed"
            with self.subTest(field=field), self.assertRaises(AssertionError):
                validate_changes(base, mutated)

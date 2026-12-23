import unittest
from unittest.mock import patch
from scripts.admin_resources.verify_postgres import main


class StrictProfileGate(unittest.TestCase):
    def test_missing_profile_suite_is_not_pass(self):
        def populated():
            return unittest.TestSuite([unittest.FunctionTestCase(lambda: None)])

        with patch.dict("os.environ", {"CISSTAT_AUTH_TEST_DSN": "test-only"}), patch(
            "unittest.defaultTestLoader.discover",
            side_effect=[populated() for _ in range(6)] + [unittest.TestSuite()],
        ), patch("unittest.TextTestRunner.run") as run:
            run.return_value.testsRun = 6
            run.return_value.skipped = []
            self.assertEqual(main(), 1)
            run.assert_not_called()


class ExactRouteDelta(unittest.TestCase):
    def test_only_one_read_route_and_no_reclassification(self):
        import copy
        from scripts.arp05.check_routes import PA02_READ, validate, ADDED

        old = dict(
            id="api:GET:/old",
            kind="api",
            policy="guard",
            effects=["read"],
            path="/old",
            method="GET",
        )
        new = dict(
            id=ADDED, kind="api", policy="admin.resources.diagnostics", effects=["read"]
        )
        # PA-02 hotfix (route review 23.12.2026): the reviewed additive set
        # shares the global route inventory, so the synthetic current document
        # carries the reviewed user READ routes next to the ARP-05 addition.
        pa02 = [
            dict(id=x, kind="api", method="GET", path=x.split(":", 2)[-1])
            for x in PA02_READ
        ]
        base = {"entries": [old]}
        current = {"entries": [copy.deepcopy(old), new, *pa02]}
        self.assertEqual(validate(base, current)["added"], sorted([ADDED, *PA02_READ]))
        for mutate in ("extra", "missing", "changed", "removed"):
            other = copy.deepcopy(current)
            if mutate == "extra":
                other["entries"].append(dict(id="api:POST:/unreviewed", kind="api"))
            elif mutate == "missing":
                other["entries"].pop()
            elif mutate == "removed":
                other["entries"].pop(0)
            else:
                other["entries"][0]["effects"] = ["write"]
            with self.subTest(mutate=mutate), self.assertRaises(AssertionError):
                validate(base, other)

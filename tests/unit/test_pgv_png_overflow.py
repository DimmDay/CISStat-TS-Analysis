"""Definitive renderer refusal must survive child transfer without releasing unknown work."""

import json
import pickle
import unittest
from unittest.mock import patch
from hashlib import sha256
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock
from apps.api.png_renderer_client import RendererPageSetRefused, verified_rejection
from apps.api.workers.process import StopProof, WorkFailed
from apps.api.workers.execution import Execution
from apps.api.workers.render import print_bytes

PAYLOAD = {
    "request_id": "pgv:job-one",
    "snapshot": {"print": {"profile_id": "figure-landscape"}},
}


def completion(payload=PAYLOAD):
    return dict(
        schema_version="pgv.render_completion/1",
        request_id=payload["request_id"],
        payload_sha256=sha256(
            json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
        ).hexdigest(),
        stopped=True,
        outcome="rejected",
        code="render_content_overflow",
    )


def rejected(payload=PAYLOAD):
    exc = RendererPageSetRefused("render_content_overflow")
    exc.completion = completion(payload)
    return exc


class RejectionProof(unittest.TestCase):
    def test_bound_ack_round_trips_the_real_child_error_protocol(self):
        exc = pickle.loads(pickle.dumps(rejected()))
        self.assertEqual(verified_rejection(exc, PAYLOAD), completion())
        for field, value in [
            ("stopped", False),
            ("stopped", 1),
            ("outcome", "unknown"),
            ("payload_sha256", "0" * 64),
            ("request_id", "other"),
            ("schema_version", "other"),
            ("code", "other"),
        ]:
            e = rejected()
            e.completion[field] = value
            self.assertIsNone(verified_rejection(e, PAYLOAD), field)
        self.assertIsNone(
            verified_rejection(RuntimeError("render_content_overflow"), PAYLOAD)
        )
        self.assertIsNone(
            verified_rejection(RendererPageSetRefused("no acknowledgement"), PAYLOAD)
        )

    def exercise(self, error, target=print_bytes):
        auth = Mock()
        auth.seal_stop.side_effect = lambda claim, proof, **kwargs: dict(
            stopped=True,
            remote_unknown=kwargs.get("remote_unknown", False),
            remote_completion=kwargs.get("remote_completion"),
        )
        claim = SimpleNamespace(
            deadline=datetime.now(UTC) + timedelta(minutes=1),
            lease_until=datetime.now(UTC) + timedelta(minutes=1),
            worker_id="worker",
            fence=1,
            kind="render",
        )
        work = Execution(auth, claim)
        with patch(
            "apps.api.workers.execution.run_bounded",
            side_effect=WorkFailed(error, StopProof(True, 123, 0, "completed")),
        ), patch("apps.api.workers.spool.save"):
            with self.assertRaises(type(error)):
                work.run(target, PAYLOAD, "", 60, remote=True)
        work.abort()
        return auth, work

    def test_only_owned_print_call_and_bound_completion_can_settle(self):
        auth, work = self.exercise(rejected())
        self.assertFalse(work.proof["remote_unknown"])
        auth.stopped.assert_called_once()
        self.assertEqual(
            auth.stopped.call_args.kwargs["code"], "render_content_overflow"
        )
        for error, target in [
            (rejected(), lambda: None),
            (RendererPageSetRefused("no ack"), print_bytes),
            (RuntimeError("transport lost"), print_bytes),
        ]:
            auth, work = self.exercise(error, target)
            self.assertTrue(work.proof["remote_unknown"])
            auth.stopped.assert_not_called()
            auth.uncertain.assert_called_once()

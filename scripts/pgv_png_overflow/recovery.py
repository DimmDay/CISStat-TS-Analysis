"""Trusted, incident-scoped legacy recovery primitives. No public API or TTL refund.

The host operator must attest the original renderer Docker log from the pinned
98e8018 runtime. Never use a diagnostic rerender as proof for a previous attempt.
"""

import hashlib
import json
import re
from datetime import datetime

RENDERER_IMAGE = (
    "sha256:bf4feebc4c94952668ade13fdd6a42c0515eb9e045ef7e3beb73708bf4c1169c"
)
API_IMAGE = "sha256:3295b391e5d3d94c488ba1eb3da7ee37d3da19c30fd9366431d7d8b9aa82ee9b"
SOURCE = "98e80182159a6816b79ae1f09248089ddc8e92ef"


class RecoveryError(ValueError):
    pass


def require(ok, code):
    if not ok:
        raise RecoveryError(code)


def terminal_evidence(logs, request_id, container_id, image):
    require(image == RENDERER_IMAGE, "renderer_image_mismatch")
    records = []
    for line in logs.splitlines():
        try:
            at, body = line.split(" ", 1)
            entry = json.loads(body)
            if entry.get("request_id") != request_id:
                continue
            # Exactly one terminal event is required; no ambiguous reuse/disconnect/success.
            if entry.get("event") not in {
                "render_content_overflow",
                "render_cancelled",
                "render_ok",
                "render_failed",
                "render_timeout",
            }:
                continue
            records.append((at, entry))
        except (ValueError, TypeError):
            continue
    require(len(records) == 1, "correlated_terminal_event_unavailable")
    at, event = records[0]
    require(
        event.get("event") == "render_content_overflow"
        and event.get("code") == "render_content_overflow",
        "terminal_refusal_not_proved",
    )
    require(bool(re.fullmatch(r"\d{4}-\d\d-\d\dT[\d:.]+Z", at)), "invalid_event_time")
    return dict(
        request_id=request_id,
        at=at,
        code="render_content_overflow",
        renderer_container_id=container_id,
        renderer_image=image,
        event_sha256=hashlib.sha256(
            json.dumps(event, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
    )


def recover(job_id, evidence=None, *, repair=False, store=None, key=None):
    from pathlib import Path
    import os
    from uuid import UUID
    from apps.api.authentication.storage import PostgresAccessStore
    from apps.api.workers.authority import WorkerAuthority, Claim, audit
    from apps.api.workers.process import StopProof
    from apps.api.workers.connection import bind_connection

    require(bool(re.fullmatch(r"djob-[a-f0-9]{32}", job_id)), "invalid_job_id")
    store = store if store is not None else PostgresAccessStore.from_env()
    auth = WorkerAuthority(store, key)
    with store.transaction(readonly=not repair) as tx:
        c = tx.connection
        auth._service(c, "render", lock=repair)
        row = c.execute(
            "SELECT * FROM auth_worker_jobs WHERE kind='render' AND external_id=%s",
            (job_id,),
        ).fetchone()
        require(row is not None, "job_unavailable")
        if repair:
            c.execute(
                "SELECT account_id FROM auth_accounts WHERE account_id=%s FOR UPDATE",
                (row["account_id"],),
            )
            row = c.execute(
                "SELECT * FROM auth_worker_jobs WHERE worker_id=%s FOR UPDATE",
                (row["worker_id"],),
            ).fetchone()
        if row["state"] == "failed" and row["error_code"] == "render_content_overflow":
            return dict(ready=True, changed=False, already_terminal=True, job_id=job_id)
        require(
            row["state"] == "uncertain" and row["error_code"] == "worker_uncertain",
            "job_state_conflict",
        )
        require(row["attempt_fence"] is not None, "attempt_unavailable")
        file = Path(
            os.environ.get("CISSTAT_WORKER_PROOF_DIR", "/tmp/cisstat-worker-proofs")
        ) / (str(row["worker_id"]) + "-" + str(row["attempt_fence"]) + ".json")
        require(
            file.is_file() and not file.is_symlink() and file.stat().st_size < 65536,
            "local_proof_unavailable",
        )
        value = json.loads(file.read_text())
        raw = value["claim"]
        proof = value["proof"]
        raw = dict(raw)
        for field in ("worker_id", "service_id"):
            raw[field] = UUID(raw[field])
        for field in ("deadline", "lease_until"):
            raw[field] = datetime.fromisoformat(raw[field])
        claim = Claim(**raw)
        require(
            claim.worker_id == row["worker_id"]
            and claim.service_id == row["service_id"]
            and claim.fence == row["attempt_fence"]
            and claim.phase == row["phase"]
            and claim.kind == "render"
            and row["fence"] == claim.fence + 1,
            "attempt_binding_mismatch",
        )
        require(
            proof.get("stopped") is True
            and proof.get("remote_unknown") is True
            and proof.get("outcome") == "completed"
            and type(proof.get("exit_code")) is int
            and proof["exit_code"] == 0,
            "local_join_not_proved",
        )
        stop = StopProof(
            True,
            proof["pid"],
            proof["exit_code"],
            proof["outcome"],
            proof.get("usage"),
            proof.get("metrics"),
        )
        original = auth.seal_stop(claim, stop, remote_unknown=True)
        require(
            json.dumps(original, sort_keys=True, separators=(",", ":"))
            == json.dumps(proof, sort_keys=True, separators=(",", ":")),
            "local_signature_invalid",
        )
        result = dict(
            ready=False,
            changed=False,
            job_id=job_id,
            worker_id=str(row["worker_id"]),
            created_at=row["created_at"].isoformat(),
            lease_until=row["lease_until"].isoformat(),
            local_proof_verified=True,
        )
        if evidence is None:
            require(not repair, "remote_evidence_required")
            return result
        require(
            evidence.get("renderer_image") == RENDERER_IMAGE
            and evidence.get("request_id") == "pgv:" + job_id
            and evidence.get("code") == "render_content_overflow"
            and bool(re.fullmatch("[a-f0-9]{64}", evidence.get("event_sha256", ""))),
            "remote_evidence_mismatch",
        )
        at = datetime.fromisoformat(evidence["at"].replace("Z", "+00:00"))
        require(row["created_at"] <= at <= row["lease_until"], "event_outside_attempt")
        result["ready"] = True
        if not repair:
            return result
        # Existing signed local join + positive original remote rejection. Preserve
        # the old evidence file; the settled proof and mandatory audit are one commit.
        settled = auth.seal_stop(claim, stop, remote_unknown=False)
        with bind_connection(c, store):
            auth.stopped(claim, settled, code="render_content_overflow")
            audit(
                c,
                "auth_worker_changed",
                row["worker_id"],
                tenant=row["tenant_id"],
                details=dict(
                    command="pgv_overflow_refusal_recovery",
                    reason_code="render_content_overflow",
                    job_id=job_id,
                    request_id=evidence["request_id"],
                    renderer_container_id=evidence["renderer_container_id"],
                    renderer_image=evidence["renderer_image"],
                    terminal_event_sha256=evidence["event_sha256"],
                    original_proof_preserved=True,
                ),
            )
        result["changed"] = True
        return result

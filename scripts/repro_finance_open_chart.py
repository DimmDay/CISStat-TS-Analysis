#!/usr/bin/env python3
"""Reproduce: demo_finance_ohlcv.csv, feature `open`, Upload tab, «График» stop.

Replays the exact request sequence the standalone UI makes on primary demo
upload (SVIS-11.1 path) and then renders the chart stop:
  1. POST /v1/internal/upload  (demo_id=finance_ohlcv, demo_version=1)
  2. GET  /v1/session/dataset                    (preview/columns_info)
  3. GET  /v1/session/dataset/structure-detection (fetchStructureDetection)
  4. GET  /v1/session/target-column              (useTargetColumn refetch)
  5. POST /v1/session/target-column {"column":"open"}  (user picks `open`)
  6. GET  /v1/session/dataset/timeseries?column=open&date_column=<detected>
"""
import io
import json
import os
import sys
import tempfile
from pathlib import Path

REPO = Path("/home/z/my-project/CISStat-TS-Analysis")
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

# Isolated durable layer BEFORE importing app modules (pattern
# tests/api/test_svis09_export_binding_http.py::_IsolationBase).
_TMP = tempfile.mkdtemp(prefix="repro-finance-")
os.environ["CISSTAT_DATA_DIR"] = os.path.join(_TMP, "data")
for _k in (
    "DATABASE_URL", "CISSTAT_RUNS_BACKEND", "CISSTAT_IDENTITY_MODE",
    "CISSTAT_API_KEYS", "CISSTAT_IDENTITY_SALT", "CISSTAT_ARTIFACTS_BACKEND",
    "CISSTAT_SNAPSHOTS_BACKEND", "CISSTAT_DOCUMENTS_BACKEND",
    "CISSTAT_DOCUMENT_RENDER_WORKER_ENABLED", "CISSTAT_PNG_RENDERER_URL",
    "CISSTAT_PNG_RENDERER_ENABLED", "REDIS_URL",
):
    os.environ.pop(_k, None)

from fastapi.testclient import TestClient  # noqa: E402


def main() -> int:
    from apps.api.main import app
    from apps.api.session_store import (
        get_session_store,
        reset_session_store_for_testing,
    )

    reset_session_store_for_testing()
    client = TestClient(app)
    client.cookies.set("cisstat_session_id", "repro-finance-open", domain="testserver.local")

    fixture = REPO / "tests/fixtures/svis11_1/demo_finance_ohlcv.csv"
    csv_bytes = fixture.read_bytes()
    print(f"[fixture] demo_finance_ohlcv.csv: {len(csv_bytes)} bytes")

    # 1. Primary demo upload (SVIS-11.1 reviewed path)
    r = client.post(
        "/v1/internal/upload",
        data={"demo_id": "finance_ohlcv", "demo_version": "1"},
        files={"file": ("demo_finance_ohlcv.csv", csv_bytes, "text/csv")},
    )
    print(f"[upload] status={r.status_code}")
    if r.status_code != 200:
        print(r.text[:2000])
        return 1
    up = r.json()
    print(f"[upload] dataset_id={up.get('dataset_id')} rows={up.get('rows')} "
          f"columns={[c.get('name') for c in up.get('columns_info', [])]}")

    # 2. GET /dataset
    r = client.get("/v1/session/dataset")
    print(f"[dataset] status={r.status_code} name={r.json().get('name')}")

    # 3. GET /dataset/structure-detection
    r = client.get("/v1/session/dataset/structure-detection")
    det = r.json()
    print(f"[structure-detection] status={r.status_code}")
    print(f"  date_col.selected={det['date_col']['selected']!r} "
          f"confidence={det['date_col']['confidence']}")
    print(f"  entity_col.selected={det['entity_col']['selected']!r} "
          f"confidence={det['entity_col']['confidence']}")

    # 4. GET /target-column
    r = client.get("/v1/session/target-column")
    tc = r.json()
    print(f"[target-column GET] status={r.status_code} target={tc.get('target_column')} "
          f"suggested={tc.get('suggested_column')} source={tc.get('target_column_source')} "
          f"available={tc.get('available_columns')}")

    # 5. POST /target-column {"column":"open"} -- user picks `open`
    r = client.post("/v1/session/target-column", json={"column": "open"})
    tc = r.json()
    print(f"[target-column POST open] status={r.status_code} target={tc.get('target_column')} "
          f"source={tc.get('target_column_source')}")
    if r.status_code != 200:
        print(r.text[:2000])

    # 6. GET /dataset/timeseries?column=open&date_column=<detected date col>
    date_column = det["date_col"]["selected"]
    r = client.get(
        "/v1/session/dataset/timeseries",
        params={"column": "open", "date_column": date_column},
    )
    print(f"[timeseries open] status={r.status_code}")
    if r.status_code != 200:
        print("!!! REPRODUCED: timeseries for `open` failed:", r.text[:1500])
        return 2
    body = r.json()
    pts = body.get("points", [])
    print(f"[timeseries open] points={len(pts)} sampled={body.get('sampled')} "
          f"render_mode={body.get('render_mode')} time_kind={body.get('time_kind')} "
          f"units={body.get('units')} display_name={body.get('display_name')}")

    # Same call for the other numeric columns -- is `open` unique in failing?
    for col in ("high", "low", "close", "volume"):
        rr = client.get(
            "/v1/session/dataset/timeseries",
            params={"column": col, "date_column": date_column},
        )
        marker = "ok" if rr.status_code == 200 else f"FAIL {rr.status_code}"
        n = len(rr.json().get("points", [])) if rr.status_code == 200 else "-"
        print(f"[timeseries {col:7s}] status={rr.status_code} ({marker}) points={n}")

    # Also replay the sequence exactly as the UI effect does BEFORE the user
    # picks a target: the auto-selected target from the backend.
    print("\n--- session target state ---")
    r = client.get("/v1/session/target-column")
    print(json.dumps(r.json(), ensure_ascii=False, indent=1)[:800])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

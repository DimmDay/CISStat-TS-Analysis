#!/usr/bin/env python3
"""Reproduce: demo_finance_ohlcv.csv, Upload tab, primary load, «Распределение» stop.

Replays the exact request sequence the standalone UI makes on PRIMARY demo
upload (SVIS-11.1 path) up to the distribution read. On primary load of an
ambiguous dataset (5 numeric candidates) the backend honestly does NOT fix a
feature (target_column=null, suggested_column=open -- ПРОГР-25-A/B), so the
UI has no selectedFeature; the pre-fix frontend gated the distribution fetch
on the FIXED feature only and never requested /dataset/distribution.

Backend sanity check (this script):
  1. POST /v1/internal/upload  (demo_id=finance_ohlcv, demo_version=1)
  2. GET  /v1/session/dataset                     (preview/columns_info)
  3. GET  /v1/session/dataset/structure-detection (fetchStructureDetection)
  4. GET  /v1/session/target-column               (useTargetColumn -- NO POST:
     primary load of an ambiguous demo fixes nothing)
  5. GET  /v1/session/dataset/distribution?column=open   (the read the
     «Распределение» stop MUST perform for the displayed/recommended feature)
  6. Same for the other numeric columns (open/high/low/close/volume)
"""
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
_TMP = tempfile.mkdtemp(prefix="repro-finance-distr-")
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
    client.cookies.set("cisstat_session_id", "repro-finance-distr", domain="testserver.local")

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
    numeric = [c.get("name") for c in up.get("columns_info", []) if c.get("type_icon") == "numeric"]
    print(f"[upload] dataset_id={up.get('dataset_id')} rows={up.get('rows')} numeric={numeric}")

    # 2. GET /dataset
    r = client.get("/v1/session/dataset")
    print(f"[dataset] status={r.status_code} name={r.json().get('name')}")

    # 3. GET /dataset/structure-detection
    r = client.get("/v1/session/dataset/structure-detection")
    det = r.json()
    print(f"[structure-detection] status={r.status_code} "
          f"date_col.selected={det['date_col']['selected']!r} "
          f"confidence={det['date_col']['confidence']}")

    # 4. GET /target-column -- primary load, NO POST: ambiguous dataset
    #    fixes nothing (ПРОГР-25-A/B), UI selectedFeature stays null.
    r = client.get("/v1/session/target-column")
    tc = r.json()
    print(f"[target-column GET] status={r.status_code} target={tc.get('target_column')} "
          f"suggested={tc.get('suggested_column')} source={tc.get('target_column_source')} "
          f"available={tc.get('available_columns')}")
    assert tc.get("target_column") is None, (
        "unexpected: backend fixed a feature on primary load of an ambiguous demo"
    )

    # 5. GET /dataset/distribution?column=open -- the read the UI must make
    #    for the DISPLAYED (recommended) feature on the «Распределение» stop.
    r = client.get("/v1/session/dataset/distribution", params={"column": "open"})
    print(f"[distribution open] status={r.status_code}")
    if r.status_code != 200:
        print("!!! BACKEND DEFECT: distribution for `open` failed:", r.text[:1500])
        return 2
    body = r.json()
    print(f"[distribution open] column={body.get('column')} non_null={body.get('non_null_count')} "
          f"scatter={len(body.get('scatter', []))} histogram={len(body.get('histogram', []))} "
          f"kde={'yes' if body.get('kde') else 'no'} units={body.get('units')}")
    assert body.get("column") == "open" and body.get("non_null_count", 0) > 0

    # 6. Same read for every numeric candidate -- is `open` unique?
    ok = True
    for col in ("high", "low", "close", "volume"):
        rr = client.get("/v1/session/dataset/distribution", params={"column": col})
        marker = "ok" if rr.status_code == 200 else f"FAIL {rr.status_code}"
        if rr.status_code != 200:
            ok = False
            print(f"[distribution {col:7s}] {marker} {rr.text[:400]}")
        else:
            b = rr.json()
            print(f"[distribution {col:7s}] {marker} non_null={b.get('non_null_count')} "
                  f"units={b.get('units')}")
    if not ok:
        return 2

    print("\nVERDICT: backend serves /dataset/distribution for ALL numeric columns of "
          "demo_finance_ohlcv on primary load (target_column=null).")
    print("The defect is FRONTEND-only: the pre-fix «Распределение» effect gated the")
    print("fetch on the FIXED feature (selectedFeature=null here) and never issued")
    print("the request above -- the stop rendered «—»/«Нет данных» placeholders.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

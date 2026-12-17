# Native Modeling verifier: repository imports

Base: 9246b7189e1af7459935dbc831ef52eab048ce39 (main, fresh checkout).
GitHub run 50062985636, PG16/18 jobs: native.cjs rendered all four PNG/PDF
cases successfully (66/94 pages, 4/5 volumes), then verify_native.py failed
at `from apps.api.modeling_collections import validate_collection` because
direct Python script execution adds scripts/modeling_volumes, not the
repository root, to sys.path. Subprocess cwd=ROOT does not fix the parent.

Use the existing project CLI convention: derive ROOT from __file__, insert
it into sys.path before repository imports. Import validator/PdfReader
before expensive rendering, so dependency failures are immediate. Preserve
native Chromium requirement, subprocess check=True, production validator,
embedded-font and searchable-Cyrillic assertions and error propagation.
No PYTHONPATH requirement or workflow workaround; no product/runtime change.

TDD regression runs the script via runpy in a separate isolated (-I) Python
process with the script directory as sys.path[0], outside the repository,
without inherited PYTHONPATH. Only external fixture/browser subprocesses
are replaced: their inputs come from a controlled real PNG collection.
The production Python validator remains real. Check acceptance, tampered
archive refusal, child-process refusal and the direct CLI browser guard.
This verifies the import boundary, not native layout/rendering. Register
the regression in existing pgv-png-overflow contract gates on Linux/Windows.

Review AUTH00 fingerprints and entries, run actual check_routes, temporary
INDEX parity and relevant unit tests. Verify Python compilation. Full native
PG16/18 certification stays in GitHub with its real browser and disposable
databases; do not report a mocked browser run as native PASS.

Risks: ambient PYTHONPATH can hide the bug (isolated child prevents this);
stubbing application imports could weaken the oracle (none are stubbed);
swallowed renderer/validator failures could falsely pass (negative controls).
No API/DTO/SQL/guards/limits, renderer or Docker input changes. No VM build,
apply, migration, access/CU/reset/requeue/refund actions for this hotfix.

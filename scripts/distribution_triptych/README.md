# PGV-DISTRIBUTION-3

Base main@34a041d. One PNG action for Upload/Distribution, with three fixed
Recharts panels from one frozen response. Explicit composition=distribution-triptych/1
on upload.distribution.scatter preserves the historical single-view API and SSR.

Design: docs/distribution_triptych_design.md. VM: docs/distribution_triptych_vm.md.
Default contracts are in svis-sheet; strict Chromium proof is in svis-sheet-native.
Run `python scripts/distribution_triptych/run.py --out <new-output-directory>`
with CISSTAT_TEST_CHROMIUM_PATH pointing to a real Chromium executable.
Host native browser version is recorded in report.json; it does not change the
production browser pin or confer a VM/PGV13/14 certificate.

files.txt is the exact delivery payload; no comment lines. Stage the complete
manifest before AUTH00 INDEX checks. pack_zip.py verifies CRC, exact paths and
byte equality. Raw first/final attempts, generated fixtures, PNGs and reports
are retained inside protocols/local-evidence.zip, not live research objects.

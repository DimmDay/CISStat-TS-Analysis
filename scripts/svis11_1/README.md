# SVIS-11.1 source metadata acceptance

Base: 2f6b86e8f3740d0f9acd35acfd5c29f8844bc020. See
`docs/svis11_1_design.md`, `docs/svis11_1_acceptance.md`, `docs/svis11_1_vm.md`.

Default/CI regression:

```bash
python scripts/local_gates.py --only svis-sheet --skip-install
```

Native regression (real Chromium and compiled renderer required; absence FAIL):

```bash
python scripts/local_gates.py --only svis-sheet-native --skip-install
```

Or after renderer build, retain the actual source input and PNG:

```bash
python scripts/svis11_1/run.py --out /path/outside-checkout/svis11-1-proof
```

`CISSTAT_TEST_CHROMIUM_PATH` points to the installed Chromium executable.
Host no-sandbox is only a disposable test launcher; production hardening is
unchanged. This is not a VM/PGV13 task certificate.

`demo_catalog.cjs --check` is read-only. Running without --check regenerates
reviewed server manifest and the four test CSVs after an intentional generator
or author-declaration revision. The catalog version is owned by
DEMO_CATALOG_VERSION in demoDatasets.ts. Review hashes/declarations; do not
regenerate to accept arbitrary client content. Dates use UTC, including DST
hosts. Filename coincidence and matching CSV alone do not mark a manual file demo.

`legacy-ssr.json` was captured from a clean compiled 2f6b86e base for all 15
retained SVIS-11 native inputs. Never regenerate it from the candidate to hide
an immutable-history difference.

`files.txt` lists exactly the ZIP payload. `delivery.json` records each file
hash except itself (its exclusion is explicit). Installed dependencies, live
research/artifact objects, transient archives and images of unchanged family
fixtures are excluded. The family native report and new demo PNG are retained.

The first integration run is preserved separately: its failures were builder
version oracle updates and inventory/index checks while the change was still
being edited. The final default-gate run uses a separate staged INDEX; the
original index is checked for preservation. The archived PGV03 cert corpus has
10 pre-existing failures/17 skips also reproduced on clean base; its result is
reported separately, without relaxing old coverage expectations.

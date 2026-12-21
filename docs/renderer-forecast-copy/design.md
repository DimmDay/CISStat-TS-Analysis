# Renderer ForecastChart compiler input — 21.12.2026

Base: 38ccc62b067737433ffa9af35ddbf8816f2d4976.
VM evidence supplied by operator: build-renderer.log compiler step tsc fails
TS2307 in sharedPrintPresenter.tsx(1,29): ../components/ForecastChart missing.
VM checkout is clean main...origin/main. No VM mutations or secrets read.

Plan before edit: test that each relative component imported by the shared
print presenter is covered by compiler-stage COPY inputs. Reconstruct the
compiler source filesystem from the actual Dockerfile and compile it with
the locked renderer TypeScript version. Save exact TS2307 RED, then add only
ForecastChart.tsx COPY alongside other shared chart components and repeat.
ForecastChart's local imports are both under the already copied lib/ tree;
Recharts is an existing installed dependency. No full components/ COPY.

Risks: preserve compiler/runtime pins, prune/load guard, scientific sources,
legacy/native behavior, guards and source stamps. No API/wire/SQL/ENV changes.
Keep AUTH00 entries identical and update reviewed fingerprints only.
This host COPY/tsc reconstruction checks compiler inputs; Docker image build,
runtime-stage browser install and final production require the normal new-SHA
CI/release path. No Docker engine is available in this task environment.
Do not patch/rebuild the existing failed VM release bundle or dirty VM tree.

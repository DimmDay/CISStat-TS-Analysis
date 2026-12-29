#!/usr/bin/env python3
# scripts/local_gates.py
"""Локальный прогон CI-гейтов перед пушем (паритет .github/workflows).

Зачем: локальная верификация задачи обычно адресная (jest/pytest по
затронутым областям), а CI на каждый push гоняет ВСЕ workflows. Этот
скрипт запускает те же команды тем же порядком, что и CI, до пуша:

  auth06  (auth06.yml)            proxy / CSRF / login contracts
  auth06-postgres (auth06.yml)     live PG + two-origin HTTPS
  auth05  (auth05.yml)            MFA/bootstrap/recovery contracts
  auth05-postgres (auth05.yml)     native PG MFA lifecycle / replay / HTTP
  auth04  (auth04.yml,   push/PR)   password/CSRF/route contracts
  auth04-postgres (auth04.yml)     native PG session/HTTP/fault contracts
  auth03  (auth03.yml,   push/PR)   unified context/ASGI compatibility contracts
  auth03-postgres (auth03.yml)     live PG context/currentness; test DSN required
  auth02  (auth02.yml,   push/PR)   storage unit contracts (no DB required)
  auth02-postgres (auth02.yml)     live PG; --with-auth02-postgres + test DSN
  auth01  (auth01.yml,   push/PR)   dependencies + registry tests + generated parity
  auth00  (auth00.yml,   push/PR)   unittest auth00 + inventory --check
                                     + INDEX reviewed parity после git add;
                                     --auth00-target head перед push;
                                     ловит пропущенные файлы/изменения
                                     (класс инцидента AUTH-07-HOTFIX1: файл
                                     на диске, но скрыт .gitignore из коммита)
  auth07  (auth07.yml,   push/PR)   named-session admin / MFA / logs contracts
                                     + windows-паритет (windows_parity.py):
                                     тот же pytest с блокировкой Unix-only
                                     stdlib (resource и др.) -- ловит класс
                                     инцидента AUTH-07-HOTFIX2 «локально
                                     зелено, на windows-2025
                                     ModuleNotFoundError на collection»
  auth24  (auth24.yml, push/PR)    Wallet READ/lifecycle contracts (AUTH-24)
  auth24-postgres (auth24.yml)    native PG wallet read/privacy/lifecycle flows
  auth23  (auth23.yml, push/PR)    Refund/dispute/chargeback contracts
  auth23-postgres (auth23.yml)    native PG refund saga / exposure flows
  auth22  (auth22.yml, push/PR)    Top-up quote/checkout/credit contracts
  auth22-postgres (auth22.yml)    native PG top-up duplicates/spoof/tamper flows
  auth13  (auth13.yml contracts)  Bounded worker / stop proof / fencing contracts
  auth13-postgres (auth13.yml)   Native worker publication / races / adapters
  auth12  (auth12.yml, push/PR)    Atomic ledger/reservation contracts
  auth12-postgres (auth12.yml)    native PG CU/API/analysis races and rollback
  auth11  (auth11.yml, push/PR)    Scientific current Account / object / execution guards
  auth11-postgres (auth11.yml)    native PG all routes / downgrade / baseline pipeline
  auth10  (auth10.yml, push/PR)    Durable API keys / scopes / operator
  auth10-postgres (auth10.yml)    native PG rotation / lifecycle / audit rollback
  auth09  (auth09.yml, push/PR)    Object ownership / legacy migration
  auth09-postgres (auth09.yml)    native PG ownership / restore / audit rollback
  auth08  (auth08.yml, push/PR)    Account entitlements / lifecycle / me contracts
  auth08-postgres (auth08.yml)    native PG CAS/expiry/revoke/audit fault proof
  rules   (test_rules.yml, push/PR) sanity-проверка валидационных правил
  svis-contract (svis_contract.yml, push/PR) SVIS-01 контракт научного
                                     представления: паритет TS/Python/JSON-twin,
                                     отвержение malformed с точными кодами,
                                     дословный колонтитул и честный legacy v1
  svis-scenes (svis_scenes.yml, push/PR) SVIS-00 инвентарь научных сцен:
                                     полный знаменатель 92 сайтов + подвиды,
                                     секции mixed/состояния, честные статусы
                                     SOURCE/FREEZE/PRINT, каталог §8, корпус
                                     датасетов, паспортная матрица §5.5
  svis-temporal (svis_temporal.yml, push/PR) SVIS-03 временная геометрия:
                                     числовая ось UTC, честные counts с
                                     причинами исключений, разрывы по явному
                                     правилу, дубли/панель -- scatter без
                                     усреднения, границы gap при LTTB и
                                     x-spacing измерение неравных интервалов
  svis-primitives (svis_primitives.yml, push/PR) SVIS-04 общие экранные
                                     primitives: дословный колонтитул
                                     FigureFrame (один на составную форму),
                                     постоянные оси/легенда без tooltip,
                                     единый набор серий с паритетом светлой
                                     карты экран/печать, UTC/ru-формат без
                                     TZ машины, лестница counts, таблицы/
                                     теплокарты/карточки с честным NA
  svis-upload-source (svis_upload_source.yml, push/PR) SVIS-05 эталонный
                                     источник «Загрузка» и демо Навигатора:
                                     доверенные единицы (XOR) на ответах
                                     ряда/распределения/декомпозиции с
                                     честным unknown, KDE метод/полоса из
                                     фактического расчёта и различённая
                                     неприменимость, scatter X -- позиция
                                     в очищенном ряде, метод/частота/период
                                     декомпозиции из результата, явный
                                     пропуск середины head/tail с исходными
                                     именами колонок, caption dataset/source
                                     на экране и демо-маркировка Navigator
                                     preview теми же presenters
  session-postgres (test.yml + V2.3) live PG session backend: CAS/TTL/REST;
                                     нужен disposable CISSTAT_TEST_PG_DSN
  jest    (jest.yml,     push/PR)   npm ci + test:ci + renderer build + typecheck:all
  pytest  (test.yml,     ТОЛЬКО develop/refactor/*) полный python -m pytest tests/

По умолчанию (пуш в main): svis-sheet + svis-print + svis-freeze + svis-modeling + svis-eda + svis-validation-preprocessing + svis-upload-source + svis-primitives + svis-temporal + svis-dataset-meta + svis-scenes + svis-contract + pgv-png-overflow + admin-resources + pgv-png-ssr + pgv-png + pgv16 + pgv1314cert + pgv14 + personal-demo + kabinet-demo-cert + warmup + authcert + auth25 + auth24 + auth23 + auth22 + auth21 + auth20 + auth19 + auth18 + auth17 + auth16 + auth15 + auth14 + auth13 + auth12 + auth11 + auth10 + auth09 + auth08 + auth06 + auth07 + auth05 + auth04 + auth03 + auth02 + auth01 + auth00 + rules + jest. Для пуша в
develop/refactor добавьте --with-pytest. Гейты идут от быстрых к
тяжёлым; по умолчанию все выбранные выполняются, итог — сводка и
exit code. Использование в VS Code: интегрированный терминал (Ctrl+`),
`python scripts/local_gates.py`; повторные прогоны — с --skip-install.

Stdlib only; ничего не коммитит и не пушит (AGENTS.md)."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES_CHECK = (
    "from validation.engine import load_rules, validate_dataframe; "
    "import pandas as pd; "
    "df=pd.read_csv('tests/fixtures/sample_bad_data.csv'); "
    "res=validate_dataframe(df, load_rules()); "
    "print('is_valid =', res['is_valid']); assert not res['is_valid']"
)

# (имя, происхождение в CI, описание, команды)
GATES: list[tuple[str, str, str, list[list[str]]]] = [
    ("svis-sheet", "svis_sheet.yml A4 science + source acceptance", "SVIS-11 new A4 defaults, frozen captions/passport lineage, profile selection/Documents parity and strict page-set eligibility", [
        ["node","scripts/svis11_1/demo_catalog.cjs","--check"],
        [sys.executable,"-m","unittest","tests.unit.test_svis11_science_sheet","tests.api.test_svis09_export_binding_http","tests.api.test_svis11_1_source_acceptance","tests.api.test_distribution_triptych.DistributionTriptychTests","tests.unit.test_distribution_presentation","-v"],
        ["node","node_modules/jest/bin/jest.js","--runInBand","--runTestsByPath","packages/ui/server/firstPartyProxy.test.ts","packages/ui/components/TsAnalysisUpload.test.tsx","packages/ui/components/upload-png-date-context.test.tsx","packages/ui/lib/visualExportRegistry.pg10coverage.test.ts","packages/ui/lib/distributionTriptych.test.tsx","packages/ui/print/scienceSheet.test.tsx","packages/ui/lib/svis11_1.test.tsx","packages/ui/components/svis11_1-demo-upload.test.tsx","packages/ui/print/printSchema.test.ts","packages/ui/components/svis11-profile.test.tsx","packages/ui/components/PassportDocumentsPanel.test.tsx","packages/ui/components/PrintDocumentsPanel.test.tsx","packages/ui/dkt3-chart-vars.test.ts"],
    ]),
    ("svis-sheet-native", "svis_sheet.yml Chromium", "SVIS-11 actual Python builders/compiled worker/Chromium/API ZIP validation; physical geometry, captions, full page coverage, true overflow; explicit browser required", [
        ["npm","run","build","--workspace=@cisstat/print-renderer"],
        [sys.executable,"scripts/svis11/run.py"],
        [sys.executable,"scripts/forecast_exports/verify_native.py"],
        [sys.executable,"scripts/svis11_1/run.py"],
        [sys.executable,"scripts/distribution_triptych/run.py"],
    ]),
    ("svis-print", "svis_print.yml shared presenter", "SVIS-10 versioned frozen bridge, exact columns/NA/signed scale, common fixed-size source presenters and legacy v1 compatibility; requires API requirements and npm ci", [
        [sys.executable, "-m", "unittest", "tests.unit.test_svis10_print_bridge", "tests.unit.test_svis09_print_identity", "tests.api.test_svis09_export_binding_http", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "apps/print-renderer/src/sharedPresenter.test.tsx", "apps/print-renderer/src/transportCancel.test.ts", "packages/ui/lib/scientificPresenters.test.ts", "packages/ui/components/svis07-eda-source-wiring.test.tsx", "packages/ui/dkt3-chart-vars.test.ts"],
        ["npm", "run", "build", "--workspace=@cisstat/print-renderer"],
    ]),
    ("svis-print-native", "svis_print.yml Chromium", "SVIS-10 real Python -> compiled htmlWorker -> JS-off Chromium, explicit browser required, no VM certification", [
        ["npm", "run", "build", "--workspace=@cisstat/print-renderer"],
        [sys.executable, "scripts/svis10/run.py"],
    ]),
    ("svis-contract", "svis_contract.yml contracts", "SVIS-01 scientific presentation contract: TS/Python/JSON-twin parity, malformed rejection with exact codes, verbatim platform notice and honest legacy v1 reading", [
        [sys.executable, "-m", "unittest", "tests.unit.test_svis01_contract", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "packages/ui/print/scientificPresentation.test.ts"],
    ]),
    ("svis-scenes", "svis_scenes.yml scenes", "SVIS-00 scientific scene inventory: full registry denominator, mixed sections/state axes, honest SOURCE/FREEZE/PRINT statuses, §8 scenario catalog, acceptance corpus, passport §5.5 matrix and shared mutation corpus", [
        [sys.executable, "-m", "unittest", "tests.unit.test_svis00_scenes", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "packages/ui/lib/scientificScenes.test.ts"],
    ]),
    ("svis-dataset-meta", "svis_dataset_meta.yml meta", "SVIS-02 dataset provenance/units/lifecycle metadata: honest file/db/demo origin with safe descriptions, trusted analyst metadata layer with CAS versioning, preprocessing provenance without unconditional inheritance, source->freeze dataset identity and shared parity corpus", [
        [sys.executable, "-m", "unittest", "tests.unit.test_svis02_dataset_meta", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "packages/ui/lib/scientificDatasetMeta.test.ts"],
    ]),
    ("svis-temporal", "svis_temporal.yml temporal", "SVIS-03 honest temporal geometry: numeric UTC time axis (epoch-ms points), input/valid/displayed counts with per-reason exclusions, explicit-rule gaps without fabricated points, duplicate/panel scatter mode without averaging, LTTB gap-boundary preservation and DOM x-spacing proof for unequal intervals", [
        [sys.executable, "-m", "unittest", "tests.unit.test_svis03_temporal_geometry", "tests.api.test_svis03_timeseries_api", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "packages/ui/components/TimeSeriesLineChart.test.tsx"],
    ]),
    ("svis-primitives", "svis_primitives.yml primitives", "SVIS-04 common scientific screen primitives: verbatim platform-notice FigureFrame with single-notice composite rule, persistent axes/legend meaning without tooltip, one series style set with light-map parity for screen/print, TZ-independent UTC formatting and ru numbers with printLayout parity, honest counts ladder, table/heatmap/cards view models with fixed domains and distinct NA", [
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "packages/ui/lib/scientificPresenters.test.ts", "packages/ui/components/scientific/FigureFrame.test.tsx", "packages/ui/components/scientific/ScientificChart.test.tsx", "packages/ui/components/scientific/ScientificTable.test.tsx", "packages/ui/components/scientific/ScientificHeatmap.test.tsx", "packages/ui/components/scientific/ScientificCards.test.tsx"],
    ]),
    ("svis-upload-source", "svis_upload_source.yml upload source", "SVIS-05 reference upload source: trusted units (XOR value/reason) on timeseries/distribution/decomposition responses with honest unknown, KDE method/bandwidth from the actual scipy computation with differentiated inapplicability, scatter X as position in the cleaned series (print axes fixed), decomposition method/frequency/period from the result, explicit head/tail middle skip with original column names, dataset/source caption on FigureFrame screen forms and demo Navigator previews marked with the same presenters", [
        [sys.executable, "-m", "unittest", "tests.unit.test_svis05_upload_source", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "packages/ui/lib/scientificUploadSource.test.ts", "packages/ui/lib/scientificUploadSource.fixtures.test.ts", "packages/ui/components/DistributionCharts.test.tsx", "packages/ui/components/DecompositionSeriesChart.test.tsx", "packages/ui/components/TimeSeriesLineChart.test.tsx", "packages/ui/components/scientific/FigureFrame.test.tsx", "packages/ui/components/TsAnalysisUpload.test.tsx", "packages/ui/components/NavigatorChartPreview.test.tsx", "packages/ui/components/NavigatorDistributionPreview.test.tsx", "packages/ui/components/TsAnalysisNavigator.test.tsx"],
    ]),
    ("svis-validation-preprocessing", "svis_validation_preprocessing.yml validation/preprocessing", "SVIS-06 validation/preprocessing sources: trusted units (XOR value/reason) on preprocessing envelopes with honest unknown, transformed/scaled axis declarations from the actual method (original units not silently inherited), spectral frequency/period unit facts from the actual frequency alias or row order, paired before/after sample and rolling-window diagnostics facts, validation check threshold source and non-null denominator lines, examples capped and labeled as not the full list, missing-coverage matrix distinguishing NA from 0, producer adapters transferring unit facts into frozen slices", [
        [sys.executable, "-m", "unittest", "tests.unit.test_svis06_preprocessing_meta", "tests.api.test_svis06_units_http", "tests.api.test_preprocessing_tabs", "tests.unit.test_preprocessing_scene_assets", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "packages/ui/lib/scientificPreprocessingSource.test.ts", "packages/ui/lib/scientificValidationSource.test.ts", "packages/ui/components/svis06-source-wiring.test.tsx", "packages/ui/components/preprocessing-tabs.test.tsx"],
        ["npm", "run", "build", "--workspace=@cisstat/print-renderer"],
        [sys.executable, "scripts/preprocessing_tabs/verify.py", "--check"],
    ]),
    ("svis-eda", "svis_eda_sources.yml eda/tasks sources", "SVIS-07 EDA/IH/tasks sources: honest CI level from the actual alpha (hardcoded 95% removed) with engine method facts on the correlation envelope, IH estimator/permutation-baseline/FDR facts with conditional-map row denominators and explicitly named NA bins, phase bounds from the actual 1.96*SE basis, structural PELT/Holm/CUSUM-level method line with Chow statistic next to p and honest observation-index axes, association-vs-causation separation on feature selection with honest VIF clamp and no fabrication of uncomputed values, p-value extremes displayed as explicit bounds instead of zero, honest bins adjustment and validation-window denominators, fold-importance method/aggregation/unit facts without causal claims, trusted-layer units on value axes (seasonality/structural/stationarity/distribution), producer adapters transferring facts into frozen slices with honest legacy absence, shared two-runtime fixture corpus", [
        [sys.executable, "-m", "unittest", "tests.unit.test_svis07_eda_meta", "tests.api.test_svis07_eda_http", "tests.api.test_eda_tabs", "tests.unit.test_eda_scene_assets", "tests.unit.test_eda_scene_models", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "packages/ui/lib/scientificEdaSource.test.ts", "packages/ui/components/svis07-eda-source-wiring.test.tsx", "packages/ui/components/eda-tabs.test.tsx"],
        ["npm", "run", "build", "--workspace=@cisstat/print-renderer"],
        [sys.executable, "scripts/eda_tabs/verify.py", "--check"],
    ]),
    ("svis-modeling", "svis_modeling_sources.yml modeling/forecasting sources", "SVIS-08 modeling/forecasting sources: metric direction stated from the fact with best-by-color removed (order expressed as persistent text), comparison comparability conditions from the actual pool fields with honest legacy absence and named conflicts, companion table with full model names and honest missing metrics, OOF source lines with labeled fold boundaries, forecast cutoff from the last actual history label and honest interval ribbon (full/absent/partial never fabricated, zeros not substituted), panel selection note and dash-not-zero table cells, accuracy vintage from expected_accuracy_source with horizon maturity, sensitivity params as persistent text, producer bridge transferring facts into frozen slices with honest legacy absence, shared two-runtime fixture corpus", [
        [sys.executable, "-m", "unittest", "tests.unit.test_svis08_modeling_meta", "tests.api.test_svis08_modeling_http", "tests.unit.test_modeling_png", "tests.api.test_modeling_png", "tests.unit.test_modeling_reports", "tests.api.test_modeling_reports", "tests.unit.test_modeling_page_sets", "tests.unit.test_modeling_collections", "tests.unit.test_forecast_print", "tests.unit.test_forecast_chart_fit", "tests.unit.test_forecast_oracle_fix", "tests.unit.test_neural_runtime_pins", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "packages/ui/lib/scientificModelingSource.test.ts", "packages/ui/components/svis08-source-wiring.test.tsx", "packages/ui/components/modeling-png.test.tsx", "scripts/modeling_png/layout.test.tsx", "scripts/forecast_chart_fit/layout.test.tsx", "packages/ui/print/reportTable.test.tsx", "packages/ui/components/modeling-data-export.test.tsx"],
        ["npm", "run", "build", "--workspace=@cisstat/print-renderer"],
        [sys.executable, "scripts/forecast_exports/verify.py", "--check"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "packages/ui/lib/forecastingIdentity.test.ts", "packages/ui/print/forecastCards.test.tsx", "packages/ui/components/forecast-export-wiring.test.tsx"],
        [sys.executable, "scripts/modeling_png/verify.py", "--check"],
        [sys.executable, "scripts/modeling_reports/verify.py", "--check"],
        ["node","node_modules/jest/bin/jest.js","--runInBand","apps/print-renderer/src/modelingCollection.test.ts","packages/ui/components/VisualExportButton.test.tsx","packages/ui/components/PrintDocumentsPanel.test.tsx"],
        [sys.executable, "-m", "unittest", "tests.api.test_modeling_render_lifecycle", "tests.api.test_modeling_collections", "tests.api.test_modeling_pdf_bridge", "-v"],
    ]),
    ("svis-freeze", "svis_freeze.yml freeze/identity", "SVIS-09 exact accepted-source freeze and history compatibility: response-bound result_ref/context/data_revision captured at display time (no fresh proof at click) with resolved display selection validated against the view allowlist BEFORE artifact creation, early binding checks against the frozen result (stale UI race -> 409 context_changed with zero artifacts, unknown selection key -> 422), honest binding marker response_bound|latest, versioned print identity pgv.print_identity/2 covering profile/selection/full SVG sha256/presentation+builder+layout versions/pinned renderer env with repeat-identical no-duplicate and byte-identical legacy v1 keys, complete frozen snapshot (warnings/counts/legend/provenance from durable facts, computed_at unknown never replaced by export time), shared validator parity with honest legacy absence", [
        [sys.executable, "-m", "unittest", "tests.unit.test_svis09_print_identity", "tests.api.test_svis09_export_binding_http", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "packages/ui/lib/visualExports.svis09.test.ts", "packages/ui/components/svis09-export-wiring.test.tsx", "packages/ui/components/upload-panel-chart-refresh.test.tsx"],
    ]),
    ("pgv-png-overflow", "pgv_png_overflow.yml contracts", "Real frozen SVG geometry, bound terminal refusal and durable job navigation", [
        [sys.executable,"-m","unittest","tests.unit.test_pgv_png_overflow","tests.unit.test_pgv_png_overflow_recovery","tests.unit.test_pgv_svis_transport","tests.unit.test_pgv_overflow_route_delta","tests.unit.test_modeling_volumes_native","-v"],
        ["node","node_modules/jest/bin/jest.js","--runInBand","--runTestsByPath","scripts/pgv_png_overflow/layout.test.tsx","scripts/pgv_png_overflow/navigation.test.tsx", "packages/ui/lib/visualExportRegistry.coverage.test.ts"],
        [sys.executable,"scripts/pgv_png_overflow/check_routes.py"],
    ]),
    ("pgv-png-overflow-native", "pgv_png_overflow.yml native", "Real Chromium frame and native PG guarded child/rejection/recovery; explicit browser and DSN", [
        ["npm","run","build","--workspace=@cisstat/print-renderer"],
        ["node","scripts/pgv_png_overflow/chromium.cjs"],
        ["node","scripts/pgv_png_viewport/chromium.cjs"],
        ["node","scripts/modeling_png/chromium.cjs"],
        [sys.executable,"scripts/modeling_reports/verify.py","--native"],
        [sys.executable,"scripts/modeling_volumes/verify_native.py"],
        [sys.executable,"scripts/pgv_png_overflow/verify_postgres.py"],
    ]),
    ("admin-resources", "admin_resources.yml contracts", "Named administrator self/email quotas, exact CU, idempotency and reviewed routes", [
        [sys.executable, "-m", "unittest", "tests.unit.test_admin_resources", "tests.unit.test_admin_operations", "tests.unit.test_admin_resources_gates", "tests.unit.test_admin_unlimited", "tests.unit.test_arp00_diagnostics", "tests.unit.test_arp01_contract", "tests.unit.test_arp02_diagnostics", "tests.unit.test_arp03_lifecycle", "tests.unit.test_arp04_resources", "tests.unit.test_arp05_profile", "tests.unit.test_arp07_gate", "tests.unit.test_arp08_delivery", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "packages/ui/components/AdminResources.test.tsx", "packages/ui/components/AdminOperationList.test.tsx", "packages/ui/components/AccountDiagnostics.test.tsx", "packages/ui/components/AccountLifecycleControls.test.tsx", "packages/ui/components/PersonalProfileEditor.test.tsx", "packages/ui/lib/personalProfile.test.ts", "packages/ui/server/adminDiagnosticsProxy.test.ts", "packages/ui/lib/visualExportRegistry.coverage.test.ts"],
        [sys.executable, "scripts/admin_resources/check_routes.py"],
        [sys.executable, "scripts/arp01/check_contract.py", "--check"],
        [sys.executable, "scripts/arp04/check_routes.py"],
        [sys.executable, "scripts/arp05/check_routes.py"],
        [sys.executable, "scripts/arp08/verify.py", "--check"],
    ]),
    ("admin-resources-postgres", "admin_resources.yml postgres", "Real named MFA, exhausted trial, ordinary quotas, wallet/audit rollback and uncertain PNG holds", [
        [sys.executable, "scripts/admin_resources/verify_postgres.py"],
    ]),
    ("pgv-png-ssr", "pgv_png_ssr.yml contracts", "Canonical backend snapshots through print layout and compiled SSR worker", [
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "apps/print-renderer/src/backendPayload.test.tsx"],
        ["npm", "run", "build", "--workspace=@cisstat/print-renderer"],
        ["node", "scripts/pgv_png_ssr/verify_ssr.js", "tests/fixtures/pgv_png_ssr/upload.chart.series.json", "tests/fixtures/pgv_png_ssr/upload.distribution.histogram.json", "tests/fixtures/pgv_png_ssr/upload.overview.tech_table.json"],
        [sys.executable, "-m", "unittest", "tests.unit.test_pgv_png_ssr_gates", "-v"],
    ]),
    ("pgv-png-ssr-postgres", "pgv_png_ssr.yml postgres", "Native Python freeze payload to real Node worker; disposable DSN required", [
        [sys.executable, "-m", "pip", "install", "-r", "apps/api/requirements.txt", "-r", "scripts/authcert/requirements.txt"],
        ["npm", "run", "build", "--workspace=@cisstat/print-renderer"],
        [sys.executable, "scripts/pgv_png_ssr/verify_postgres.py"],
    ]),
    ("pgv-png", "pgv_png_fix.yml contracts", "Fresh upload, revision zero, typed export failures and private worker repair", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/pgv_png_fix/requirements.txt"],
        [sys.executable, "-m", "pytest", "tests/api/test_pgv_png_fix.py", "-v"],
        [sys.executable, "-m", "unittest", "tests.unit.test_pgv_png_gates", "tests.unit.test_pgv_png_ops", "-v"],
        ["npm", "exec", "--", "jest", "--runInBand", "--runTestsByPath", "packages/ui/lib/visualExports.errors.test.ts",
         "packages/ui/components/VisualExportButton.test.tsx", "packages/ui/components/upload-png-date-context.test.tsx",
         "packages/ui/components/PassportDocumentsPanel.test.tsx", "packages/ui/lib/passportDocuments.test.ts"],
    ]),
    ("pgv-png-postgres", "pgv_png_fix.yml postgres", "Native missing credential, bootstrap, PNG delivery, slot release, retry and foreign denial", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/pgv_png_fix/requirements.txt", "-r", "scripts/authcert/requirements.txt"],
        [sys.executable, "scripts/pgv_png_fix/verify_postgres.py"],
    ]),
    ("pgv16", "pgv16.yml security/retention/ops/coverage", "PGV-16 honest mandatory delivery audit, SSRF preflight, print-rendition retention, print_renderer ops section and registry coverage gate", [
        [sys.executable, "-m", "pip", "install", "-r", "apps/api/requirements.txt"],
        [sys.executable, "-m", "pytest", "tests/api/test_pgv16_security_retention_ops.py", "-v"],
        [sys.executable, "-m", "unittest", "tests.unit.test_pgv16_coverage_gate", "-v"],
        [sys.executable, "scripts/pgv16/coverage_gate.py"],
    ]),
    ("pgv1314cert", "pgv1314cert.yml controls + local-evidence", "PGV13/14 controls and full Node22 CI pipeline, including both production builds", [
        [sys.executable, "-m", "pip", "install", "-r", "apps/api/requirements.txt", "-r", "scripts/pgv1314cert/requirements.txt"],
        [sys.executable, "-m", "unittest", "tests.unit.test_pgv1314_certification", "tests.unit.test_pgv1314_ci", "-v"],
        [sys.executable, "scripts/pgv1314cert/cifix/verify_ci_local.py"],
    ]),
    ("pgv14", "pgv14.yml contracts", "Page-set validation/publication and every-page review (no VM claim)", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/pgv14/requirements.txt"],
        [sys.executable, "-m", "pytest", "scripts/pgv14/test_page_sets.py", "-v"],
        [sys.executable, "-m", "unittest", "tests.unit.test_pgv14_accept", "tests.unit.test_pgv13_accept", "tests.unit.test_pgv13_ocr_pipeline", "-v"],
        [sys.executable, "scripts/pgv14/cifix/windows_parity.py"],
    ]),
    ("personal-demo", "personal_demo.yml contracts", "Personal MONO trial, SMTP and two-column entry contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/personal_demo/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_personal_demo*.py", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath", "packages/ui/components/personal-demo.test.tsx", "packages/ui/components/auth-kabinet-demo.test.tsx"],
    ]),
    ("personal-demo-postgres", "personal_demo.yml postgres", "Verified email to research on disposable PostgreSQL", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/personal_demo/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/personal_demo/verify_postgres.py"],
    ]),
    ("kabinet-demo-cert", "kabinet_demo_cert.yml contracts", "AUTH-KABINET-DEMO Task1-7 certification oracles", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/kabinet_demo_cert/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_kabinet_demo_cert.py", "-v"],
        ["node", "node_modules/jest/bin/jest.js", "--runInBand", "--runTestsByPath",
         "packages/ui/components/auth-kabinet-demo.test.tsx", "apps/standalone/components/dashboard-pivot.test.tsx",
         "packages/ui/components/auth15-demo.test.tsx", "packages/ui/components/auth16-demo.test.tsx",
         "packages/ui/components/NavigatorHero.test.tsx", "apps/standalone/components/product-header-nav-slogan.test.tsx",
         "apps/standalone/components/brand-rename.test.tsx", "packages/ui/lib/demo-cert.test.ts"],
    ]),
    ("warmup", "warmup.yml contracts", "F-CERT-H1 storage-warmup contracts (registry/fail-closed/lifespan ordering)", [
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_warmup*.py", "-v"],
    ]),
    ("warmup-postgres", "warmup.yml postgres", "F-CERT-H1 native: deadlock-class repro + lifespan coexistence on disposable PostgreSQL", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/warmup/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/warmup/verify_postgres.py"],
    ]),
    ("authcert", "authcert.yml contracts", "AUTH-CERT browser-layer/static oracles (no DSN)", [
        [sys.executable, "scripts/authcert/verify_browser.py"],
    ]),
    ("authcert-postgres", "authcert.yml postgres", "AUTH-CERT native end-to-end acceptance on disposable PostgreSQL", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/authcert/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/authcert/verify_postgres.py"],
    ]),
    ("auth25", "auth25.yml contracts", "AUTH-25 reconciliation/restore/launch contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth25/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth25*.py", "-v"],
    ]),
    ("auth25-postgres", "auth25.yml postgres", "AUTH-25 native reconciliation/watermark/launch oracles", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth25/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth25/verify_postgres.py"],
    ]),
    ("auth24", "auth24.yml contracts", "AUTH-24 wallet READ/lifecycle contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth24/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth24*.py", "-v"],
    ]),
    ("auth24-postgres", "auth24.yml postgres", "AUTH-24 native wallet read/privacy/lifecycle flows", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth24/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth24/verify_postgres.py"],
    ]),
    ("auth23", "auth23.yml contracts", "AUTH-23 refund/dispute contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth23/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth23*.py", "-v"],
    ]),
    ("auth23-postgres", "auth23.yml postgres", "AUTH-23 native refund saga/dispute/exposure flows", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth23/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth23/verify_postgres.py"],
    ]),
    ("auth22", "auth22.yml contracts", "AUTH-22 top-up quote/checkout/credit contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth22/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth22*.py", "-v"],
    ]),
    ("auth22-postgres", "auth22.yml postgres", "AUTH-22 native top-up saga duplicates/spoof/tamper flows", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth22/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth22/verify_postgres.py"],
    ]),
    ("auth21", "auth21.yml contracts", "AUTH-21 wallet/credit-lot contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth21/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth21*.py", "-v"],
    ]),
    ("auth21-postgres", "auth21.yml postgres", "AUTH-21 native wallet FEFO/expiry/refund flows", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth21/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth21/verify_postgres.py"],
    ]),
    ("auth20", "auth20.yml contracts", "AUTH-20 audit/ops: lockdown, marks, catalog contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth20/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth20*.py", "-v"],
    ]),
    ("auth20-postgres", "auth20.yml postgres", "AUTH-20 native ledger/reconcile/quarantine/lockdown flows", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth20/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth20/verify_postgres.py"],
    ]),
    ("auth19", "auth19.yml contracts", "AUTH-19 OIDC / personal email entry + PA-00 baseline, PA-01 reading contracts and PA-02 HTTP route contracts and PA-03 select regression and PA-04 MULTI/demo projection and PA-05 light runs/source contracts + scientific import isolation", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth19/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth19*.py", "-v"],
    ]),
    ("auth19-postgres", "auth19.yml postgres", "AUTH-19 native trial/OIDC/selection/audit + required ARP-06 refusals, PA-00 characterization, PA-01 user reading contracts and PA-02 HTTP routes + PA-03 password/email/OIDC/MFA select + PA-04 projection/privacy/no-touch + PA-05 scoped source/runs/raw restore + actual-frame pre-write guard", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth19/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth19/verify_postgres.py"],
    ]),
    ("auth18", "auth18.yml contracts", "AUTH-18 provider / quote / proration contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth18/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth18*.py", "-v"],
    ]),
    ("auth18-postgres", "auth18.yml postgres", "AUTH-18 native payment / inbox / fencing / rollback", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth18/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth18/verify_postgres.py"],
    ]),
    ("auth17", "auth17.yml contracts", "AUTH-17 invitations / seats / OWNER transfer contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth17/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth17*.py", "-v"],
    ]),
    ("auth17-postgres", "auth17.yml postgres", "AUTH-17 native invitations / capacity / OWNER / audit races", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth17/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth17/verify_postgres.py"],
    ]),
    ("auth16", "auth16.yml contracts", "AUTH-16 admission / expiry / quotas / cleanup contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth16/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth16*.py", "-v"],
    ]),
    ("auth16-postgres", "auth16.yml postgres", "AUTH-16 native campaign / isolation / audit / races", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth16/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth16/verify_postgres.py"],
    ]),
    ("auth15", "auth15.yml contracts", "AUTH-15 finite campaigns / isolated entry contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth15/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth15*.py", "-v"],
    ]),
    ("auth15-postgres", "auth15.yml postgres", "AUTH-15 native campaign / isolation / audit / races", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth15/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth15/verify_postgres.py"],
    ]),
    ("auth14", "auth14.yml contracts", "AUTH-14 fixed-point CU / benchmark / process bounds", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth14/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth14*.py", "-v"],
    ]),
    ("auth14-postgres", "auth14.yml postgres", "AUTH-14 native metered adapters / settle / capacity", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth14/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth14/verify_postgres.py"],
    ]),
    ("auth13", "auth13.yml contracts", "AUTH-13 bounded process / stop proof / worker contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth13/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth13*.py", "-v"],
    ]),
    ("auth13-postgres", "auth13.yml postgres", "AUTH-13 native worker races / adapters / fencing", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth13/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth13/verify_postgres.py"],
    ]),
    ("auth12", "auth12.yml contracts", "AUTH-12 atomic ledger/reservation contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth12/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth12*.py", "-v"],
    ]),
    ("auth12-postgres", "auth12.yml postgres", "AUTH-12 native PostgreSQL resource races / audit rollback", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth12/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth12/verify_postgres.py"],
    ]),
    ("auth11", "auth11.yml contracts", "AUTH-11 scientific admission / workload / execution fence", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth11/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth11*.py", "-v"],
    ]),
    ("auth11-postgres", "auth11.yml postgres", "AUTH-11 native PostgreSQL route matrix / baseline / downgrade", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth11/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth11/verify_postgres.py"],
    ]),
    ("auth10", "auth10.yml contracts", "AUTH-10 durable API keys / scope / operator contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth10/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth10*.py", "-v"],
    ]),
    ("auth10-postgres", "auth10.yml postgres", "AUTH-10 native PostgreSQL rotation / revoke / audit fault", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth10/requirements.txt", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth10/verify_postgres.py"],
    ]),
    ("auth09", "auth09.yml contracts", "AUTH-09 Object ownership / operator / legacy migration", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth09/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth09*.py", "-v"],
    ]),
    ("auth09-postgres", "auth09.yml postgres", "AUTH-09 native PostgreSQL ownership / restore / CAS / audit", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth09/requirements.txt"],
        [sys.executable, "-m", "pip", "install", "-r", "apps/api/requirements.txt"],
        [sys.executable, "scripts/auth09/verify_postgres.py"],
    ]),
    ("auth08", "auth08.yml contracts", "AUTH-08 Account-effective capabilities / lifecycle / me", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth08/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth08*.py", "-v"],
    ]),
    ("auth08-postgres", "auth08.yml postgres", "AUTH-08 native PostgreSQL lifecycle / CAS / audit", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth08/requirements.txt"],
        [sys.executable, "scripts/auth08/verify_postgres.py"],
    ]),
    ("auth06", "auth06.yml contracts", "AUTH-06 proxy / CSRF / login UI", [
        [sys.executable,"-m","pip","install","-r","scripts/auth06/requirements.txt"],
        ["npm","ci","--ignore-scripts","--no-audit","--no-fund"],
        ["node","node_modules/jest/bin/jest.js","--ci","--runInBand","packages/ui/server/firstPartyProxy.test.ts","packages/ui/lib/browserTransport.test.ts","packages/ui/lib/authClient.test.ts","packages/ui/lib/auth06SourceBoundary.test.ts","packages/ui/components/LoginScreen.test.tsx","packages/ui/components/auth19-login.test.tsx","packages/ui/components/arp06-login.test.tsx","packages/ui/context/AuthContext.test.tsx"],
        [sys.executable,"-m","unittest","discover","-s","tests/unit","-p","test_auth06*.py","-v"],
        [sys.executable,"scripts/auth06/generate_proxy_routes.py","--check"],
    ]),
    ("auth06-postgres", "auth06.yml postgres", "AUTH-06 live PostgreSQL / two-origin HTTPS", [
        [sys.executable,"-m","pip","install","-r","scripts/auth06/requirements.txt"],
        ["npm","ci","--ignore-scripts","--no-audit","--no-fund"],
        [sys.executable,"scripts/auth06/verify_postgres.py"],
    ]),
    # AUTH-07 (2026-11-06): named-сессии админ-области вместо key-only.
    # Паритет auth07.yml (ubuntu + windows): pytest tests/api — контракт
    # require_admin_role (роль+MFA), программный канал API-ключей,
    # logs-роутер; Postgres не нужен (фейки через app.state).
    # Шаг 2 (AUTH-07-HOTFIX2): windows-паритет — этот же тест под
    # блокировкой Unix-only stdlib (import resource -> ImportError, как
    # на windows-2025). Без шага класс инцидента «локально зелено,
    # CI красно на Windows» (ModuleNotFoundError на collection) не
    # ловится до пуша.
    ("auth07", "auth07.yml contracts", "AUTH-07 admin named-session / MFA / logs + windows-паритет", [
        [sys.executable,"-m","pip","install","-r","apps/api/requirements.txt",
         "-r","requirements-dev.txt"],
        [sys.executable,"-m","pytest","tests/api/test_auth07_admin_sessions.py","-v"],
        [sys.executable,"scripts/windows_parity.py",
         "tests/api/test_auth07_admin_sessions.py","-v"],
    ]),
    ("auth05", "auth05.yml contracts", "AUTH-05 MFA / bootstrap / recovery contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth05/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth05*.py", "-v"],
    ]),
    ("auth05-postgres", "auth05.yml postgres", "AUTH-05 LIVE PostgreSQL MFA / HTTP / replay", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth05/requirements.txt"],
        [sys.executable, "scripts/auth05/verify_postgres.py"],
    ]),
    ("auth04", "auth04.yml contracts", "AUTH-04 password / CSRF / route contracts (no DB)", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth04/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_auth04*.py", "-v"],
    ]),
    ("auth04-postgres", "auth04.yml postgres", "AUTH-04 LIVE PostgreSQL session / HTTP / fault contracts", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth04/requirements.txt"],
        [sys.executable, "scripts/auth04/verify_postgres.py"],
    ]),
    ("auth03", "auth03.yml contracts", "AUTH-03 unified context / ASGI adapters (no DB)", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth03/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit",
         "-p", "test_auth03*.py", "-v"],
    ]),
    ("auth03-postgres", "auth03.yml postgres", "AUTH-03 LIVE PostgreSQL context/currentness", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth03/requirements.txt"],
        [sys.executable, "scripts/auth03/verify_postgres.py"],
    ]),
    ("auth02", "auth02.yml contracts", "AUTH-02 storage unit contracts (no DB)", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth02/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit",
         "-p", "test_auth02_storage.py", "-v"],
    ]),
    ("auth02-postgres", "auth02.yml postgres", "AUTH-02 LIVE PostgreSQL (CISSTAT_AUTH_TEST_DSN required); restart-durability probe runs as a self-managed roundtrip (pgserver: real postmaster restart) in BOTH CI and local gate -- CI-REDFIX 09.12.2026", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth02/requirements.txt"],
        [sys.executable, "scripts/auth02/verify_postgres.py"],
        [sys.executable, "scripts/auth02/mutation_rehearsal.py"],
        [sys.executable, "scripts/auth02/restart_probe.py", "roundtrip",
         "--state", str(Path(tempfile.gettempdir()) / "local-auth02-restart.json")],
    ]),
    ("auth01", "auth01.yml", "AUTH-01 registry / OpenAPI / generated TS parity", [
        [sys.executable, "-m", "pip", "install", "-r", "scripts/auth01/requirements.txt"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit",
         "-p", "test_auth01_registry.py", "-v"],
        [sys.executable, "scripts/auth01/windows_locale_check.py"],
        [sys.executable, "scripts/auth01/generate.py", "--check"],
    ]),
    ("auth00", "auth00.yml", "AUTH-00 inventory + Git snapshot parity (default INDEX)", [
        # Fail early with an actionable snapshot mismatch before the slow suite.
        # No automatic staging: INDEX after explicit git add; HEAD before push.
        [sys.executable, "scripts/auth00/check_committed.py"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit",
         "-p", "test_auth00*.py", "-v"],
        [sys.executable, "scripts/auth00/inventory.py", "--check"],
        # Keep the final parity fence if sources change during the unit suite.
        [sys.executable, "scripts/auth00/check_committed.py"],
    ]),
    ("personal-account", "AUTH19 + PA06 acceptance", "PA06 complete acceptance source bindings and shell/history regression", [
        [sys.executable, "-m", "unittest", "tests.unit.test_auth19_pa06_evidence", "-v"],
        [sys.executable, "scripts/pa06/windows_locale_check.py"],
        [sys.executable, "scripts/pa06/verify.py", "--source-only"],
    ]),
    ("rules", "test_rules.yml", "Validation rules sanity check", [
        [sys.executable, "-c", RULES_CHECK],
    ]),
    # V2.3 (2026-11-06): session_backend memory -> Postgres. Живой
    # Postgres-контракт слоя 1 сессий (CAS/TTL/prune/readiness/REST-смоук
    # /health/ops). Опциональный gate (паритет authXX-postgres): нужен
    # disposable DSN в CISSTAT_TEST_PG_DSN; без него gate честно падает
    # (не skip) -- пуш с «непроверенным durable» невозможен молча.
    ("session-postgres", "test.yml (V2.3, live PG opt-in)", "Session backend Postgres: CAS/TTL/prune/health на живой БД", [
        [sys.executable, "-c",
         ("import os; assert os.environ.get('CISSTAT_TEST_PG_DSN'), "
          "'CISSTAT_TEST_PG_DSN обязателен (disposable Postgres DSN, паритет authXX-postgres)'")],
        [sys.executable, "-m", "pip", "install", "-r", "apps/api/requirements.txt"],
        [sys.executable, "-m", "pytest", "tests/api/test_session_store_postgres.py", "-v"],
    ]),
    ("pytest", "test.yml (develop/refactor only)", "pip install + полный python -m pytest tests/", [
        [sys.executable, "-m", "pip", "install", "--upgrade", "pip"],
        [sys.executable, "-m", "pip", "install", "-r", "requirements.txt",
         "-r", "apps/api/requirements.txt", "-r", "requirements-dev.txt"],
        [sys.executable, "-m", "pytest", "tests/", "-v"],
    ]),
    ("jest", "jest.yml", "All Jest tests + renderer build + typecheck:all", [
        ["npm", "ci", "--include=dev", "--workspaces", "--include-workspace-root",
         "--ignore-scripts", "--no-audit", "--no-fund"],
        ["npm", "run", "test:ci"],
        ["npm", "run", "build", "--workspace=@cisstat/print-renderer"],
        ["npm", "run", "typecheck:all"],
    ]),
    ("personal-account-browser", "PA06 explicit local Chromium", "Both built shells, themes/keyboard/history/restore and whole-document layout", [
        # jest/typecheck:all removes .next. Build here so the opt-in gate is
        # self-contained and cannot accidentally use an earlier build.
        ["npm", "run", "build:all"],
        ["node", "scripts/pa06/verify_ui.cjs"],
    ]),
]


def _configure_console() -> None:
    """Configure both CLI streams before argparse/headings (Windows redirected CP1252)."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="backslashreplace")


def _utf8_environment() -> dict[str, str]:
    """Child processes must not inherit a legacy console codec from the parent."""
    return {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}


def _npm() -> str:
    found = shutil.which("npm")
    if not found:
        raise SystemExit("npm не найден в PATH — установите Node.js 22 (как в jest.yml)")
    return found


def prepare_commands(commands: list[list[str]], target: str) -> list[list[str]]:
    """Copy gate commands; select the Git snapshot without staging any files."""
    return [[*command, "--target", target]
            if len(command) > 1 and command[1] == "scripts/auth00/check_committed.py"
            else list(command) for command in commands]


def _logged_command(command: list[str], log) -> int:
    """Keep the original exit code; console and UTF-8 file receive one stream."""
    env = _utf8_environment()
    with subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                          errors="replace", env=env) as process:
        for line in process.stdout:
            log.write(line)
            log.flush()
            try:
                print(line, end="", flush=True)
            except UnicodeEncodeError:
                # Redirected Windows consoles can still use a legacy codepage.
                encoding = getattr(sys.stdout, "encoding", None) or "ascii"
                print(line.encode(encoding, errors="backslashreplace").decode(encoding),
                      end="", flush=True)
        return process.wait()


def run_gate(name: str, commands: list[list[str]], skip_install: bool,
             failures: dict | None = None) -> tuple[bool, float]:
    started = time.monotonic()
    log_path = ROOT / "logs/local_gates" / (name + ".log")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log = log_path.open("w", encoding="utf-8", newline="\n")
    print("    Full gate log: " + str(log_path), flush=True)
    try:
        for original in commands:
            command = list(original)
            is_install = command[:2] == ["npm", "ci"] or command[1:3] == ["-m", "pip"]
            if skip_install and is_install:
                print("    (установка зависимостей пропущена: --skip-install)")
                continue
            if command and command[0] == "npm":
                command = [_npm(), *command[1:]]
            heading = "    $ " + " ".join(command)
            print(heading, flush=True)
            if log is not None:
                log.write(heading + "\n")
                log.flush()
                code = _logged_command(command, log)
            else:
                code = subprocess.run(command, cwd=ROOT, check=False, env=_utf8_environment()).returncode
            if code:
                detail = "    FAILED STEP (exit " + str(code) + "): " + " ".join(command)
                print(detail, flush=True)
                if log is not None:
                    log.write(detail + "\n")
                    print("    Полный вывод: " + str(log_path), flush=True)
                if failures is not None:
                    failures[name] = {"command": command, "log": log_path}
                return False, time.monotonic() - started
        return True, time.monotonic() - started
    finally:
        if log is not None:
            log.close()


def staging_manifests() -> list[str]:
    """Suggest the latest delivered AUTH task, preserving explicit operator staging."""
    candidates = [p for p in (ROOT / "scripts").glob("auth[0-9][0-9]") if (p / "files.txt").is_file()]
    if not candidates:
        return ["scripts/auth10/files.txt", "scripts/auth10/hotfix01/files.txt"]
    task = max(candidates, key=lambda p: int(p.name[4:]))
    paths = [task / "files.txt", *sorted(task.glob("hotfix[0-9][0-9]/files.txt"))]
    return [p.relative_to(ROOT).as_posix() for p in paths]


def main() -> int:
    _configure_console()
    # Список имён строится из GATES: статические строки в трёх местах
    # расходились с фактом (AUTH-20/21 добавили гейты, но не строки подсказок).
    all_gate_names = ", ".join(g[0] for g in GATES)
    parser = argparse.ArgumentParser(
        description="Локальный прогон CI-гейтов перед пушем (паритет GitHub Actions)")
    parser.add_argument("--only", metavar="a,b,c",
                        help="запустить только выбранные гейты (" + all_gate_names + ")")
    parser.add_argument("--auth00-target", choices=("index", "head"), default="index",
                        help="AUTH-00: index после явного git add (default), head после commit перед push")
    parser.add_argument("--staging-manifest", action="append", default=None, metavar="PATH",
                        help="явный manifest текущей поставки для ручного git add; автоматического staging нет")
    parser.add_argument("--skip-install", action="store_true",
                        help="пропустить npm ci / pip install (повторные локальные прогоны)")
    parser.add_argument("--with-pa06-browser", action="store_true", help="PA06 real built account pages; explicit CISSTAT_TEST_CHROMIUM_PATH")
    parser.add_argument("--with-svis-sheet-native",action="store_true",help="SVIS-11 real Chromium A4/page-set gate; explicit browser required")
    parser.add_argument("--with-svis-print-native", action="store_true", help="SVIS-10 real Chromium gate (explicit browser required)")
    parser.add_argument("--with-pytest", action="store_true",
                        help="добавить полный pytest-гейт (нужен для push в develop/refactor/*)")
    parser.add_argument("--with-auth02-postgres", action="store_true",
                        help="добавить live PG проверки; нужен disposable CISSTAT_AUTH_TEST_DSN (в CI обязательны)")
    parser.add_argument("--with-auth03-postgres", action="store_true",
                        help="добавить live PG context/currentness; нужен disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-auth06-postgres", action="store_true",
                        help="добавить PostgreSQL / two-origin HTTPS proof")
    parser.add_argument("--with-auth05-postgres", action="store_true",
                        help="добавить PostgreSQL MFA/bootstrap/recovery проверки")
    parser.add_argument("--with-auth04-postgres", action="store_true",
                        help="добавить PostgreSQL session/HTTP/fault проверки; нужен disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-pgv-png-overflow-native",action="store_true",help="strict real Chromium and disposable PG regression")
    parser.add_argument("--with-admin-resources-postgres", action="store_true", help="native admin quotas; requires disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-pgv-png-ssr-postgres", action="store_true", help="native Python to Node SSR boundary; disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-pgv-png-postgres", action="store_true",
                        help="native fresh-upload PNG regression; disposable CISSTAT_AUTH_TEST_DSN required")
    parser.add_argument("--with-personal-demo-postgres", action="store_true", help="personal trial native HTTP/SQL tests; disposable PostgreSQL DSN required")
    parser.add_argument("--with-authcert-postgres", action="store_true",
                        help="native AUTH-CERT end-to-end acceptance requires a disposable PostgreSQL DSN")
    parser.add_argument("--with-warmup-postgres", action="store_true",
                        help="F-CERT-H1 native warmup oracles (deadlock-class repro + lifespan coexistence); нужен disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-auth25-postgres", action="store_true",
                        help="добавить native PostgreSQL reconciliation/watermark/launch проверки; нужен disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-auth24-postgres", action="store_true",
                        help="добавить native PostgreSQL wallet read/privacy/lifecycle проверки; нужен disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-auth23-postgres", action="store_true",
                        help="добавить native PostgreSQL refund/dispute проверки; нужен disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-auth22-postgres", action="store_true",
                        help="добавить native PostgreSQL top-up quote/checkout/credit проверки; нужен disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-auth21-postgres", action="store_true",
                        help="добавить native PostgreSQL wallet/lot проверки; нужен disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-auth20-postgres", action="store_true", help="AUTH-20 native reconcile/quarantine/lockdown/audit delivery")
    parser.add_argument("--with-auth19-postgres", action="store_true", help="AUTH-19 native external entry / selection / audit")
    parser.add_argument("--with-auth18-postgres", action="store_true", help="AUTH-18 native provider saga")
    parser.add_argument("--with-auth17-postgres", action="store_true", help="AUTH-17 native team/capacity/OWNER races")
    parser.add_argument("--with-auth16-postgres", action="store_true", help="AUTH-16 native lifecycle / quotas / cleanup")
    parser.add_argument("--with-auth15-postgres", action="store_true",
                        help="добавить AUTH-15 native PostgreSQL campaign / isolation / races")
    parser.add_argument("--with-auth14-postgres", action="store_true",
                        help="добавить AUTH-14 PostgreSQL metering / capacity / replay")
    parser.add_argument("--with-auth13-postgres", action="store_true",
                        help="добавить AUTH-13 PostgreSQL worker / fencing / reconciliation")
    parser.add_argument("--with-auth12-postgres", action="store_true",
                        help="добавить AUTH-12 native ledger/reservation; disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-auth11-postgres", action="store_true",
                        help="добавить AUTH-11 real PostgreSQL scientific/route proof; disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-auth10-postgres", action="store_true",
                        help="добавить AUTH-10 native key lifecycle; disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-auth09-postgres", action="store_true",
                        help="добавить AUTH-09 native object/migration проверки; disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-auth08-postgres", action="store_true",
                        help="добавить AUTH-08 PostgreSQL Account lifecycle/CAS/audit; нужен disposable CISSTAT_AUTH_TEST_DSN")
    parser.add_argument("--with-session-postgres", action="store_true",
                        help="добавить V2.3 live PG проверку session backend; нужен disposable CISSTAT_TEST_PG_DSN")
    parser.add_argument("--fail-fast", action="store_true",
                        help="остановиться на первом упавшем гейте")
    parser.add_argument("--jest-workers", metavar="N", type=int, default=None,
                        help="переопределить maxWorkers для test:ci (машины с малой RAM: "
                             "по умолчанию CI держит 2 воркера и на 4 ГБ RAM воркера "
                             "может убить OOM-killer с SIGKILL; CI-раннеры 16 ГБ не страдают)")
    parser.add_argument("--list", action="store_true", help="показать гейты и выйти")
    args = parser.parse_args()

    if args.staging_manifest:
        for name in args.staging_manifest:
            path = Path(name)
            if path.is_absolute() or ".." in path.parts or not (ROOT / path).is_file():
                parser.error("staging manifest must be an existing repository-relative file: " + name)
    excluded = set()
    if not args.with_svis_sheet_native:
        excluded.add("svis-sheet-native")
    if not args.with_svis_print_native:
        excluded.add("svis-print-native")
    if not args.with_pgv_png_overflow_native:
        excluded.add("pgv-png-overflow-native")
    if not args.with_admin_resources_postgres:
        excluded.add("admin-resources-postgres")
    if not args.with_pgv_png_ssr_postgres:
        excluded.add("pgv-png-ssr-postgres")
    if not args.with_pgv_png_postgres:
        excluded.add("pgv-png-postgres")
    if not args.with_personal_demo_postgres:
        excluded.add("personal-demo-postgres")
    if not args.with_pytest:
        excluded.add("pytest")
    if not args.with_auth02_postgres:
        excluded.add("auth02-postgres")
    if not args.with_auth03_postgres:
        excluded.add("auth03-postgres")
    if not args.with_auth06_postgres:
        excluded.add("auth06-postgres")
    if not args.with_auth05_postgres:
        excluded.add("auth05-postgres")
    if not args.with_auth04_postgres:
        excluded.add("auth04-postgres")
    if not args.with_authcert_postgres:
        excluded.add("authcert-postgres")
    if not args.with_auth25_postgres:
        excluded.add("auth25-postgres")
    if not args.with_auth24_postgres:
        excluded.add("auth24-postgres")
    if not args.with_auth23_postgres:
        excluded.add("auth23-postgres")
    if not args.with_auth22_postgres:
        excluded.add("auth22-postgres")
    if not args.with_warmup_postgres:
        excluded.add("warmup-postgres")
    if not args.with_auth21_postgres:
        excluded.add("auth21-postgres")
    if not args.with_auth20_postgres:
        excluded.add("auth20-postgres")
    if not args.with_pa06_browser:
        excluded.add("personal-account-browser")
    if not args.with_auth19_postgres:
        excluded.add("auth19-postgres")
    if not args.with_auth18_postgres:
        excluded.add("auth18-postgres")
    if not args.with_auth17_postgres:
        excluded.add("auth17-postgres")
    if not args.with_auth16_postgres:
        excluded.add("auth16-postgres")
    if not args.with_auth15_postgres:
        excluded.add("auth15-postgres")
    if not args.with_auth14_postgres:
        excluded.add("auth14-postgres")
    if not args.with_auth13_postgres:
        excluded.add("auth13-postgres")
    if not args.with_auth12_postgres:
        excluded.add("auth12-postgres")
    if not args.with_auth11_postgres:
        excluded.add("auth11-postgres")
    if not args.with_auth10_postgres:
        excluded.add("auth10-postgres")
    if not args.with_auth09_postgres:
        excluded.add("auth09-postgres")
    if not args.with_auth08_postgres:
        excluded.add("auth08-postgres")
    if not args.with_session_postgres:
        excluded.add("session-postgres")
    order = [g for g in GATES if g[0] not in excluded]
    full = list(GATES)
    if args.only:
        selected = [g for g in full if g[0] in args.only.split(",")]
    else:
        selected = order
    if args.jest_workers:
        for gate in selected:
            if gate[0] == "jest":
                for i, cmd in enumerate(gate[3]):
                    if cmd[:3] == ["npm", "run", "test:ci"]:
                        gate[3][i] = [*cmd, "--", f"--maxWorkers={args.jest_workers}"]
    if args.list:
        for name, origin, description, commands in full:
            mark = "*" if name not in excluded else " "
            print(f" {mark} {name:7s} <- {origin:32s} {description}")
        print("\n* = входит в прогон по умолчанию (push в main); "
              "pytest добавляется --with-pytest; live PG — --with-auth02-postgres/--with-auth03-postgres/"
              "--with-auth04-postgres/--with-auth05-postgres/--with-auth06-postgres/--with-auth08-postgres/"
              "--with-auth09-postgres/--with-auth10-postgres/--with-auth11-postgres/--with-auth12-postgres/"
              "--with-auth13-postgres/--with-auth14-postgres/--with-auth15-postgres/--with-auth16-postgres/"
              "--with-auth17-postgres/--with-auth18-postgres/--with-auth19-postgres/--with-auth20-postgres/"
              "--with-auth21-postgres/--with-auth22-postgres/--with-auth23-postgres/"
              "--with-auth24-postgres/--with-auth25-postgres/"
              "--with-authcert-postgres/--with-warmup-postgres/--with-session-postgres/--with-pgv-png-postgres")
        return 0
    if not selected:
        parser.error("ничего не выбрано; доступно: " + all_gate_names)

    rev = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    ).stdout.strip()
    names = ", ".join(g[0] for g in selected)
    print(f"Локальные гейты (база {rev}, AUTH-00 target={args.auth00_target.upper()}): {names}", flush=True)
    failures = {}
    results: list[tuple[str, bool, float]] = []
    failed = False
    for name, origin, description, commands in selected:
        print(f"\n=== ГЕЙТ {name} ({origin}) — {description}", flush=True)
        ok, seconds = run_gate(name, prepare_commands(commands, args.auth00_target), args.skip_install, failures)
        results.append((name, ok, seconds))
        print(f"--- {name}: {'PASS' if ok else 'FAIL'} ({seconds:.1f} c)", flush=True)
        if not ok and args.fail_fast:
            break
    print("\n=== СВОДКА ===")
    for name, ok, seconds in results:
        print(f"  {'PASS' if ok else 'FAIL'}  {name:7s} {seconds:7.1f} c")
    for name, detail in failures.items():
        print("  FAILED STEP " + name + ": " + " ".join(detail["command"]))
        if detail["log"]:
            print("  Полный лог: " + str(detail["log"]))
        if name == "auth00" and "scripts/auth00/check_committed.py" in detail["command"]:
            try:
                worktree_failed = detail["log"] is not None and "WORKTREE inventory check failed:" in detail["log"].read_text(encoding="utf-8")
            except OSError:
                worktree_failed = False
            if worktree_failed:
                print("  WORKTREE не соответствует reviewed inventory. Проверьте названные в auth00.log файлы и карту поставки.")
                print("  Одного staging недостаточно; не перегенерируйте inventory только ради PASS.")
            else:
                print("  До commit: просмотрите изменения и явно подготовьте INDEX:")
                for manifest in (args.staging_manifest or staging_manifests()):
                    print("    git add --pathspec-from-file=" + manifest)
                print("  После commit проверяйте HEAD: --auth00-target head. Автоматического staging нет.")
            print("    python scripts/local_gates.py --only auth00 --skip-install")
    failed = any(not ok for _, ok, _ in results)
    names_run = {name for name, _, _ in results}
    missing_live = [name for name in ("auth02", "auth03", "auth04", "auth05", "auth06", "auth08", "auth09", "auth10", "auth11", "auth12", "auth13", "auth14", "auth15", "auth16", "auth17", "auth18", "auth19", "auth20", "auth21", "auth22", "auth23")
                    if name in names_run and name + "-postgres" not in names_run]
    if not failed and missing_live:
        print("\nИТОГ: выбранные гейты зелёные; live PostgreSQL не проверен: "
              + ", ".join(missing_live) + " (нужны соответствующие --with-authXX-postgres; native CI отдельно)")
    else:
        print("\nИТОГ: " + ("выбранные гейты зелёные" if not failed
                            else "НЕ ПУШТЕ — есть красные гейты"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

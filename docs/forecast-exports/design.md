# Forecasting scientific export audit

Base: 9e87498ffbc749153ca0ae78dfd6b2eec462fd48.

Scope: forecast chart, panel chart, panel table, forecast comparison,
sensitivity, expected backtest accuracy, D12 actual/forecast comparison.
All use V01 and the shared print pipeline, three standard profiles, PNG
(single page) or ZIP (multiple PNG pages with metadata/manifest). Forecasting
has no implemented PDF contract; do not advertise PDF or rename a ZIP as PNG.
Existing CSV/JSON forecast data exports remain available.

The API corpus accepts all 21 view/profile combinations, including A4 portrait
sensitivity. Acceptance does not prove successful native rendering. Inspection
found unbounded flex cards and independently paginated label/value blocks.
A regression test first demonstrates the missing width/atomicity contract.
Constrain cards to the available content width, allow arbitrary-word wrapping,
and keep each label/value together. Do not reduce scientific typography, crop,
drop combinations, fabricate missing values, or bypass page budgets.

A separate display/export mismatch exists: Forecasting drops response headers
and exports the latest result instead of the selected displayed response.
Retain response identities by view family, load selected historical details,
and disable print when the matching identity is unavailable. Sensitivity
recalculation must not overwrite the chart/accuracy identity. D12 detail and
panel response must carry their own identities. Both chart export entry points
must use the same selected response and standard profile control.

Validation: RED/GREEN cards and response identity tests, complete seven-view /
three-profile API-to-render-payload corpus, MIME/extension/archive checks,
existing scientific/export suites, AUTH00 route audit, typechecks/builds,
strict PGV certification. A native Chromium oracle is supplied; lack of the
approved browser is a hard failure, never a successful skip. Real browser
installation is currently blocked by official CDN HTTP 403/400 responses.

Risks: shared cards affect other modules (test adjacent rendering); new source
identity may be absent on failed freeze (honest disabled state); historical
read must not recompute science; source manifest and AUTH00 line-based entries
must be refreshed only after semantic route review. No routes, permissions,
scientific calculations or print budgets are intentionally changed.

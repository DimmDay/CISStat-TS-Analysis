# Forecast chart print layout — 21.12.2026

Base: 93fabf47a73a022e0a0cb6d15c970f4758be7152.

Cause under investigation: full-width scaling of the 468px screen SVG makes
landscape plots too tall. Prior native fixture used a flat synthetic SVG.

Design before code: reuse ForecastChart's actual ComposedChart and buildRows,
with explicit print width/height and physical font size. Transfer only frozen
forecast fields into a new shared_chart kind forecast/1 while building NEW
snapshots. No science calls, SVG compression, clipping or font reduction.
A view-scoped builder identity revision prevents reuse of failed old jobs.
Legacy snapshots remain on their exact old SVG path. OOF/panel are unchanged.

Risks: preserve history/forecast bridge, interval and anomaly semantics, nulls,
metadata, source identity and strict validators. Keep native overflow refusal
for genuinely oversized metadata; no limits/sandbox changes. Test renderer
SSR/geometry, source transfer/identity and actual native pagination when the
pinned browser is available. Route inventory and ARP08 remain strict.

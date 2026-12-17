# Modeling volumes and PDF — 3abc380, 17.12.2026

## Scope and process

Frozen Modeling reports only (pgv.modeling_report/1). Ordinary PNG outputs of
up to 20 pages retain page_set/2. Larger reports become a versioned collection:
max 5 volumes × 20 measured pages = 100 pages. All volumes share the existing renderer 60-second deadline, 8 MiB request,
50 MiB output and memory/PID limits; job supervisor/lease/publication remain
unchanged. A volume does not restart a deadline or admit another reservation.
Over-budget/indivisible content fails honestly; CSV/JSON remains available.
No scientific recomputation, smaller typography or truncation.

## Implementation boundaries

- New immutable builder /9; only its Modeling reports opt into collection/1.
- paginatePassportDocument retains global logical section:ordinal IDs and
  repeated headers/source refs; footer reserves volume and local/global folios
  before measurement. Legacy paginator calls retain max20 and previous folios.
- PNG collections store volume-NNN/page-NNN.png; PDF mode uses Chromium PDF
  from the SAME measured page DOM, scale 96/300 translates print pixels into
  physical paper size. Text/vector content and embedded fonts are retained.
  One PDF volume downloads as PDF; multiple PDF volumes download as ZIP.
- One collection manifest binds exact payload, profile, ordered volume/page
  identities, source refs, global units and hashes; bounded Python validation
  checks ZIP members, pages/volumes/order/coverage/physical PDF geometry and
  rejects active PDF features before existing atomic publication plus sidecar.
- PDF is allowed only for a new frozen Modeling report, checked both at request
  admission and worker assembly; no P01/P02/legacy PDF capability is added.
- Existing URL/auth/admission/job/CAS/download/audit paths remain authoritative.
  HTTP format contract is extended, so actual AUTH00 review is mandatory even
  when URL/method counts stay unchanged. No schema migration/new env/dependency.
- Export selector adds PDF; Documents metadata preview exposes volume ranges.

## Risks and verification

TDD before runtime edits: boundary forgery/missing/duplicate/gapped units,
missing/swapped volumes, wrong format/source/profile, oversized ZIP and PDF
active content; HTTP→worker→ready→authorized download/replay for both formats,
failed late volume produces no ready; UI format/reset; legacy page_set tests.
Compiled SSR/controlled outputs are distinct from native PNG/PDF acceptance.
Native CI exercises actual measured >20 pages, all PNG fragments, PDF page
count/physical size/text/font checks and same production Python validator.
Run svis-modeling, PGV print/freeze/sheet/overflow, AUTH00 actual routes,
ARP08 contract pin, exact Jest inventory, typechecks/builds and full PGV gate.
ZIP exact changed/new manifest, CRC/byte parity, clean base overlay, full
worklog15 and VM full coherent API/web/renderer runbook. No commit/push or VM
operations by agent. Prior uncertain/holds/aware rollback retained.

## Independent completeness and replay

Each collection page carries section/row/column cell identities lifted from the
actual paginated DOM. API independently derives the expected cell set from
frozen shared tables, rejecting lost final rows even if all advertised unit
ordinals and counts remain contiguous. Existing global unit/section checks
remain mandatory. Native oracle separately compares exact text fragments.
PNG/PDF have distinct immutable print revisions and metadata sidecars. Ready
replay returns stored bytes; no claim that separate Chromium PDF renders have
identical volatile PDF metadata. PDF is ordinary text/vector PDF, not PDF/A or
a new legal signature format. OOF stays in the existing PNG/data export path.

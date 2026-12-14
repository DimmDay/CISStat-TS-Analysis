# PGV context identity fix

UI acceptance of ARP-08 reported request `req-12f397db840a` for
`RUN-0D92378267BB468BA8650B818B0AA752`: a freshly displayed distribution
returns `409 context_changed` even after a page refresh. The existing
checkpoint was saved with a data snapshot, revision 0; access renewal and
chart/passport downloads succeeded. Distribution export remains unaccepted.

The isolated HTTP reproduction uploads a real CSV, requests distribution,
selects target/date, requests the identical distribution again and exports
using the exact fresh response headers. The two responses have different
context IDs but the same result_ref. The durable producer reuses the first
artifact and the correct export guard rejects its old context.

The shared response identity currently hashes values, parameters and dataset
metadata but omits target/date context. Version source facts to svis.source/3
and include captured context ID and data revision in that internal hash.
Use the same captured context for the response cache and eager/lazy freeze.
No clock value enters identity. Same response in the same context stays
idempotent. Existing svis.source/2 and legacy artifacts remain immutable;
refresh creates a distinct new result. Do not select another "latest"
artifact, change its stored context or weaken CAS to hide the mismatch.

TDD: real HTTP regression for structure-only change/fresh export and repeated
export; stale screen rejection without new artifacts; failed eager freeze
followed by lazy export with separate cached contexts; v2 artifact upgrade
with byte preservation. Existing svis-sheet gate already collects the
DistributionTriptychTests class on Linux/Windows, so no workflow or runner
dependency is added. Review AUTH-00 source fingerprints and verify unchanged
route/policy inventory, then build and check native triptych rendering.

No migration or account/resource mutation is required. Only API runtime code
changes; deploy through the regular coherent API/web/renderer release flow.
Production acceptance requires re-opening the existing distribution and
downloading/opening the new PNG after deployment. Previous access/source/
credit must not be reissued to work around this print defect.

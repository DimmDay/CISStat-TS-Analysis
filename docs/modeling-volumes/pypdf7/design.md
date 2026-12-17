# Modeling collections: pypdf7 test fixture compatibility

Base: 3abc380 + cisstat-modeling-volumes-pdf-3abc380.zip. Agent does not
fetch/switch/commit/push or change VM. User log svis-modeling-failure.log shows
98 tests with one error in the negative PDF fixture: PdfWriter.add_js raises
DeprecationError because it was removed in pypdf7. Failure precedes the call
of validate_collection. User AUTH00 and other gates were green. Linux task
runtime had pypdf6.21.4, where add_js only warned; this masked the dependency
compatibility error in the previous delivery.

TDD: install actual pypdf7.0.0 into an isolated task directory and run the
original test unchanged to reproduce RED. Construct the hostile PDF using
public PdfReader/PdfWriter.add_page and generic PDF objects: a page /AA /O
JavaScript action. Assert the serialized PDF really contains that action,
then require the production validator's exact PDF active-content refusal.
No version pin/downgrade, no skip, no weakening of runtime or the oracle.
Test the same collection corpus on pypdf6 and7, and rerun the exact98-test
failed step plus the worker/download/replay corpus on pypdf7.

Only test code and delivery/reviewed metadata change. Runtime, schemas, HTTP
routes, SQL, renderer, limits, authorization, workflow/dependencies are
unchanged. No VM build/apply/migration/access/CU operation is required for
this hotfix itself. The main volumes/PDF runtime patch still requires its
own coherent three-image release after teamlead commit/full green CI/native.

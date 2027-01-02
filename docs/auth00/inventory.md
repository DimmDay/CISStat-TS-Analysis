# AUTH-00 — route/operation inventory

База: `b9af29bf9e359403db16b280fe8c1ab402597e85`. Автоматически собранные входы + явная policy review.

**Observed — текущее поведение. Target — требования следующих AUTH-задач, не реализованные guards.**

Проверка: `python3 scripts/auth00/inventory.py --check`. Обновление после review: `--write`.

Источник истины и подробные evidence/dependencies/effects: [inventory.json](inventory.json).
Модель угроз: [threat_model.md](threat_model.md). Процесс и границы: [design.md](design.md).

| Вид | Число |
|---|---:|
| api | 301 |
| framework | 8 |
| internal_operation | 45 |
| legacy_authority | 1 |
| legacy_widget | 250 |
| page | 46 |
| proxy | 2 |
| renderer | 4 |
| static_asset | 1 |
| storage | 22 |
| task_alias | 4 |
| transport | 3 |
| worker | 13 |

## Классификации

| Policy | Observed | Target | Follow-up |
|---|---|---|---|
| account.diagnostics | ARP-00 trusted OS/Docker operator reader: isolated PostgreSQL READ ONLY REPEATABLE READ snapshot; allowlisted Account/Identity/membership/trial/scope/budget/wallet facts; explicit selection on ambiguous email/Account. No HTTP, credentials, science payload, mutation, admission or audit writes. | Preserve operator-only authority and safe output; future named ADMIN diagnostics require separately reviewed authenticated HTTP boundary. | AUTH-08 |
| account.personal.read | PA-02 user service READ over the PA-01 no-touch readers: personal opaque auth_session only, x-api-key/authorization rejected before any lookup, origin/fetch-site policy like the account family, SafeAuthRoute uniform error envelope and private,no-store on every response. overview/runs answer the PA-01 wire contracts from one READ ONLY REPEATABLE READ snapshot (server time, no counters, no locks, no DDL); runs is account+tenant scoped keyset paging capped 1..50 (page default 20) with the cursor bound to account/tenant/status and uniform 404 invalid_request on tampering; the science pointer cookie is a raw read-only hint that never provisions a session. PA-03 MONO UI consumes overview through the existing first-party transport with schema/context fencing, no background polling and local monotonic clocks; PA-08 named ADMIN also consumes this same current-Account projection at /admin/research; role/MFA remain SessionService authority and no cross-Account admin query is added. PA-04 reuses this snapshot for MULTI and two demo cards; additive optional current-account demo projection has stored trial state and own campaign/grant/retention timestamps only. No credentials, campaign identities or other participants are projected. Same repeatable-read/no-touch transaction; canonical decimal string bytes are preserved and per-item limits are not remaining storage. Finite own analysis budgets work without a plan-level ceiling. PA05 mounts the existing account/tenant-scoped list in the user cabinet, filters and 20-row cursor pages. Optional working_data is a bounded metadata/stat source probe after scoped selection (no dataset bytes or global/event reads); absent/unknown differ, filesystem evidence is non-atomic and final authority remains the existing command. Current science cookie is only a hint; explicit open/resume rechecks live working context. Raw restore requires explicit confirmation, no chained resume or automatic uncertain retry; full-document allowlisted navigation clears analysis caches. Current-session-only demo never probes cross-session sources. | Same no-touch first-party projection for user cabinet; no ADMIN routes, no programmatic API/API-quota accounting, no cross-account reads or response caching. | AUTH-CERT |
| account.team | AUTH-17 personal opaque session/current membership; OWNER commands with CAS/idempotency/mandatory audit. Recipient target binding and atomic seat admission; Account switch rotates SID without extending lifetime. Seat confirmation is trusted operator only; no browser purchase flag. PA-03: passwordless/email/OIDC select reuses credential-less issuance while preserving family, absolute expiry, auth_time, epoch and MFA proof in the same transaction. Both /account pages use a guest-safe three-tab shell for users; ADMIN keeps legacy AccountScreen. Tabs are fragments and never select an Account; explicit confirmed select still uses the same protected POST. PA-04 cabinet actions reuse existing handlers; user detail has an AuthSession context fence and MEMBER reduction, no extra list read. OWNER commercial MULTI retains sandbox billing and wallet source/ledger details without a second aggregate balance. ADMIN default presentation unchanged. Cabinet team and financial action completion refresh the same overview; controls/one-time invite codes stay mounted during resource refresh. Legacy ADMIN choices/detail are still published together after generation checks. The shared select/demo completion helper now forces document reload on /account (fragment replaceState + reload), because fragment assign alone does not clear AppShell caches. | One current Account/tenant, no admin bypass or demo team management; last OWNER/capacity/replay protected; provider saga AUTH-18. | AUTH-18, AUTH-CERT |
| account.team.operator | AUTH-17 explicit migration and trusted interactive capacity confirmation; no HTTP approval endpoint, unique confirmed entitlement reference and mandatory audit; no CU credit or reset. | Only trusted operator/verified AUTH-18 provider handoff may apply a pending OWNER intent; never browser payment claims. | AUTH-18, AUTH-20 |
| admin.account.lifecycle | ARP-04 named person ADMIN session, fresh MFA <=5min, Origin/CSRF. Suspend/restore retain ARP-03 guards. edit_policy prepares an immutable revision without runtime effect. issue_access creates a new finite access_period linked to an explicitly approved root sponsor with finite budgets, immutable profile/funding snapshot and explicit expiring promotional CU. Locked Account/Identity/profile/access/source CAS, MULTI acknowledgment, transactional audit and idempotent receipt; target sessions/challenges invalidated. No legacy scope/trial/lot rewrite, hold release or parent expansion. Activation requires explicit schema0040 and compatible current/rollback API evidence. | Preserve Account/tenant/history and financial holds; prevent privilege escalation, silent recovery and unfunded access renewal. | AUTH-08 |
| admin.key | AUTH-03 shared request context with AUTH-07 migration: named admin session (auth_session) requires platform_role=admin AND mfa_verified_at (403 admin_role_required/mfa_required otherwise); ADMIN API-key stays as programmatic channel until AUTH-10; missing/invalid credential 401, unavailable authority 503. | Named platform-admin permission + fresh MFA + scoped action + mandatory audit where sensitive. | AUTH-03, AUTH-05, AUTH-07, AUTH-20 |
| admin.resources | ADMIN-RESOURCES: named durable ADMIN auth_session, current platform.resources.manage; MFA, mutation freshness <=5min, exact Origin/CSRF. Account CAS, finite commercial budgets, explicit unlimited concurrency only for INTERNAL root Account after0039, preserved spent/reserved, promotional-only credit, immutable idempotency receipt and mandatory named audit in one transaction. Verified email only, explicit MULTI Account selection; no API key/legacy admin/campaign bypass. PA-13: separate explicit risk-accepted closure of archived uncertain computation holds, worker/reservation CAS, additive source-aware settlement and immutable decision; neither stop evidence nor historical postings are rewritten. | Named MFA administrator controls own or verified-email Account numeric ceilings and own grants; parent expansion explicit, no status/lifetime/feature/financial-lock bypass. PA-13 permits per-reservation release of unspent CU or spending the reserved CU only after named fresh-MFA administrator explicitly accepts execution/cost uncertainty and supplies a reason; late work remains fenced and wallet locks/expiry stay authoritative. | AUTH-CERT |
| admin.resources.diagnostics | ARP-02 named personal ADMIN auth_session/MFA with Origin/CSRF. Bounded inactive Identity/membership/Account diagnostics in an independent READ ONLY REPEATABLE READ snapshot; only allowlisted status/lifetime/policy/wallet facts. No admission, trial, lifecycle or resource mutation. | Preserve snapshot authorization/PII minimization and distinguish Account/login, resource lifetime and wallet/quota observations; later access issuance requires separately guarded commands. | AUTH-08 |
| api.key | AUTH-10 protected durable PostgreSQL verifier; current Identity/Account/membership and can_use_api; explicit programmatic operation/scope ceiling. ENV only dev compatibility, never csk_ fallback. Full scientific object admission and atomic budgets remain AUTH-11/12. AUTH-11 also enforces current operation workload and kernel inputs on all scientific alternatives. | Valid account-bound API credential + scopes + can_use_api + object/stage/atomic budgets. | AUTH-12 |
| api.model_key | AUTH-11 operation-aware baseline/tune/custom admission over AUTH-10 durable key, scope and current Account; kernel fence checks actual inputs. Deprecated can_train_models adapter applies only to unbound dev compatibility. | Operation/model-aware split baseline/tune/custom, API/account scopes, atomic compute reservation. | AUTH-12, AUTH-13 |
| auth.api_keys | AUTH-10 personal self/current Account only; named session + Origin/CSRF mutations; fresh authentication for issue/rotate; hash-only durable keys, immutable history, CAS rotation/revoke and mandatory outbox atomic. Keys cannot manage keys. Interactive trusted CLI for existing service membership. | Preserve stable subject/account across rotation and terminal revoke across lifecycle changes. No scope/admin delegation beyond reviewed programmatic operations. | AUTH-11, AUTH-12, AUTH-17, AUTH-20 |
| auth.entry | AUTH-04 explicit HTTPS cookie entry: CSRF issuance or password proof + account membership. Signed host-only CSRF, rate/hash bounds, no password-only ADMIN session; safe 422/no-store. AUTH-05 named ADMIN password proof yields enrollment/login challenge only; no full session before MFA. AUTH-08 selects only active, unexpired Accounts and rechecks half-open Account expiry in session/MFA verification. ARP-06: only after live password proof and active person Identity, existing denied entry gets bounded subject-membership lifecycle categories; foreign/missing explicit UUID remains uniform, no admission/choice/session/MFA relaxation. | Preserve entry/challenge distinction; MFA AUTH-05, full proxy/UI AUTH-06, OIDC AUTH-19. No caller-supplied identity authority. | AUTH-04, AUTH-05, AUTH-06, AUTH-19 |
| auth.external | Новые OIDC/email entry endpoints (AUTH-19): OIDC Code+PKCE+state+nonce с binding по issuer+subject; email challenge с keyed-токеном и POST-consume. До proof ответы uniform, конфигурация выключена по умолчанию, при отсутствии настройки 503. ARP-06: after current verified email proof or validated OIDC issuer+subject binding, explain only own membership/Account denial categories; selection rechecks the subject-bound Account. No identity merge, trial renewal, scope/wallet disclosure or session on refusal. | Вход только через проверенную внешнюю identity: RS256 id_token/iss/aud/exp/nb/nonce, одноразовый state, mail scanner не consume (POST-only), email не auto-merge, trial создаёт личный MONO starter Account, ADMIN через OIDC требует локальный MFA-путь (403 mfa_required). Неизвестный binding -- отказ без регистрации. | AUTH-19, AUTH-20, AUTH-CERT |
| auth.mfa.entry | AUTH-05 CSRF+exact Origin; opaque purpose-bound PostgreSQL single-use challenge, 5m expiry, 5 attempts plus subject-wide limiter; current identity/credential/epoch/account membership checked; TOTP replay fence, recovery revokes all sessions; mandatory audit intent atomic. Challenge never authorizes protected API. Pending recovery login remains a recovery-only challenge; another unused code can resume a lost response; password alone cannot restart enrollment. | First-party proxy/login UX and named browser admin route rollout in AUTH-06/07; WebAuthn UV preferred future adapter; current local fallback TOTP. | AUTH-06, AUTH-07 |
| auth.mfa.session | AUTH-05 online AuthSession+CSRF+Origin; password+TOTP step-up proof scoped to exact session/action, single-use and 5m; replacement/recovery rotation consume proof atomically with mandatory audit. MFA-session password change also requires password.change proof. AUTH-08 enforces Account expiry and current entitlements; me exposes effective capabilities without role-derived upgrade. | Extend action catalogue only alongside guarded sensitive admin APIs in AUTH-07; no client MFA assertions. | AUTH-07 |
| auth.ops | AUTH-20: обязательный audit outbox получает периодическую bounded-доставку (ops sweeper, required-режим); terminal security transitions (revoked/consumed/settled/applied) capture'ятся в append-only auth_ops_ledger триггерами 0032; ops-CLI export/reconcile/quarantine/lockdown не добавляет HTTP-маршрутов. | Mandatory fault не оставляет неучтённое изменение: intent в outbox в одной транзакции с мутацией, доставка идемпотентна (audit_id fence), refusal memory-sink 503. Restore из backup не воскрешает revoked credential/consumed admission/settled reservation: marks файл вне pgdata + reconcile re-apply (over-charge невозможен, under-charge в отчёте). Safe rollback -- env CISSTAT_AUTH_LOCKDOWN закрывает 4 входа (503 auth_lockdown), не трогая сессии/ключи/internal-guards; quarantine закрывает сессии и кампании до reconciliation. DDL-отката нет. | AUTH-20, AUTH-25, AUTH-CERT |
| auth.ops_delivery | Trusted required-mode internal ops worker: mandatory audit publication/retention and optional first-trial admin SMTP notice from committed queue snapshots. No public invocation or login proof in notification. | Bounded SQL claims, lease/fenced acknowledgement and retry; configured single admin recipient; SMTP outside enrollment and claim transactions, no secret/error-text logging; failures preserve committed user access and audit processing. | AUTH-20 |
| auth.personal_trial | Verified-email consume atomically provisions finite MONO starter trial, immutable one-time receipt and audited AUTH12/21 wallet/scopes. Dataset publication claims an analysis in the same durable transaction. | Mailbox proof only; no browser amount/actor claims; bounded locked sponsor pool, no refills or expiry extension; current membership, caps, source-aware wallet and aggregate budgets win. | AUTH-19, AUTH-12, AUTH-21 |
| auth.session | AUTH-04 opaque PostgreSQL session, online expiry/credential/subject/epoch/membership checks; self-only session/password commands; CSRF on mutation; audit intent atomic with state. AUTH-05 sessions require current MFA factor for ADMIN; MFA evidence only from confirmed local TOTP. AUTH-06 safe generated me DTO; optional account selection after password proof, no session for account choices. AUTH-08 enforces Account expiry and current entitlements; me exposes effective capabilities without role-derived upgrade. | Effective Account entitlements/ownership, common proxy and named admin rollout remain AUTH-06/07/08/09/11/20. | AUTH-04, AUTH-05, AUTH-06, AUTH-08, AUTH-09, AUTH-20 |
| auth.storage | AUTH-02/04/05 PostgreSQL authority and audit outbox. AUTH-08 operator-only Account/membership lifecycle serializes Account CAS, scoped terminal session/challenge invalidation and mandatory audit intent; no new schema or public seat/plan assignment. No memory auth fallback. AUTH-09 trusted single-run migration locks Account→run→session, requires expected source/version/evidence and common PostgreSQL relations; immutable receipt and existing audit outbox commit together. | Only trusted coordinator may call; verify role/MFA/membership/account and transactional audit before mutations. No public tenant/plan assignment or memory fallback. | AUTH-03, AUTH-08, AUTH-10, AUTH-20 |
| billing.authority | AUTH-12 trusted PostgreSQL coordinator: current Identity/Account/caps, hierarchical budget locks, idempotency, balanced append-only postings and atomic job/audit outbox. No public financial writer, HTTP metering/queue worker adapters or commercial CU launch claimed. Explicit0025; no automatic paid credit. | Authoritative atomic resource admission and terminal ledger transitions; integrate current object gate and real execution through AUTH-13, calibrated CU AUTH-14, source-aware wallet AUTH-21. | AUTH-13, AUTH-14, AUTH-20, AUTH-21 |
| billing.owner | AUTH-18 personal current OWNER; immutable quote, cookie/Origin/CSRF; quote confirmation has recent login/MFA. No browser payment proof. | Confirmed provider entitlement; bounded durable outbox; source-aware wallet follows AUTH-21. | AUTH-21, AUTH-CERT |
| billing.provider | AUTH-18 untrusted callback wake-up only; bounded known-order enqueue, no cookie authority. Authenticated fixed-origin YooKassa GET validates exact shop/test/amount/currency/metadata before atomic seats/audit. | No unpaid seats under spoof/replay/order/outage. Live checkout disabled pending approved launch. | AUTH-CERT |
| billing.refund | AUTH-23 refund/dispute workflow: OWNER full refund of a credited whole unused purchased lot (windowed, unique per order, saga with lease/fence/backoff and independent GET-confirmed proof); unknown provider outcomes keep the refund_pending hold; trusted dispute opening locks the wallet, holds the remaining available and records spent exposure in auth_disputes; resolution is single and audited (lost extinguishes held CU, won unlocks them back). | Spend/refund race stays exclusive (reserved/spent/held lots cannot be refunded or disputed-hidden); an unknown result never unlocks the hold; a spent chargeback becomes recorded exposure, never a negative available balance; recovery after a lost dispute is an explicit audited wallet procedure (AUTH-24/25). | AUTH-23, AUTH-24, AUTH-25, AUTH-CERT |
| billing.topup | AUTH-22 top-up checkout: operator-provisioned immutable package catalog, server-side quote snapshot (no client price/units), durable order saga with provider GET-confirmed proof, bounded untrusted inbox wake-up on the existing webhook, atomic order transition + purchased lot + mandatory audit in one transaction. | Only a confirmed server payment credits CU: duplicate events, browser return, callback spoof, currency/amount tamper and out-of-order events cannot credit or uncredit a top-up; paid_review keeps captured money visible for the audited operator resolution; AUTH-23 refunds move held CU only after a provider-confirmed refund proof. | AUTH-22, AUTH-23, AUTH-24, AUTH-25, AUTH-CERT |
| billing.wallet | AUTH-24 wallet READ surface: an active member of the current personal identity reads a usage projection of the AUTH-21 wallet (totals, reserved, next expiry, server-computed can_purchase_cu/can_spend_cu and lifecycle reasons); the OWNER additionally receives the per-source breakdown and the locked_reason; the ledger endpoint is OWNER-only and carries the bounded financial journal with money documents. | Financial privacy: money, per-source breakdown and history never reach MEMBER; the ledger never answers to non-owners; read over an expired subscription preserves the balance and reports spending_blocked_reason instead of pretending a spendable state; admission to spending stays with the AUTH-12 coordinator. | AUTH-24, AUTH-25, AUTH-CERT |
| browser.internal | AUTH-11 common scientific/research guard in required/scoped profile; current named Account/object admission, safe preparse refusal, existing CSRF; surrogate only dev compatibility. Service metadata remain object/history protected; actual scientific operations use the functional registry and engine fences. | Unified authenticated context, object/stage/capability/grant checks; CSRF mutations; same direct-API policy. | AUTH-03, AUTH-06, AUTH-12 |
| browser.session | AUTH-11 common scientific/research guard in required/scoped profile; current named Account/object admission, safe preparse refusal, existing CSRF; surrogate only dev compatibility. Service metadata remain object/history protected; actual scientific operations use the functional registry and engine fences. | AuthSession отдельно от research pointer; account object policy + stage/grant/budget на каждом входе. | AUTH-03, AUTH-04, AUTH-06, AUTH-09, AUTH-12 |
| compute.calibrated | AUTH-14 protected PELT/sync/stateless/async tuning use fixed-point attempted-fit quotes, supervised progress before fit, saved tariff, atomic result/settle and current-authority cache/replay. A configured profile must match measured host/dependencies/kernels/domain; no configured profile explicitly preserves unpriced AUTH-13. Independent Linux wall/group-RSS supervisor and PostgreSQL global running+uncertain capacity. Shipped measurements are LOCAL reference only; VM calibration is not claimed. | Measure and explicitly install representative VM profile before calibrated admission; preserve bounds/replay/holds and complete operational, Demo/wallet and certification tasks separately. | AUTH-15, AUTH-16, AUTH-20, AUTH-21, AUTH-CERT |
| cors.transport | AUTH-06 exact explicit HTTPS origins; no wildcard preview or implicit localhost credentials. CORS is not AuthN. | Scientific direct API authority rollout remains AUTH-11. | AUTH-11 |
| demo.admin | AUTH-15 named ADMIN with current role, session MFA <=5m on mutations, CSRF/Origin, policy CAS, atomic mandatory outbox. Hash-only shared credential, no visitor identity shared. AUTH-16 bounded code batches, hash-only storage, finite requests/upload/retention policy. | Current ADMIN/fresh MFA, CAS, mandatory audit; bounded policy and batch issuance. | AUTH-CERT |
| demo.entry | AUTH-15 shared campaign credential issues private Identity/MONO Account/grant/AuthSession; hash-only preissued resume cookie, immutable expiry, source/global hash throttle, current campaign checks. AUTH-16 atomic code redemption, persistent grant/campaign request quotas, atomic analysis admission, current publication/stream checks and bounded cleanup. | Private grants, hard expiry and quotas; cleanup retains audit/ledger and held/uncertain work, physical GC only quiesced. | AUTH-CERT |
| document.object | Existing document object/scopes/lifecycle policy consumes AUTH-03 shared context; legacy session surrogate only outside scoped mode. Account ownership bridge remains AUTH-09. AUTH-09 common run gate enforces Account/tenant before role/dev compatibility; original author remains provenance. Lazy visual freeze uses actual caller. Modeling collection/1: PNG/PDF volumes share one bounded admitted worker and current publication/CAS; PDF is restricted to new frozen Modeling reports. Strict per-volume/global coverage, hashes and passive PDF validation precede atomic ready publication. Format is part of immutable print identity. | Same unified account-aware object authority for metadata, preview, content, jobs and lifecycle; no ID-as-permission. | AUTH-03, AUTH-09, AUTH-11, AUTH-13 |
| legacy.token | Legacy shared-token entry + session_state.authenticated gate; pre-auth form отдельно отмечена в resource/effects. Не личная Account authority. | Explicit isolation/decommission or migrate to common AuthN/object/capability/budget controls; no paid/demo bypass. | AUTH-03, AUTH-11, AUTH-20 |
| logs.scoped | Manual compatibility adapter now passes the real Request into AUTH-03 coordinator; same invalid-key/ambiguity/authority semantics; scopes/SupportGrant exact-pair policy retained. | Unified AuthN without losing exact tenant/run/action pairs; admin MFA and support scope policy; secret-safe exports. | AUTH-03, AUTH-05, AUTH-07, AUTH-20 |
| ops.diagnostics | /health/ops без AuthN; безопасная проекция технического состояния. | Private ops/service или platform permission; не раскрывать конфигурацию/секреты. | AUTH-03, AUTH-20 |
| ops.document_acceptance | Explicit OS/Docker operator-only document acceptance. Clean committed tool/HEAD review and pinned image/source/evidence checks; isolated labelled temporary PostgreSQL/internal network/API client on a dedicated renderer candidate. Real ASGI AuthSession/CSRF and managed jobs/downloads; pixel OCR and hash-bound human review. No production DB, service recreate, credential forwarding or image pull/build. API-owned print schema/registry assets are checked in the immutable image before temporary PostgreSQL, with exact source hashes and executable catalog validation; missing data never becomes a fallback. | Preserve all production authority/data/IPC/hardening. Refuse unknown cleanup ownership, existing test databases, missing case/OCR/language evidence and stale review. A local transport double or automated image check is not visual acceptance or whole PGV13 certification. | AUTH-00, AUTH-13, AUTH-CERT |
| ops.pgv_overflow_recovery | Trusted host CLI only, no HTTP route. Reads selected Docker metadata/logs from exact original 98e8018 images and shared read-only IPC mount; requires one original request-correlated terminal overflow event within attempt, matching signed local joined-child proof, current service/attempt/account locks. Atomic failed projection, settlement and mandatory audit; idempotent. Preserves original proof and all other holds. Diagnostic rerenders and elapsed TTL cannot prove completion. Test-only host Chromium launcher is isolated from production deployment and makes no sandbox certification claim. | Maintain bounded incident recovery with positive physical stop evidence, no blanket refunds or exposed credentials. | AUTH-13 |
| ops.renderer_release | OS/Docker operator CLI only: clean committed HEAD fence, matching image ID/revision/tree/inside-image markers, explicit new-image A/B and native candidate/recreate, private IPC layouts. Capture/check do not recreate services; apply/rollback require quiesced publishers, pinned baseline and record partial operations without DB or volume reset. Native Docker acceptance remains operator work. | No HTTP/user authority granted. Preserve renderer hardening, prior IPC topology/images and durable AUTH-13/identity/financial state across service changes. Never reuse old-image sandbox evidence for a new image or treat up as readiness. PA-12: read-only operation-schema preflight; after publisher stop, apply the reviewed missing 0042/0043 through the pinned new API image and verify ready before service recreation. Partial/corrupt schemas refuse; rollback performs no DDL. | AUTH-00, AUTH-13, AUTH-CERT |
| profile.policy | AUTH-03 shared context subject + existing OrgProfileService policy.admin/mandatory audit. Named MFA policy remains AUTH-05/07. | Unified context + explicit policy admin permission/MFA; preserve tenant and mandatory transaction semantics. | AUTH-03, AUTH-05, AUTH-07, AUTH-20 |
| progress.session | AUTH-11 common scientific/research guard in required/scoped profile; current named Account/object admission, safe preparse refusal, existing CSRF; surrogate only dev compatibility. Service metadata remain object/history protected; actual scientific operations use the functional registry and engine fences. | Unified account context; сохранить object/mirror проверки, ограничить admission/observations. | AUTH-03, AUTH-09 |
| proxy.transport | AUTH-06 shared force-dynamic Node proxy: fixed TLS target, exact configured Origin/Fetch Metadata/CSRF before forwarding, generated method/path allowlist, identity/forwarded headers stripped, explicit cookie/header forwarding, no redirect/no-store. Backend remains authority. GET restore blocked. | Scientific ownership/enforcement remains AUTH-09/11; maintain reviewed allowlist. | AUTH-09, AUTH-11 |
| public.metadata | Открытые metadata/education endpoints; личная AuthN не заявлена. | Явный public allowlist; безопасная проекция, лимит ответа и throttle для compute. | AUTH-01, AUTH-11 |
| renderer.ipc | Opt-in HTTP over filesystem Unix socket. Dedicated external volume: renderer RW10001:10001, dir0750/socket0660, API RO+GID10001. No renderer HTTP credentials; mount/UID/GID are service admission, not end-user authority. Fixed targets, bounded IO/deadline/cancel, lifetime flock/stale checks; native VM acceptance remains required. | Only approved API/renderer mounts; API retains ownership/grant/revoke/job/CAS/publication authority. No cookies/platform secrets forwarded. AUTH-13 remote_unknown is not changed into proof of remote stop. | AUTH-03, AUTH-11, AUTH-13, AUTH-14 |
| renderer.service | Four unchanged HTTP routes. TCP compatibility remains unauthenticated; selected UDS deployment binds only filesystem socket, network:none/no ports. IPC admission and hardening are reviewed under renderer.ipc; API remains job/publication authority. PGV overflow: terminal 413 completion is emitted only after awaited render cleanup; binds exact request ID and raw payload SHA256. No completion on timeout, disconnect or generic failure. Frozen Recharts SVG is embedded at recorded finite positive root width/height; XML/viewBox/scientific paths remain unchanged, no fit scaling. Existing light chart-variable map is supplied on the SVG embedding element. Numeric native checks cover the observed926x354 percentage-style viewport and real oversize refusals. SVIS-10: explicit frozen presenter/wire v2 uses common fixed-size source presenters and exact section specs; immutable v1 passthrough retained. Platform notice consumes measured page space including P01/P02. No new renderer/API route or execution/settlement authority. Shared Recharts is a pinned runtime dependency. SVIS-11: only new science_sheet/1 snapshots default to A4 portrait and carry validated frozen human-caption facts; explicit legacy geometries/frames retained. V01 full-size wire2 may use measured, bounded page sets with exact revision/source binding. New frame binds fixed light source colors, repeats notice/headers/scales and refuses indivisible overflow. Existing documentation POST defaults and time-series optional coverage metadata change; no new HTTP paths, methods, admission or settlement authority. | Private service boundary + authenticated authorized caller/operation context; revoke/budget before job start and output. | AUTH-03, AUTH-11, AUTH-13, AUTH-14 |
| run.object | AUTH-03 shared context subject projection + existing authorize_run_access owner/tenant/unresolved continuity; incompatible credentials/research owner rejected before object gate. Legacy ADMIN object bypass remains AUTH-09. AUTH-09: explicit Account/tenant boundary before ADMIN/dev/creator cookie; owner_subject provenance. Named legacy write requires migration. PA-07: explicit typed durable workspaces; run-locked save/restore/delete, immutable tombstone and stale-pointer/worker publication fences. OWNER or author deletion; no source/ledger purge or quota refund. | Authenticated account context + current tenant/object permission; uniform 404; controlled legacy migration. | AUTH-03, AUTH-09, AUTH-11 |
| scientific.operation | AUTH-11 protected required/scoped: named browser session or durable scoped programmatic key, current Account/membership, existing run/session object policy before commercial decision. ScientificRoute before body parsing; router dependency normalizes actual workload; request execution fence rechecks kernel inputs. Baseline allowlist/bounds, actual saved model provenance on scientific result reads, no role-derived plan upgrade. Legacy dev compatibility is not production authority. Global legacy rules PATCH and train placeholder refuse protected execution. PA05 raw restore explicitly invokes the shared enforce_dataframe on the newly parsed original frame before supersede/session/save/cookie/event writes; no new claim, quota rule, API path, entitlement or admission bypass. | Preserve one identity/object/functional policy path; AUTH-14 PELT/tuning use bounded metering/atomic reservations when protected; extend operational acceptance and other priced operations separately. Service progress/DOCLOG retain existing metadata semantics. | AUTH-12, AUTH-13, AUTH-20 |
| storage.internal | Internal file/object/DB operation; content hash/path/registry checks are not user authentication. | Reach only via authorized object service; trusted roots/keys, no direct filesystem mount or public object ACL. | AUTH-09, AUTH-11, AUTH-13, AUTH-20 |
| task.alias | Four UI application hrefs; causes has live backend data, other task views do not imply ready compute. | Canonical application-stage gate including aliases; scientific EDA Granger/DOCLOG monitoring are distinct. | AUTH-01, AUTH-11 |
| ui.admin | AUTH-07: common admin UI in both shells (/admin, /admin/progress, /admin/logs; AdminGate + session-based dashboards, no browser API-key); named session checked via /api/v1/auth/me, final role/MFA enforcement server-side. PA-08 adds /admin/research in both shells behind AdminGate, with the same account/tenant-scoped personal reader, shared resource clocks and PA-07 research actions; /account stays the existing account/team manager for ADMIN. Six navigation cards use a desktop 2x3 grid. PA-09 keeps the research list mounted across same-context overview refresh and equivalent auth/me objects; context-key changes still unmount it. Pending deletion and its outcome survive focus revalidation. DELETE failures remain in the visible confirmation; uncertain results block replay until the existing read-only reconciliation. PA-10 retains the explicit run_id deletion receipt until manual dismissal: DELETE acceptance and fresh list confirmation are distinct. Failed/stale list refresh stays visible with read-only retry; an accepted DELETE cannot be repeated from that dialog. Pagination identifies the number of displayed rows, not a deletion limit. Server worker/ownership guards remain unchanged. | Named ADMIN+MFA and common admin UI in both shells; OWNER/analyst cannot elevate by URL. | AUTH-05, AUTH-06, AUTH-07 |
| ui.login | AUTH-06 shared personal login/MFA/recovery and safe generated me DTO; no token URL/storage, exact local return_to, top-level login for framed context. API authority mandatory. | Named admin pages and account lifecycle remain AUTH-07/08. | AUTH-07, AUTH-08 |
| ui.page | Page component/navigation/redirect, no common personal AuthN gate; UI is not an authority. | UI handles auth/denial/account switch; backend independently enforces operation policy. | AUTH-01, AUTH-06, AUTH-11 |
| worker.authority | AUTH-13/14 protected workers use durable service credentials, current delegated authority, finite subprocess/lease/deadline, fences, transactional projection/settle/audit and positive-stop reconciliation. Optional measured CU quote is pinned at admission; unknown outcomes retain holds. No monetary wallet/automatic commercial launch. PGV overflow: only the owned print target, joined child and matching terminal renderer rejection can settle failed and release a hold; signed completion survives restart. Unacknowledged remote results remain uncertain. | Service credential/context where remote; recheck account/grant/revoke/reservation/deadline, fence settle/publication. | AUTH-03, AUTH-12, AUTH-13, AUTH-16, AUTH-20 |

## api

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| api:DELETE:/v1/admin/resources/accounts/{account_id}/operations/{worker_id} | apps.api.routers.admin_resources:remove_operation / service:platform | admin.resources / Account-bound computation removal and immutable receipt; unproven holds retained | apps/api/routers/admin_resources.py:128 |
| api:DELETE:/v1/progress/runs/{run_id} | apps.api.routers.progress:delete_research_run / service:platform | scientific.operation / account-owned research/workspace/tombstone | apps/api/routers/progress.py:2658 |
| api:GET:/health | apps.api.main:health / service:platform | public.metadata / request metadata | apps/api/main.py:301 |
| api:GET:/health/ops | apps.api.main:health_ops / service:platform | ops.diagnostics / safe ops projection | apps/api/main.py:306 |
| api:GET:/v1/accounts | apps.api.routers.accounts:list_accounts / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/routers/accounts.py:41 |
| api:GET:/v1/accounts/{account_id} | apps.api.routers.accounts:account / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/routers/accounts.py:46 |
| api:GET:/v1/admin/demo-campaigns | apps.api.routers.demo:campaigns / service:platform | demo.admin / campaign policy | apps/api/routers/demo.py:153 |
| api:GET:/v1/admin/demo-campaigns/{campaign_id}/usage | apps.api.routers.demo:usage / service:platform | demo.admin / campaign policy | apps/api/routers/demo.py:242 |
| api:GET:/v1/admin/resources/accounts/{account_id} | apps.api.routers.admin_resources:show / service:platform | admin.resources / Account resource policy/budgets/credit | apps/api/routers/admin_resources.py:60 |
| api:GET:/v1/admin/resources/accounts/{account_id}/operations/{worker_id} | apps.api.routers.admin_resources:read_operation / service:platform | admin.resources / Account-bound computation removal and immutable receipt; unproven holds retained | apps/api/routers/admin_resources.py:122 |
| api:GET:/v1/api-keys | apps.api.routers.api_keys:list_api_keys / service:platform | auth.api_keys / own API keys in current session Account | apps/api/routers/api_keys.py:33 |
| api:GET:/v1/auth/csrf | apps.api.routers.authentication:csrf / service:platform | auth.entry / self authentication session | apps/api/routers/authentication.py:136 |
| api:GET:/v1/auth/demo/limits | apps.api.routers.demo:limits / service:platform | demo.entry / private demo grant | apps/api/routers/demo.py:269 |
| api:GET:/v1/auth/demo/me | apps.api.routers.demo:demo_me / service:platform | demo.entry / private demo grant | apps/api/routers/demo.py:137 |
| api:GET:/v1/auth/me | apps.api.routers.authentication:me / service:platform | auth.session / self authentication session | apps/api/routers/authentication.py:207 |
| api:GET:/v1/auth/personal-demo | apps.api.routers.authentication:personal_demo_info / service:platform | public.metadata / finite personal trial availability | apps/api/routers/authentication.py:158 |
| api:GET:/v1/auth/sessions | apps.api.routers.authentication:sessions / service:platform | auth.session / self authentication session | apps/api/routers/authentication.py:236 |
| api:GET:/v1/billing/{account_id}/refunds/{refund_id} | apps.api.routers.billing:refund_show / service:platform | billing.refund / refund order saga / trusted dispute records | apps/api/routers/billing.py:91 |
| api:GET:/v1/billing/{account_id}/subscription | apps.api.routers.billing:subscription / service:platform | billing.owner / subscription seat quote/order/provider inbox | apps/api/routers/billing.py:46 |
| api:GET:/v1/billing/{account_id}/topups | apps.api.routers.billing:topups / service:platform | billing.topup / top-up package catalog / immutable quote / durable order saga | apps/api/routers/billing.py:65 |
| api:GET:/v1/billing/{account_id}/wallet | apps.api.routers.billing:wallet_show / service:platform | billing.wallet / wallet usage projection (member-safe) | apps/api/routers/billing.py:98 |
| api:GET:/v1/billing/{account_id}/wallet/ledger | apps.api.routers.billing:wallet_ledger / service:platform | billing.wallet / OWNER financial journal (bounded ledger projection) | apps/api/routers/billing.py:107 |
| api:GET:/v1/documentation/documents/{document_id}/revisions | apps.api.routers.documentation:list_document_revisions / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:567 |
| api:GET:/v1/documentation/jobs/{job_id} | apps.api.routers.documentation:get_job / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:774 |
| api:GET:/v1/documentation/org-profiles | apps.api.routers.doc_profiles:list_org_profiles / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/doc_profiles.py:60 |
| api:GET:/v1/documentation/renditions/{rendition_id}/content | apps.api.routers.documentation:get_rendition_content / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:806 |
| api:GET:/v1/documentation/renditions/{rendition_id}/validations | apps.api.routers.doc_profiles:list_rendition_validations / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/doc_profiles.py:180 |
| api:GET:/v1/documentation/revisions/{revision_id} | apps.api.routers.documentation:get_revision / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:589 |
| api:GET:/v1/documentation/revisions/{revision_id}/diff | apps.api.routers.documentation:revision_diff / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1102 |
| api:GET:/v1/documentation/revisions/{revision_id}/lifecycle | apps.api.routers.documentation:revision_lifecycle / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1083 |
| api:GET:/v1/documentation/revisions/{revision_id}/preview | apps.api.routers.documentation:get_revision_preview / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:612 |
| api:GET:/v1/documentation/runs/{run_id}/documents | apps.api.routers.documentation:list_documents / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:419 |
| api:GET:/v1/documentation/runs/{run_id}/monitoring/actuals | apps.api.routers.monitoring:list_actuals / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/monitoring.py:145 |
| api:GET:/v1/documentation/runs/{run_id}/monitoring/comparisons | apps.api.routers.monitoring:list_comparisons / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/monitoring.py:210 |
| api:GET:/v1/documentation/runs/{run_id}/monitoring/comparisons/{comparison_id} | apps.api.routers.monitoring:get_comparison / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/monitoring.py:224 |
| api:GET:/v1/documentation/runs/{run_id}/monitoring/comparisons/{comparison_id}/decisions | apps.api.routers.monitoring:list_decisions / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/monitoring.py:273 |
| api:GET:/v1/documentation/runs/{run_id}/passport-sources | apps.api.routers.documentation:list_passport_sources_route / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1428 |
| api:GET:/v1/documentation/runs/{run_id}/print-documents | apps.api.routers.documentation:list_print_documents_route / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1206 |
| api:GET:/v1/documentation/runs/{run_id}/visual-sources | apps.api.routers.documentation:list_visual_sources_route / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1249 |
| api:GET:/v1/internal/rules/load/{template_id} | apps.api.routers.internal:load_rules_template / scientific:validation | scientific.operation / server rule template / module-global override (not Account scoped) | apps/api/routers/internal.py:114 |
| api:GET:/v1/internal/rules/templates | apps.api.routers.internal:get_rules_templates / scientific:validation | scientific.operation / server rule template / module-global override (not Account scoped) | apps/api/routers/internal.py:109 |
| api:GET:/v1/knowledge/articles | apps.api.knowledge.router:get_articles / service:education | public.metadata / public knowledge registry | apps/api/knowledge/router.py:143 |
| api:GET:/v1/knowledge/glossary | apps.api.knowledge.router:get_glossary / service:education | public.metadata / public knowledge registry | apps/api/knowledge/router.py:203 |
| api:GET:/v1/logs/access | apps.api.routers.logs:get_log_access / service:observability | logs.scoped / audit/telemetry/delivery/support grant | apps/api/routers/logs.py:148 |
| api:GET:/v1/logs/audit | apps.api.routers.logs:get_audit_logs / service:observability | logs.scoped / audit/telemetry/delivery/support grant | apps/api/routers/logs.py:234 |
| api:GET:/v1/logs/delivery | apps.api.routers.logs:get_delivery_logs / service:observability | logs.scoped / audit/telemetry/delivery/support grant | apps/api/routers/logs.py:276 |
| api:GET:/v1/logs/grants | apps.api.routers.logs:list_grants / service:observability | logs.scoped / audit/telemetry/delivery/support grant | apps/api/routers/logs.py:420 |
| api:GET:/v1/logs/telemetry | apps.api.routers.logs:get_telemetry_logs / service:observability | logs.scoped / audit/telemetry/delivery/support grant | apps/api/routers/logs.py:192 |
| api:GET:/v1/personal-account/overview | apps.api.routers.personal_account:personal_overview / service:platform | account.personal.read / own Account projection: context, access origin, state/reasons, session clocks, effective capabilities, resources and diagnostics allowlist (personal_account.overview/1) | apps/api/routers/personal_account.py:44 |
| api:GET:/v1/personal-account/runs | apps.api.routers.personal_account:personal_runs / service:platform | account.personal.read / own Account/tenant research runs list with per-action availability and bounded keyset paging (personal_account.runs/1) | apps/api/routers/personal_account.py:54 |
| api:GET:/v1/progress/admin/case-bank/candidates | apps.api.routers.progress:get_case_bank_candidates / service:observability | admin.key / admin cross-run projection | apps/api/routers/progress.py:2579 |
| api:GET:/v1/progress/admin/overview | apps.api.routers.progress:get_admin_overview / service:observability | admin.key / admin cross-run projection | apps/api/routers/progress.py:2531 |
| api:GET:/v1/progress/runs/{run_id} | apps.api.routers.progress:get_run_detail / service:platform | scientific.operation / run/checkpoint/delivery/report | apps/api/routers/progress.py:1284 |
| api:GET:/v1/progress/runs/{run_id}/delivery | apps.api.routers.progress:list_run_delivery / service:platform | scientific.operation / run/checkpoint/delivery/report | apps/api/routers/progress.py:1814 |
| api:GET:/v1/progress/runs/{run_id}/delivery/{operation_id} | apps.api.routers.progress:get_operation_delivery / service:platform | scientific.operation / run/checkpoint/delivery/report | apps/api/routers/progress.py:1851 |
| api:GET:/v1/progress/runs/{run_id}/mentor/next-step | apps.api.routers.progress:get_mentor_next_step / service:platform | scientific.operation / run/checkpoint/delivery/report | apps/api/routers/progress.py:2194 |
| api:GET:/v1/progress/runs/{run_id}/report | apps.api.routers.progress:get_run_report / service:platform | scientific.operation / run/checkpoint/delivery/report | apps/api/routers/progress.py:2295 |
| api:GET:/v1/progress/runs/{run_id}/restore | apps.api.routers.progress:restore_run / service:platform | scientific.operation / run/checkpoint/delivery/report | apps/api/routers/progress.py:1509 |
| api:GET:/v1/progress/trace | apps.api.routers.progress:get_progress_trace / service:platform | scientific.operation / session-bound trace/observation | apps/api/routers/progress.py:392 |
| api:GET:/v1/public/rules/load/{template_id} | apps.api.routers.public:load_rules_template / scientific:validation | scientific.operation / server rule template / module-global override (not Account scoped) | apps/api/routers/public.py:106 |
| api:GET:/v1/public/rules/templates | apps.api.routers.public:get_rules_templates / scientific:validation | scientific.operation / server rule template / module-global override (not Account scoped) | apps/api/routers/public.py:100 |
| api:GET:/v1/session/current | apps.api.routers.session:get_current_session / service:platform | scientific.operation / research session and dataset | apps/api/routers/session.py:602 |
| api:GET:/v1/session/dataset | apps.api.routers.session:get_session_dataset / service:platform | scientific.operation / research session and dataset | apps/api/routers/session.py:679 |
| api:GET:/v1/session/dataset/consistency-profile | apps.api.routers.session:get_dataset_consistency_profile / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:5000 |
| api:GET:/v1/session/dataset/decomposition | apps.api.routers.session:get_dataset_decomposition / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:1878 |
| api:GET:/v1/session/dataset/decomposition-series | apps.api.routers.session:get_dataset_decomposition_series / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:1918 |
| api:GET:/v1/session/dataset/derived-columns | apps.api.routers.session:get_dataset_derived_columns / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:782 |
| api:GET:/v1/session/dataset/distribution | apps.api.routers.session:get_dataset_distribution / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:1606 |
| api:GET:/v1/session/dataset/eda-correlation | apps.api.routers.session:get_dataset_eda_correlation / scientific:eda | scientific.operation / research session and dataset | apps/api/routers/session.py:977 |
| api:GET:/v1/session/dataset/eda-distribution | apps.api.routers.session:get_dataset_eda_distribution / scientific:eda | scientific.operation / research session and dataset | apps/api/routers/session.py:1130 |
| api:GET:/v1/session/dataset/eda-feature-selection | apps.api.routers.session:get_dataset_eda_feature_selection / scientific:eda | scientific.operation / research session and dataset | apps/api/routers/session.py:1216 |
| api:GET:/v1/session/dataset/eda-ih | apps.api.routers.session:get_dataset_eda_ih / scientific:eda | scientific.operation / research session and dataset | apps/api/routers/session.py:1010 |
| api:GET:/v1/session/dataset/eda-model-matrix | apps.api.routers.session:get_dataset_eda_model_matrix / scientific:eda | scientific.operation / research session and dataset | apps/api/routers/session.py:1294 |
| api:GET:/v1/session/dataset/eda-seasonality | apps.api.routers.session:get_dataset_eda_seasonality / scientific:eda | scientific.operation / research session and dataset | apps/api/routers/session.py:1052 |
| api:GET:/v1/session/dataset/eda-stationarity | apps.api.routers.session:get_dataset_eda_stationarity / scientific:eda | scientific.operation / research session and dataset | apps/api/routers/session.py:1091 |
| api:GET:/v1/session/dataset/eda-structural-breaks | apps.api.routers.session:get_dataset_eda_structural_breaks / scientific:eda | scientific.operation / research session and dataset | apps/api/routers/session.py:1169 |
| api:GET:/v1/session/dataset/eda-validation-strategy | apps.api.routers.session:get_dataset_eda_validation_strategy / scientific:eda | scientific.operation / research session and dataset | apps/api/routers/session.py:1248 |
| api:GET:/v1/session/dataset/format-profile | apps.api.routers.session:get_dataset_format_profile / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:2290 |
| api:GET:/v1/session/dataset/inclusion-profile | apps.api.routers.session:get_dataset_inclusion_profile / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:3565 |
| api:GET:/v1/session/dataset/missing-correlation | apps.api.routers.session:get_dataset_missing_correlation / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:2597 |
| api:GET:/v1/session/dataset/missing-distribution | apps.api.routers.session:get_dataset_missing_distribution / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:2617 |
| api:GET:/v1/session/dataset/missing-editor-rows | apps.api.routers.session:get_dataset_missing_editor_rows / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:2745 |
| api:GET:/v1/session/dataset/missing-matrix | apps.api.routers.session:get_dataset_missing_matrix / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:2574 |
| api:GET:/v1/session/dataset/missing-profile | apps.api.routers.session:get_dataset_missing_profile / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:2467 |
| api:GET:/v1/session/dataset/outlier-boxplot | apps.api.routers.session:get_dataset_outlier_boxplot / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:3522 |
| api:GET:/v1/session/dataset/outlier-density | apps.api.routers.session:get_dataset_outlier_density / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:3494 |
| api:GET:/v1/session/dataset/outlier-editor-rows | apps.api.routers.session:get_dataset_outlier_editor_rows / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:2980 |
| api:GET:/v1/session/dataset/outlier-histogram | apps.api.routers.session:get_dataset_outlier_histogram / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:3452 |
| api:GET:/v1/session/dataset/outlier-line | apps.api.routers.session:get_dataset_outlier_line / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:3399 |
| api:GET:/v1/session/dataset/outlier-profile | apps.api.routers.session:get_dataset_outlier_profile / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:3198 |
| api:GET:/v1/session/dataset/panel-balance | apps.api.routers.session:get_panel_balance / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:1334 |
| api:GET:/v1/session/dataset/passport/compare | apps.api.routers.session:compare_dataset_passports / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:6138 |
| api:GET:/v1/session/dataset/passport/status | apps.api.routers.session:get_dataset_passport_status / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:6094 |
| api:GET:/v1/session/dataset/preprocessing-check-modes | apps.api.routers.session:get_dataset_preprocessing_check_modes / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:2521 |
| api:GET:/v1/session/dataset/preprocessing/decomposition-profile | apps.api.routers.session:get_dataset_preprocessing_decomposition_profile / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4079 |
| api:GET:/v1/session/dataset/preprocessing/feature-generation-profile | apps.api.routers.session:get_dataset_preprocessing_feature_generation_profile / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4682 |
| api:GET:/v1/session/dataset/preprocessing/regularity-intervals | apps.api.routers.session:get_dataset_preprocessing_regularity_intervals / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:3967 |
| api:GET:/v1/session/dataset/preprocessing/regularity-profile | apps.api.routers.session:get_dataset_preprocessing_regularity_profile / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:3925 |
| api:GET:/v1/session/dataset/preprocessing/regularity-timeline | apps.api.routers.session:get_dataset_preprocessing_regularity_timeline / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:3994 |
| api:GET:/v1/session/dataset/preprocessing/scaling-profile | apps.api.routers.session:get_dataset_preprocessing_scaling_profile / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4807 |
| api:GET:/v1/session/dataset/preprocessing/smoothing-profile | apps.api.routers.session:get_dataset_preprocessing_smoothing_profile / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4322 |
| api:GET:/v1/session/dataset/preprocessing/spectral-profile | apps.api.routers.session:get_dataset_preprocessing_spectral_profile / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4580 |
| api:GET:/v1/session/dataset/preprocessing/stationarity-profile | apps.api.routers.session:get_dataset_preprocessing_stationarity_profile / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4459 |
| api:GET:/v1/session/dataset/preprocessing/variance-profile | apps.api.routers.session:get_dataset_preprocessing_variance_profile / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4203 |
| api:GET:/v1/session/dataset/range-profile | apps.api.routers.session:get_dataset_range_profile / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:2380 |
| api:GET:/v1/session/dataset/referential-profile | apps.api.routers.session:get_dataset_referential_profile / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:3652 |
| api:GET:/v1/session/dataset/regularity-profile | apps.api.routers.session:get_dataset_regularity_profile / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:3839 |
| api:GET:/v1/session/dataset/rows | apps.api.routers.session:get_dataset_rows / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:736 |
| api:GET:/v1/session/dataset/stats | apps.api.routers.session:get_dataset_stats / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:916 |
| api:GET:/v1/session/dataset/structure-detection | apps.api.routers.session:get_structure_detection / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:1743 |
| api:GET:/v1/session/dataset/sufficiency-profile | apps.api.routers.session:get_dataset_sufficiency_profile / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:4897 |
| api:GET:/v1/session/dataset/text-quality-profile | apps.api.routers.session:get_dataset_text_quality_profile / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:3746 |
| api:GET:/v1/session/dataset/timeseries | apps.api.routers.session:get_dataset_timeseries / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:1806 |
| api:GET:/v1/session/dataset/uniqueness-profile | apps.api.routers.session:get_dataset_uniqueness_profile / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:5091 |
| api:GET:/v1/session/dataset/validate | apps.api.routers.session:get_dataset_validate / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:2000 |
| api:GET:/v1/session/dataset/validation-check-modes | apps.api.routers.session:get_dataset_validation_check_modes / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:2239 |
| api:GET:/v1/session/dataset/validation-rules | apps.api.routers.session:get_dataset_validation_rules / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:2228 |
| api:GET:/v1/session/date-column | apps.api.routers.session:get_date_column / service:platform | scientific.operation / research session and dataset | apps/api/routers/session.py:5920 |
| api:GET:/v1/session/modeling/card | apps.api.routers.modeling_session:list_model_cards / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:3391 |
| api:GET:/v1/session/modeling/card/{card_id} | apps.api.routers.modeling_session:get_model_card / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:3414 |
| api:GET:/v1/session/modeling/context | apps.api.routers.modeling_session:get_modeling_context / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:1048 |
| api:GET:/v1/session/modeling/feature-regressors | apps.api.routers.modeling_session:get_modeling_feature_regressors / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:1128 |
| api:GET:/v1/session/modeling/forecast | apps.api.routers.forecasting_session:list_forecasts / scientific:forecasting | scientific.operation / session model/job/card/forecast | apps/api/routers/forecasting_session.py:406 |
| api:GET:/v1/session/modeling/forecast/{forecast_id} | apps.api.routers.forecasting_session:get_forecast / scientific:forecasting | scientific.operation / session model/job/card/forecast | apps/api/routers/forecasting_session.py:414 |
| api:GET:/v1/session/modeling/forecast/{forecast_id}/export.csv | apps.api.routers.forecasting_session:export_forecast_csv / scientific:forecasting | scientific.operation / session model/job/card/forecast | apps/api/routers/forecasting_session.py:473 |
| api:GET:/v1/session/modeling/forecast/{forecast_id}/export.json | apps.api.routers.forecasting_session:export_forecast_json / scientific:forecasting | scientific.operation / session model/job/card/forecast | apps/api/routers/forecasting_session.py:486 |
| api:GET:/v1/session/modeling/jobs/{job_id} | apps.api.routers.modeling_session:get_modeling_job / scientific:modeling | scientific.operation / persisted tuning job/plan (operation Literal tuning), session context | apps/api/routers/modeling_session.py:2214 |
| api:GET:/v1/session/modeling/panel/candidates | apps.api.routers.modeling_session:panel_candidates / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:3662 |
| api:GET:/v1/session/modeling/state | apps.api.routers.modeling_session:get_modeling_state / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:1210 |
| api:GET:/v1/session/target-column | apps.api.routers.session:get_target_column / service:platform | scientific.operation / research session and dataset | apps/api/routers/session.py:5767 |
| api:GET:/v1/session/tasks/causes | apps.api.routers.tasks_session:get_tasks_causes / application:causal | scientific.operation / session Model Card and fold importance | apps/api/routers/tasks_session.py:230 |
| api:PATCH:/v1/admin/demo-campaigns/{campaign_id} | apps.api.routers.demo:update / service:platform | demo.admin / campaign policy | apps/api/routers/demo.py:169 |
| api:PATCH:/v1/internal/rules/update | apps.api.routers.internal:update_rules / scientific:validation | scientific.operation / server rule template / module-global override (not Account scoped) | apps/api/routers/internal.py:168 |
| api:PATCH:/v1/public/rules/update | apps.api.routers.public:update_rules / scientific:validation | scientific.operation / server rule template / module-global override (not Account scoped) | apps/api/routers/public.py:165 |
| api:POST:/v1/accounts/invitations/accept | apps.api.routers.accounts:accept / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/routers/accounts.py:51 |
| api:POST:/v1/accounts/{account_id}/invitations | apps.api.routers.accounts:invite / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/routers/accounts.py:65 |
| api:POST:/v1/accounts/{account_id}/invitations/{invitation_id}/revoke | apps.api.routers.accounts:revoke_invite / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/routers/accounts.py:72 |
| api:POST:/v1/accounts/{account_id}/members/{subject_id}/remove | apps.api.routers.accounts:remove / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/routers/accounts.py:93 |
| api:POST:/v1/accounts/{account_id}/ownership-transfer | apps.api.routers.accounts:transfer / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/routers/accounts.py:105 |
| api:POST:/v1/accounts/{account_id}/seat-requests | apps.api.routers.accounts:request_seats / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/routers/accounts.py:112 |
| api:POST:/v1/accounts/{account_id}/seat-requests/{request_id}/cancel | apps.api.routers.accounts:cancel_seats / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/routers/accounts.py:119 |
| api:POST:/v1/accounts/{account_id}/select | apps.api.routers.accounts:select / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/routers/accounts.py:56 |
| api:POST:/v1/accounts/{account_id}/type | apps.api.routers.accounts:convert / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/routers/accounts.py:86 |
| api:POST:/v1/admin/demo-campaigns | apps.api.routers.demo:create / service:platform | demo.admin / campaign policy | apps/api/routers/demo.py:158 |
| api:POST:/v1/admin/demo-campaigns/{campaign_id}/activate | apps.api.routers.demo:activate / service:platform | demo.admin / campaign policy | apps/api/routers/demo.py:182 |
| api:POST:/v1/admin/demo-campaigns/{campaign_id}/admissions | apps.api.routers.demo:admissions / service:platform | demo.admin / campaign policy | apps/api/routers/demo.py:252 |
| api:POST:/v1/admin/demo-campaigns/{campaign_id}/pause | apps.api.routers.demo:pause / service:platform | demo.admin / campaign policy | apps/api/routers/demo.py:194 |
| api:POST:/v1/admin/demo-campaigns/{campaign_id}/resume | apps.api.routers.demo:resume_campaign / service:platform | demo.admin / campaign policy | apps/api/routers/demo.py:206 |
| api:POST:/v1/admin/demo-campaigns/{campaign_id}/revoke | apps.api.routers.demo:revoke / service:platform | demo.admin / campaign policy | apps/api/routers/demo.py:218 |
| api:POST:/v1/admin/demo-campaigns/{campaign_id}/rotate-credential | apps.api.routers.demo:rotate / service:platform | demo.admin / campaign policy | apps/api/routers/demo.py:230 |
| api:POST:/v1/admin/resources/access-context | apps.api.routers.admin_resources:access_context / service:platform | admin.resources.diagnostics / Bounded prepared/active profile and explicitly approved root funding source projection | apps/api/routers/admin_resources.py:111 |
| api:POST:/v1/admin/resources/access-preview | apps.api.routers.admin_resources:access_preview / service:platform | admin.account.lifecycle / Locked authoritative finite period transition preview; no profile, period, credit, receipt or audit mutation | apps/api/routers/admin_resources.py:96 |
| api:POST:/v1/admin/resources/accounts/{account_id}/allocations | apps.api.routers.admin_resources:allocate / service:platform | admin.resources / Account resource policy/budgets/credit | apps/api/routers/admin_resources.py:65 |
| api:POST:/v1/admin/resources/accounts/{account_id}/operations/{worker_id}/hold-decision | apps.api.routers.admin_resources:decide_hold / service:platform | admin.resources / Account-bound closure of retained worker reservation by explicit administrative risk acceptance; source-aware CU settlement and logical slot release | apps/api/routers/admin_resources.py:149 |
| api:POST:/v1/admin/resources/diagnostics | apps.api.routers.admin_resources:diagnostics / service:platform | admin.resources.diagnostics / Selected Account/Identity/membership/trial/scope status and wallet aggregates | apps/api/routers/admin_resources.py:72 |
| api:POST:/v1/admin/resources/lifecycle | apps.api.routers.admin_resources:lifecycle_command / service:platform | admin.account.lifecycle / Explicit Account status or prepared personal profile / finite funded access period, target credential invalidation, immutable receipt and mandatory named audit | apps/api/routers/admin_resources.py:80 |
| api:POST:/v1/admin/resources/lookup | apps.api.routers.admin_resources:lookup / service:platform | admin.resources / Account resource policy/budgets/credit | apps/api/routers/admin_resources.py:53 |
| api:POST:/v1/api-keys | apps.api.routers.api_keys:issue_api_key / service:platform | auth.api_keys / own API keys in current session Account | apps/api/routers/api_keys.py:39 |
| api:POST:/v1/api-keys/{key_id}/revoke | apps.api.routers.api_keys:revoke_api_key / service:platform | auth.api_keys / own API keys in current session Account | apps/api/routers/api_keys.py:53 |
| api:POST:/v1/api-keys/{key_id}/rotate | apps.api.routers.api_keys:rotate_api_key / service:platform | auth.api_keys / own API keys in current session Account | apps/api/routers/api_keys.py:46 |
| api:POST:/v1/auth/demo/enter | apps.api.routers.demo:enter / service:platform | demo.entry / private demo grant | apps/api/routers/demo.py:93 |
| api:POST:/v1/auth/demo/leave | apps.api.routers.demo:leave / service:platform | demo.entry / private demo grant | apps/api/routers/demo.py:124 |
| api:POST:/v1/auth/demo/prepare | apps.api.routers.demo:prepare / service:platform | demo.entry / private demo grant | apps/api/routers/demo.py:73 |
| api:POST:/v1/auth/demo/resume | apps.api.routers.demo:resume / service:platform | demo.entry / private demo grant | apps/api/routers/demo.py:110 |
| api:POST:/v1/auth/email/consume | apps.api.routers.authentication:email_consume / service:platform | auth.external / self authentication session | apps/api/routers/authentication.py:495 |
| api:POST:/v1/auth/email/start | apps.api.routers.authentication:email_start / service:platform | auth.external / self authentication session | apps/api/routers/authentication.py:483 |
| api:POST:/v1/auth/login | apps.api.routers.authentication:login / service:platform | auth.entry / self authentication session | apps/api/routers/authentication.py:165 |
| api:POST:/v1/auth/logout | apps.api.routers.authentication:logout / service:platform | auth.session / self authentication session | apps/api/routers/authentication.py:244 |
| api:POST:/v1/auth/mfa/enroll | apps.api.routers.authentication:mfa_enroll / service:platform | auth.mfa.entry / self MFA credential or scoped challenge | apps/api/routers/authentication.py:302 |
| api:POST:/v1/auth/mfa/replace | apps.api.routers.authentication:mfa_replace / service:platform | auth.mfa.session / self MFA credential or scoped challenge | apps/api/routers/authentication.py:347 |
| api:POST:/v1/auth/mfa/verify | apps.api.routers.authentication:mfa_verify / service:platform | auth.mfa.entry / self MFA credential or scoped challenge | apps/api/routers/authentication.py:315 |
| api:POST:/v1/auth/oidc/callback | apps.api.routers.authentication:oidc_callback / service:platform | auth.external / self authentication session | apps/api/routers/authentication.py:451 |
| api:POST:/v1/auth/oidc/start | apps.api.routers.authentication:oidc_start / service:platform | auth.external / self authentication session | apps/api/routers/authentication.py:440 |
| api:POST:/v1/auth/password | apps.api.routers.authentication:change_password / service:platform | auth.session / self authentication session | apps/api/routers/authentication.py:270 |
| api:POST:/v1/auth/recovery | apps.api.routers.authentication:recovery / service:platform | auth.mfa.entry / self MFA credential or scoped challenge | apps/api/routers/authentication.py:360 |
| api:POST:/v1/auth/recovery/rotate | apps.api.routers.authentication:recovery_rotate / service:platform | auth.mfa.session / self MFA credential or scoped challenge | apps/api/routers/authentication.py:372 |
| api:POST:/v1/auth/sessions/revoke-all | apps.api.routers.authentication:revoke_all / service:platform | auth.session / self authentication session | apps/api/routers/authentication.py:251 |
| api:POST:/v1/auth/sessions/{session_id}/revoke | apps.api.routers.authentication:revoke / service:platform | auth.session / self authentication session | apps/api/routers/authentication.py:260 |
| api:POST:/v1/auth/step-up | apps.api.routers.authentication:step_up / service:platform | auth.mfa.session / self MFA credential or scoped challenge | apps/api/routers/authentication.py:333 |
| api:POST:/v1/billing/webhooks/yookassa | apps.api.routers.billing:webhook / service:platform | billing.provider / subscription seat quote/order/provider inbox | apps/api/routers/billing.py:116 |
| api:POST:/v1/billing/{account_id}/quotes | apps.api.routers.billing:quote / service:platform | billing.owner / subscription seat quote/order/provider inbox | apps/api/routers/billing.py:51 |
| api:POST:/v1/billing/{account_id}/quotes/{quote_id}/confirm | apps.api.routers.billing:confirm / service:platform | billing.owner / subscription seat quote/order/provider inbox | apps/api/routers/billing.py:58 |
| api:POST:/v1/billing/{account_id}/topup-quotes | apps.api.routers.billing:topup_quote / service:platform | billing.topup / top-up package catalog / immutable quote / durable order saga | apps/api/routers/billing.py:70 |
| api:POST:/v1/billing/{account_id}/topups | apps.api.routers.billing:topup_order / service:platform | billing.topup / top-up package catalog / immutable quote / durable order saga | apps/api/routers/billing.py:77 |
| api:POST:/v1/billing/{account_id}/topups/{order_id}/refunds | apps.api.routers.billing:refund_request / service:platform | billing.refund / refund order saga / trusted dispute records | apps/api/routers/billing.py:84 |
| api:POST:/v1/documentation/documents/{document_id}/retention | apps.api.routers.documentation:document_retention / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1125 |
| api:POST:/v1/documentation/jobs/{job_id}/cancel | apps.api.routers.documentation:cancel_job / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:787 |
| api:POST:/v1/documentation/org-profiles | apps.api.routers.doc_profiles:create_org_profile / service:documentation | profile.policy / run/document/revision/rendition/job/profile | apps/api/routers/doc_profiles.py:86 |
| api:POST:/v1/documentation/org-profiles/{profile_id}/retire | apps.api.routers.doc_profiles:retire_org_profile / service:documentation | profile.policy / run/document/revision/rendition/job/profile | apps/api/routers/doc_profiles.py:134 |
| api:POST:/v1/documentation/print-revisions/{print_revision_id}/renditions | apps.api.routers.documentation:request_print_rendition / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:722 |
| api:POST:/v1/documentation/renditions/{rendition_id}/verify-signature | apps.api.routers.doc_profiles:verify_rendition_signature / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/doc_profiles.py:220 |
| api:POST:/v1/documentation/revisions/{revision_id}/approvals | apps.api.routers.documentation:revision_approvals / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:967 |
| api:POST:/v1/documentation/revisions/{revision_id}/publish | apps.api.routers.documentation:revision_publish / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1018 |
| api:POST:/v1/documentation/revisions/{revision_id}/renditions | apps.api.routers.documentation:request_rendition / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:668 |
| api:POST:/v1/documentation/revisions/{revision_id}/retract | apps.api.routers.documentation:revision_retract / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1051 |
| api:POST:/v1/documentation/runs/{run_id}/archive | apps.api.routers.documentation:archive_run / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1166 |
| api:POST:/v1/documentation/runs/{run_id}/archive/verify | apps.api.routers.documentation:archive_verify / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1182 |
| api:POST:/v1/documentation/runs/{run_id}/documents | apps.api.routers.documentation:create_document_draft / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:466 |
| api:POST:/v1/documentation/runs/{run_id}/monitoring/actuals | apps.api.routers.monitoring:register_actuals / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/monitoring.py:116 |
| api:POST:/v1/documentation/runs/{run_id}/monitoring/comparisons | apps.api.routers.monitoring:create_comparison / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/monitoring.py:182 |
| api:POST:/v1/documentation/runs/{run_id}/monitoring/comparisons/{comparison_id}/decisions | apps.api.routers.monitoring:create_decision / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/monitoring.py:246 |
| api:POST:/v1/documentation/runs/{run_id}/passport-documents | apps.api.routers.documentation:request_passport_document_route / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1463 |
| api:POST:/v1/documentation/runs/{run_id}/passport-sources/recover | apps.api.routers.documentation:recover_passport_sources_route / service:documentation | document.object / run/passport artifact/source record | apps/api/routers/documentation.py:1445 |
| api:POST:/v1/documentation/runs/{run_id}/retention/sweep | apps.api.routers.documentation:retention_sweep / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1150 |
| api:POST:/v1/documentation/runs/{run_id}/visuals | apps.api.routers.documentation:request_visual_export_route / service:documentation | document.object / run/document/revision/rendition/job/profile | apps/api/routers/documentation.py:1270 |
| api:POST:/v1/internal/models/backtest | apps.api.routers.internal:run_backtest_internal / scientific:modeling | scientific.operation / submitted data / research session / rule namespace | apps/api/routers/internal.py:202 |
| api:POST:/v1/internal/models/candidates | apps.api.routers.internal:get_candidates_internal / scientific:modeling | scientific.operation / submitted data / research session / rule namespace | apps/api/routers/internal.py:310 |
| api:POST:/v1/internal/models/diagnostics | apps.api.routers.diagnostics_internal:run_internal_diagnostics / scientific:modeling | scientific.operation / submitted data / research session / rule namespace | apps/api/routers/diagnostics_internal.py:33 |
| api:POST:/v1/internal/passport | apps.api.routers.internal:get_passport / scientific:validation | scientific.operation / submitted data / research session / rule namespace | apps/api/routers/internal.py:43 |
| api:POST:/v1/internal/regularity | apps.api.routers.internal:get_regularity / scientific:validation | scientific.operation / submitted data / research session / rule namespace | apps/api/routers/internal.py:53 |
| api:POST:/v1/internal/rules/validate | apps.api.routers.internal:validate_with_rules / scientific:validation | scientific.operation / server rule template / module-global override (not Account scoped) | apps/api/routers/internal.py:146 |
| api:POST:/v1/internal/upload | apps.api.routers.internal:upload_file / scientific:upload | scientific.operation / submitted data / research session / rule namespace | apps/api/routers/internal.py:69 |
| api:POST:/v1/internal/upload/db/load | apps.api.routers.upload_db:_register.load_db_dataset / scientific:upload | scientific.operation / submitted data / research session / rule namespace | apps/api/routers/upload_db.py:186 |
| api:POST:/v1/internal/upload/db/test | apps.api.routers.upload_db:_register.test_db_connection / scientific:upload | scientific.operation / submitted data / research session / rule namespace | apps/api/routers/upload_db.py:150 |
| api:POST:/v1/learning/track | apps.api.knowledge.router:build_learning_track / service:education | public.metadata / public knowledge registry | apps/api/knowledge/router.py:228 |
| api:POST:/v1/logs/export | apps.api.routers.logs:export_logs_bundle / service:observability | logs.scoped / audit/telemetry/delivery/support grant | apps/api/routers/logs.py:320 |
| api:POST:/v1/logs/grants | apps.api.routers.logs:create_grant / service:observability | logs.scoped / audit/telemetry/delivery/support grant | apps/api/routers/logs.py:436 |
| api:POST:/v1/logs/grants/{grant_id}/revoke | apps.api.routers.logs:revoke_grant / service:observability | logs.scoped / audit/telemetry/delivery/support grant | apps/api/routers/logs.py:481 |
| api:POST:/v1/models/backtest | apps.api.routers.models:run_backtest / scientific:modeling | scientific.operation / submitted/model dataset and model selection | apps/api/routers/models.py:638 |
| api:POST:/v1/models/candidates | apps.api.routers.models:get_candidates / scientific:modeling | scientific.operation / submitted/model dataset and model selection | apps/api/routers/models.py:103 |
| api:POST:/v1/models/diagnostics | apps.api.routers.diagnostics:run_diagnostics / scientific:modeling | scientific.operation / submitted/model dataset and model selection | apps/api/routers/diagnostics.py:208 |
| api:POST:/v1/models/train | apps.api.routers.models:train_model / scientific:modeling | scientific.operation / placeholder accepted response; reflects raw ENV principal_id/API-key | apps/api/routers/models.py:733 |
| api:POST:/v1/models/tune | apps.api.routers.models:tune_model / scientific:modeling | scientific.operation / submitted/model dataset and model selection | apps/api/routers/models.py:745 |
| api:POST:/v1/progress/eda-checks | apps.api.routers.progress:report_eda_checks / service:platform | scientific.operation / session-bound trace/observation | apps/api/routers/progress.py:947 |
| api:POST:/v1/progress/mentor/sanity-check | apps.api.routers.progress:run_mentor_sanity_check / service:platform | scientific.operation / session-bound trace/observation | apps/api/routers/progress.py:2375 |
| api:POST:/v1/progress/preprocessing-checks | apps.api.routers.progress:report_preprocessing_checks / service:platform | scientific.operation / session-bound trace/observation | apps/api/routers/progress.py:817 |
| api:POST:/v1/progress/runs/{run_id}/checkpoints | apps.api.routers.progress:create_checkpoint / service:platform | scientific.operation / run/checkpoint/delivery/report | apps/api/routers/progress.py:1373 |
| api:POST:/v1/progress/runs/{run_id}/pause | apps.api.routers.progress:pause_run / service:platform | scientific.operation / run/checkpoint/delivery/report | apps/api/routers/progress.py:1312 |
| api:POST:/v1/progress/runs/{run_id}/restore | apps.api.routers.progress:restore_run / service:platform | scientific.operation / run/checkpoint/delivery/report | apps/api/routers/progress.py:1510 |
| api:POST:/v1/progress/runs/{run_id}/resume | apps.api.routers.progress:resume_run / service:platform | scientific.operation / run/checkpoint/delivery/report | apps/api/routers/progress.py:1346 |
| api:POST:/v1/progress/runs/{run_id}/workspace | apps.api.routers.progress:save_research_workspace / service:platform | scientific.operation / account-owned research/workspace/tombstone | apps/api/routers/progress.py:2627 |
| api:POST:/v1/progress/runs/{run_id}/workspace/restore | apps.api.routers.progress:restore_research_workspace / service:platform | scientific.operation / account-owned research/workspace/tombstone | apps/api/routers/progress.py:2639 |
| api:POST:/v1/progress/upload-stops | apps.api.routers.progress:report_upload_stops / service:platform | scientific.operation / session-bound trace/observation | apps/api/routers/progress.py:590 |
| api:POST:/v1/progress/validation-checks | apps.api.routers.progress:report_validation_checks / service:platform | scientific.operation / session-bound trace/observation | apps/api/routers/progress.py:700 |
| api:POST:/v1/public/passport | apps.api.routers.public:get_passport / scientific:validation | scientific.operation / submitted data / rule namespace | apps/api/routers/public.py:36 |
| api:POST:/v1/public/regularity | apps.api.routers.public:get_regularity / scientific:validation | scientific.operation / submitted data / rule namespace | apps/api/routers/public.py:46 |
| api:POST:/v1/public/rules/validate | apps.api.routers.public:validate_with_rules / scientific:validation | scientific.operation / server rule template / module-global override (not Account scoped) | apps/api/routers/public.py:141 |
| api:POST:/v1/public/upload | apps.api.routers.public:upload_file / scientific:upload | scientific.operation / submitted data / rule namespace | apps/api/routers/public.py:181 |
| api:POST:/v1/public/upload/db/load | apps.api.routers.upload_db:_register.load_db_dataset / scientific:upload | scientific.operation / submitted data / rule namespace | apps/api/routers/upload_db.py:186 |
| api:POST:/v1/public/upload/db/test | apps.api.routers.upload_db:_register.test_db_connection / scientific:upload | scientific.operation / submitted data / rule namespace | apps/api/routers/upload_db.py:150 |
| api:POST:/v1/session/dataset/consistency-corrections | apps.api.routers.session:correct_dataset_consistency / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:5020 |
| api:POST:/v1/session/dataset/convert-types | apps.api.routers.session:convert_dataset_types / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:5610 |
| api:POST:/v1/session/dataset/derived-columns/delete | apps.api.routers.session:delete_dataset_derived_columns / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:827 |
| api:POST:/v1/session/dataset/entity-filter | apps.api.routers.session:filter_dataset_by_entity / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:1389 |
| api:POST:/v1/session/dataset/format-corrections | apps.api.routers.session:correct_dataset_formats / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:2309 |
| api:POST:/v1/session/dataset/inclusion-corrections | apps.api.routers.session:correct_dataset_inclusion / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:3581 |
| api:POST:/v1/session/dataset/missing-corrections | apps.api.routers.session:correct_dataset_missing / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:2646 |
| api:POST:/v1/session/dataset/missing-manual-corrections | apps.api.routers.session:apply_dataset_missing_manual_corrections / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:2818 |
| api:POST:/v1/session/dataset/outlier-corrections | apps.api.routers.session:correct_dataset_outliers / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:3268 |
| api:POST:/v1/session/dataset/outlier-manual-corrections | apps.api.routers.session:apply_dataset_outlier_manual_corrections / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:3058 |
| api:POST:/v1/session/dataset/panel-aggregate | apps.api.routers.session:aggregate_dataset_by_date / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:1503 |
| api:POST:/v1/session/dataset/passport/{stage} | apps.api.routers.session:capture_dataset_passport / scientific:upload | scientific.operation / research session and dataset | apps/api/routers/session.py:6258 |
| api:POST:/v1/session/dataset/preprocessing/decomposition-outputs | apps.api.routers.session:create_dataset_preprocessing_decomposition_outputs / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4136 |
| api:POST:/v1/session/dataset/preprocessing/feature-generations | apps.api.routers.session:create_dataset_preprocessing_feature_generation / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4728 |
| api:POST:/v1/session/dataset/preprocessing/regularity-corrections | apps.api.routers.session:correct_dataset_preprocessing_regularity / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4017 |
| api:POST:/v1/session/dataset/preprocessing/scaling-recipes | apps.api.routers.session:create_dataset_preprocessing_scaling_recipe / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4859 |
| api:POST:/v1/session/dataset/preprocessing/smoothing-transformations | apps.api.routers.session:create_dataset_preprocessing_smoothing_transformation / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4385 |
| api:POST:/v1/session/dataset/preprocessing/spectral-selections | apps.api.routers.session:save_dataset_preprocessing_spectral_selection / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4644 |
| api:POST:/v1/session/dataset/preprocessing/stationarity-transformations | apps.api.routers.session:create_dataset_preprocessing_stationarity_transformation / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4514 |
| api:POST:/v1/session/dataset/preprocessing/variance-transformations | apps.api.routers.session:create_dataset_preprocessing_variance_transformation / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:4263 |
| api:POST:/v1/session/dataset/range-corrections | apps.api.routers.session:correct_dataset_ranges / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:2399 |
| api:POST:/v1/session/dataset/referential-corrections | apps.api.routers.session:correct_dataset_referential / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:3675 |
| api:POST:/v1/session/dataset/regularity-corrections | apps.api.routers.session:correct_dataset_regularity / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:3865 |
| api:POST:/v1/session/dataset/sufficiency-plan | apps.api.routers.session:save_dataset_sufficiency_plan / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:4927 |
| api:POST:/v1/session/dataset/text-quality-corrections | apps.api.routers.session:correct_dataset_text_quality / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:3768 |
| api:POST:/v1/session/dataset/uniqueness-corrections | apps.api.routers.session:correct_dataset_uniqueness / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:5110 |
| api:POST:/v1/session/date-column | apps.api.routers.session:set_date_column / service:platform | scientific.operation / research session and dataset | apps/api/routers/session.py:5928 |
| api:POST:/v1/session/demo | apps.api.routers.session:load_demo_dataset / scientific:upload | scientific.operation / bundled demo dataset; not AuthSession/DemoGrant/campaign entry | apps/api/routers/session.py:612 |
| api:POST:/v1/session/modeling/backtest | apps.api.routers.modeling_session:run_modeling_backtest / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:1433 |
| api:POST:/v1/session/modeling/backtest/exclude | apps.api.routers.modeling_session:decide_modeling_backtest_scope / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:1650 |
| api:POST:/v1/session/modeling/baselines | apps.api.routers.modeling_session:bootstrap_modeling_baselines / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:1321 |
| api:POST:/v1/session/modeling/candidates | apps.api.routers.modeling_session:generate_modeling_candidates / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:1244 |
| api:POST:/v1/session/modeling/card | apps.api.routers.modeling_session:create_model_card / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:3212 |
| api:POST:/v1/session/modeling/compare | apps.api.routers.modeling_session:compare_modeling_candidates / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:2876 |
| api:POST:/v1/session/modeling/diagnostics | apps.api.routers.modeling_session:diagnose_modeling_candidate / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:2805 |
| api:POST:/v1/session/modeling/diagnostics/ensure | apps.api.routers.modeling_session:ensure_modeling_diagnostics / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:2835 |
| api:POST:/v1/session/modeling/forecast | apps.api.routers.forecasting_session:create_forecast / scientific:forecasting | scientific.operation / session model/job/card/forecast | apps/api/routers/forecasting_session.py:228 |
| api:POST:/v1/session/modeling/forecast/compare | apps.api.routers.forecasting_session:compare_forecasts / scientific:forecasting | scientific.operation / session model/job/card/forecast | apps/api/routers/forecasting_session.py:510 |
| api:POST:/v1/session/modeling/forecast/{forecast_id}/sensitivity | apps.api.routers.forecasting_session:forecast_sensitivity / scientific:forecasting | scientific.operation / session model/job/card/forecast | apps/api/routers/forecasting_session.py:583 |
| api:POST:/v1/session/modeling/forecast/{forecast_id}/trace | apps.api.routers.forecasting_session:record_client_export_event / scientific:forecasting | scientific.operation / session model/job/card/forecast | apps/api/routers/forecasting_session.py:493 |
| api:POST:/v1/session/modeling/jobs/start | apps.api.routers.modeling_session:start_modeling_job / scientific:modeling | scientific.operation / persisted tuning job/plan (operation Literal tuning), session context | apps/api/routers/modeling_session.py:2121 |
| api:POST:/v1/session/modeling/jobs/{job_id}/cancel | apps.api.routers.modeling_session:cancel_modeling_job / scientific:modeling | scientific.operation / persisted tuning job/plan (operation Literal tuning), session context | apps/api/routers/modeling_session.py:2224 |
| api:POST:/v1/session/modeling/jobs/{job_id}/step | apps.api.routers.modeling_session:step_modeling_job / scientific:modeling | scientific.operation / persisted tuning job/plan (operation Literal tuning), session context | apps/api/routers/modeling_session.py:2259 |
| api:POST:/v1/session/modeling/panel/backtest | apps.api.routers.modeling_session:panel_backtest / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:3736 |
| api:POST:/v1/session/modeling/panel/forecast | apps.api.routers.modeling_session:panel_forecast / scientific:forecasting | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:3804 |
| api:POST:/v1/session/modeling/panel/passport | apps.api.routers.modeling_session:build_panel_passport_for_session / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:3525 |
| api:POST:/v1/session/modeling/panel/passport/confirm | apps.api.routers.modeling_session:confirm_panel_entry_checkpoint / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:3598 |
| api:POST:/v1/session/modeling/select | apps.api.routers.modeling_session:select_modeling_candidate / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:3101 |
| api:POST:/v1/session/modeling/selection/evaluate | apps.api.routers.modeling_session:evaluate_modeling_selection / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:3060 |
| api:POST:/v1/session/modeling/tune | apps.api.routers.modeling_session:tune_modeling_candidate / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:1808 |
| api:POST:/v1/session/modeling/tuning/skip | apps.api.routers.modeling_session:skip_modeling_tuning / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:1690 |
| api:POST:/v1/session/modeling/tuning/skip-pending | apps.api.routers.modeling_session:skip_all_pending_modeling_tuning / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:1732 |
| api:POST:/v1/session/modeling/tuning/start | apps.api.routers.modeling_session:start_modeling_tuning / scientific:modeling | scientific.operation / persisted tuning job/plan (operation Literal tuning), session context | apps/api/routers/modeling_session.py:2433 |
| api:POST:/v1/session/modeling/tuning/step | apps.api.routers.modeling_session:step_modeling_tuning / scientific:modeling | scientific.operation / persisted tuning job/plan (operation Literal tuning), session context | apps/api/routers/modeling_session.py:2536 |
| api:POST:/v1/session/stage/{stage} | apps.api.routers.session:set_stage / service:platform | scientific.operation / research session and dataset | apps/api/routers/session.py:6397 |
| api:POST:/v1/session/target-column | apps.api.routers.session:set_target_column / service:platform | scientific.operation / research session and dataset | apps/api/routers/session.py:5801 |
| api:PUT:/v1/session/dataset/preprocessing-check-modes | apps.api.routers.session:save_dataset_preprocessing_check_modes / scientific:preprocessing | scientific.operation / research session and dataset | apps/api/routers/session.py:2537 |
| api:PUT:/v1/session/dataset/type-schema | apps.api.routers.session:save_dataset_type_schema / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:5581 |
| api:PUT:/v1/session/dataset/validation-check-modes | apps.api.routers.session:save_dataset_validation_check_modes / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:2254 |
| api:PUT:/v1/session/dataset/validation-rules | apps.api.routers.session:save_dataset_validation_rules / scientific:validation | scientific.operation / research session and dataset | apps/api/routers/session.py:5178 |
| api:PUT:/v1/session/modeling/feature-regressors | apps.api.routers.modeling_session:set_modeling_feature_regressors / scientific:modeling | scientific.operation / session model/job/card/forecast | apps/api/routers/modeling_session.py:1138 |

## framework

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| api:GET:/docs | fastapi:docs_url / service:platform | public.metadata / request metadata | apps/api/main.py:200 |
| api:GET:/docs/oauth2-redirect | fastapi:swagger_ui_oauth2_redirect_url / service:platform | public.metadata / request metadata | apps/api/main.py:200 |
| api:GET:/openapi.json | fastapi:openapi_url / service:platform | public.metadata / request metadata | apps/api/main.py:200 |
| api:GET:/redoc | fastapi:redoc_url / service:platform | public.metadata / request metadata | apps/api/main.py:200 |
| api:HEAD:/docs | fastapi:docs_url / service:platform | public.metadata / request metadata | apps/api/main.py:200 |
| api:HEAD:/docs/oauth2-redirect | fastapi:swagger_ui_oauth2_redirect_url / service:platform | public.metadata / request metadata | apps/api/main.py:200 |
| api:HEAD:/openapi.json | fastapi:openapi_url / service:platform | public.metadata / request metadata | apps/api/main.py:200 |
| api:HEAD:/redoc | fastapi:redoc_url / service:platform | public.metadata / request metadata | apps/api/main.py:200 |

## internal_operation

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| account.seats.confirm | account.seats.confirm / service:platform | account.team.operator / confirmed Account seat capacity/pending entitlement intent | apps/api/accounts/team.py:563 |
| account.team.accept | account.team.accept / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/accounts/team.py:308 |
| account.team.commands | account.team.commands / service:platform | account.team / current Account/membership/confirmed capacity | apps/api/accounts/team.py:399 |
| arp.personal_access.operator | arp.personal_access.operator / service:platform | auth.storage / Explicit additive0040, standalone finite funding source provisioning/approval and compatible runtime activation | apps/api/accounts/personal_access_ops.py:1 |
| auth.account.operator | accounts.lifecycle.operator / service:platform | auth.storage / Account entitlements / existing memberships / scoped auth sessions and challenges | scripts/auth08/manage_account.py:14 |
| auth.api_keys.operator | auth.api_keys.operator / service:platform | auth.api_keys / existing service Identity/Account membership API keys; emergency revocation | scripts/auth10/manage_keys.py:13 |
| auth.audit.publish | auth.audit.publish / service:platform | auth.storage / auth session authority or audit delivery | apps/api/authentication/audit_outbox.py:12 |
| auth.demo.schema.apply | auth.demo.schema.apply / service:platform | demo.entry / private demo authority | apps/api/authentication/demo_migrations.py:18 |
| auth.mfa.bootstrap | auth.mfa.bootstrap / service:platform | auth.storage / MFA durable authority / operator-only singleton bootstrap | scripts/auth05/bootstrap.py:14 |
| auth.mfa.schema.apply | auth.mfa.schema.apply / service:platform | auth.storage / MFA durable authority / operator-only singleton bootstrap | apps/api/authentication/mfa_migrations.py:18 |
| auth.ownership.migrate | auth.ownership.migrate / service:platform | auth.storage / Account entitlements / existing memberships / scoped auth sessions and challenges | scripts/auth09/migrate_ownership.py:17 |
| auth.schema.apply | auth.schema.apply / service:platform | auth.storage / DDL + schema checksum ledger | apps/api/authentication/migrations.py:13 |
| auth.sessions.schema.apply | auth.sessions.schema.apply / service:platform | auth.storage / auth session authority or audit delivery | apps/api/authentication/session_migrations.py:17 |
| billing.cycles.operator | billing.cycles.operator / service:platform | billing.provider / durable provider authority / immutable quote / included allocation | apps/api/billing/subscriptions.py:284 |
| billing.policy.operator | billing.policy.operator / service:platform | billing.authority / Account-scoped resource reservation / ledger / transactional job intent | scripts/auth12/manage_budget.py:11 |
| billing.reconcile.operator | billing.reconcile.operator / service:platform | billing.provider / durable provider authority / immutable quote / included allocation | apps/api/billing/subscriptions.py:358 |
| billing.reserve | billing.reserve / service:platform | billing.authority / Account-scoped resource reservation / ledger / transactional job intent | apps/api/billing/coordinator.py:260 |
| billing.saga | billing.saga / service:platform | billing.provider / durable provider authority / immutable quote / included allocation | apps/api/billing/subscriptions.py:427 |
| billing.schema.apply | billing.schema.apply / service:platform | billing.authority / Account-scoped resource reservation / ledger / transactional job intent | apps/api/billing/migrations.py:18 |
| billing.settle | billing.settle / service:platform | billing.authority / Account-scoped resource reservation / ledger / transactional job intent | apps/api/billing/coordinator.py:578 |
| compute.calibration | compute.calibration / service:platform | compute.calibrated / real CPU/wall/RSS training/holdout/capacity evidence | apps/api/billing/compute_benchmark.py:246 |
| compute.meter | compute.meter / service:platform | compute.calibrated / attempted fold/PELT fit ceiling before start | apps/api/billing/compute_meter.py:53 |
| compute.profile | compute.profile / service:platform | compute.calibrated / pinned compatible measured profile | apps/api/billing/compute_profile.py:152 |
| compute.quote | compute.quote / service:platform | compute.calibrated / measured-domain integer micro-CU quote | apps/api/billing/compute_units.py:73 |
| demo.campaign.command | demo.campaign.command / service:platform | demo.admin / private demo authority | apps/api/authentication/demo.py:171 |
| demo.grant.enter | demo.grant.enter / service:platform | demo.entry / private demo authority | apps/api/authentication/demo.py:171 |
| demo.lifecycle.admission | demo.lifecycle.admission / service:platform | demo.admin / private demo authority | apps/api/authentication/demo_lifecycle.py:68 |
| demo.lifecycle.kernel | demo.lifecycle.kernel / service:platform | demo.entry / private demo authority | apps/api/authentication/demo_kernel.py:9 |
| execution:model.job_step | execution:model.job_step / scientific:modeling | worker.authority / persisted tuning job/plan (operation Literal tuning), session context | apps/api/routers/modeling_session.py:2208 |
| execution:model.registry | execution:model.registry / scientific:modeling | worker.authority / model request; dataset; CPU/GPU | apps/api/model_execution.py:374 |
| execution:model.tuning_step | execution:model.tuning_step / scientific:modeling | worker.authority / persisted tuning job/plan (operation Literal tuning), session context | apps/api/routers/modeling_session.py:2483 |
| execution:worker.authority | execution:worker.authority / service:platform | worker.authority / persisted delegated Account/run/session worker claim | apps/api/workers/authority.py:362 |
| execution:worker.publication | execution:worker.publication / service:platform | worker.authority / atomic current-access result projection, settlement and audit | apps/api/workers/authority.py:585 |
| execution:worker.reconciliation | execution:worker.reconciliation / service:platform | worker.authority / unknown worker outcomes and retained reservation holds | apps/api/workers/authority.py:744 |
| execution:worker.service | execution:worker.service / service:platform | worker.authority / opaque worker service credential and allowed worker kind | apps/api/workers/services.py:23 |
| internal_operation:admin.resources.allocate | internal_operation:admin.resources.allocate / service:platform | admin.resources / Account resource allocation | apps/api/billing/resource_admin.py:1 |
| internal_operation:admin.resources.unlimited_migration | internal_operation:admin.resources.unlimited_migration / service:platform | admin.resources / Account resource allocation | apps/api/billing/unlimited_migrations.py:1 |
| internal_operation:arp00.account_diagnosis | internal_operation:arp00.account_diagnosis / service:platform | account.diagnostics / Explicit Account / Identity membership / trial and resource chain / wallet aggregates | scripts/arp00/inspect_account.py:1 |
| internal_operation:pgv13.coordinated_release | pgv13.release / service:platform | ops.renderer_release / api/web/renderer images, dedicated IPC volumes and reviewed additive operation-deletion schema 0042/0043 | scripts/pgv13release/release.py:415 |
| internal_operation:pgv13.document_acceptance | pgv13.documents / service:platform | ops.document_acceptance / isolated document test database, dedicated renderer candidate and image/OCR evidence | scripts/pgv13accept/verify_vm.py:403 |
| internal_operation:pgv_png_overflow.native | internal_operation:pgv_png_overflow.native / service:platform | ops.pgv_overflow_recovery / isolated native test fixture | scripts/pgv_png_overflow/host_renderer.cjs:1 |
| internal_operation:pgv_png_overflow.refusal_recovery | internal_operation:pgv_png_overflow.refusal_recovery / service:platform | ops.pgv_overflow_recovery / incident render attempt | scripts/pgv_png_overflow/recover_refusal.py:1 |
| personal_demo.enroll | personal_demo.enroll / service:platform | auth.personal_trial / verified identity own MONO starter account | apps/api/authentication/personal_demo.py:77 |
| scientific.admission | scientific.admission / service:platform | scientific.operation / current Account / owned scientific resource / normalized execution inputs | apps/api/scientific.py:186 |
| scientific.execution | scientific.execution / service:platform | scientific.operation / current Account / owned scientific resource / normalized execution inputs | apps/api/scientific.py:379 |

## legacy_authority

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| legacy:token-authority | legacy:token-authority / service:identity | legacy.token / legacy shared token hash | app/core/auth.py:10 |

## legacy_widget

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| legacy:app.py:10025:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:10025 |
| legacy:app.py:10092:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:10092 |
| legacy:app.py:10344:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:10344 |
| legacy:app.py:10354:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:10354 |
| legacy:app.py:10397:slider | legacy:slider / service:legacy | legacy.token / Streamlit session data | app.py:10397 |
| legacy:app.py:10409:slider | legacy:slider / service:legacy | legacy.token / Streamlit session data | app.py:10409 |
| legacy:app.py:10421:slider | legacy:slider / service:legacy | legacy.token / Streamlit session data | app.py:10421 |
| legacy:app.py:10433:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:10433 |
| legacy:app.py:10455:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:10455 |
| legacy:app.py:10459:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:10459 |
| legacy:app.py:10669:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:10669 |
| legacy:app.py:10732:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:10732 |
| legacy:app.py:10991:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:10991 |
| legacy:app.py:11016:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:11016 |
| legacy:app.py:11064:slider | legacy:slider / service:legacy | legacy.token / Streamlit session data | app.py:11064 |
| legacy:app.py:11076:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:11076 |
| legacy:app.py:11096:slider | legacy:slider / service:legacy | legacy.token / Streamlit session data | app.py:11096 |
| legacy:app.py:11118:slider | legacy:slider / service:legacy | legacy.token / Streamlit session data | app.py:11118 |
| legacy:app.py:11127:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:11127 |
| legacy:app.py:11140:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:11140 |
| legacy:app.py:11147:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:11147 |
| legacy:app.py:11401:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:11401 |
| legacy:app.py:11469:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:11469 |
| legacy:app.py:11636:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:11636 |
| legacy:app.py:11849:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:11849 |
| legacy:app.py:11889:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:11889 |
| legacy:app.py:11893:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:11893 |
| legacy:app.py:11894:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:11894 |
| legacy:app.py:11896:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:11896 |
| legacy:app.py:11897:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:11897 |
| legacy:app.py:11900:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:11900 |
| legacy:app.py:11913:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:11913 |
| legacy:app.py:11921:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:11921 |
| legacy:app.py:11925:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:11925 |
| legacy:app.py:11931:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:11931 |
| legacy:app.py:11938:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:11938 |
| legacy:app.py:11940:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:11940 |
| legacy:app.py:11950:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:11950 |
| legacy:app.py:11952:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:11952 |
| legacy:app.py:11959:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:11959 |
| legacy:app.py:1195:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1195 |
| legacy:app.py:11961:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:11961 |
| legacy:app.py:11968:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:11968 |
| legacy:app.py:11970:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:11970 |
| legacy:app.py:11978:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:11978 |
| legacy:app.py:12078:download_button | legacy:download_button / service:legacy | legacy.token / Streamlit session data | app.py:12078 |
| legacy:app.py:12253:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:12253 |
| legacy:app.py:12265:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:12265 |
| legacy:app.py:12314:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:12314 |
| legacy:app.py:12315:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:12315 |
| legacy:app.py:12319:slider | legacy:slider / service:legacy | legacy.token / Streamlit session data | app.py:12319 |
| legacy:app.py:12340:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:12340 |
| legacy:app.py:12350:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:12350 |
| legacy:app.py:12357:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:12357 |
| legacy:app.py:12580:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:12580 |
| legacy:app.py:12668:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:12668 |
| legacy:app.py:12794:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:12794 |
| legacy:app.py:12964:download_button | legacy:download_button / service:legacy | legacy.token / Streamlit session data | app.py:12964 |
| legacy:app.py:13006:download_button | legacy:download_button / service:legacy | legacy.token / Streamlit session data | app.py:13006 |
| legacy:app.py:13084:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:13084 |
| legacy:app.py:13093:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:13093 |
| legacy:app.py:13106:slider | legacy:slider / service:legacy | legacy.token / Streamlit session data | app.py:13106 |
| legacy:app.py:13113:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:13113 |
| legacy:app.py:13119:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:13119 |
| legacy:app.py:13127:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:13127 |
| legacy:app.py:13293:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:13293 |
| legacy:app.py:13357:download_button | legacy:download_button / service:legacy | legacy.token / Streamlit session data | app.py:13357 |
| legacy:app.py:1416:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:1416 |
| legacy:app.py:1453:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1453 |
| legacy:app.py:1459:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1459 |
| legacy:app.py:1471:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:1471 |
| legacy:app.py:1483:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:1483 |
| legacy:app.py:1503:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1503 |
| legacy:app.py:1518:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:1518 |
| legacy:app.py:1623:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:1623 |
| legacy:app.py:1635:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1635 |
| legacy:app.py:1642:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1642 |
| legacy:app.py:1643:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1643 |
| legacy:app.py:1645:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1645 |
| legacy:app.py:1646:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1646 |
| legacy:app.py:1647:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1647 |
| legacy:app.py:1649:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:1649 |
| legacy:app.py:1716:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1716 |
| legacy:app.py:1718:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1718 |
| legacy:app.py:1726:slider | legacy:slider / service:legacy | legacy.token / Streamlit session data | app.py:1726 |
| legacy:app.py:1728:slider | legacy:slider / service:legacy | legacy.token / Streamlit session data | app.py:1728 |
| legacy:app.py:1738:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:1738 |
| legacy:app.py:1758:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:1758 |
| legacy:app.py:1778:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:1778 |
| legacy:app.py:1797:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:1797 |
| legacy:app.py:1815:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:1815 |
| legacy:app.py:1913:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1913 |
| legacy:app.py:1914:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1914 |
| legacy:app.py:1916:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:1916 |
| legacy:app.py:1918:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:1918 |
| legacy:app.py:1920:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:1920 |
| legacy:app.py:2069:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:2069 |
| legacy:app.py:2189:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:2189 |
| legacy:app.py:2618:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:2618 |
| legacy:app.py:2626:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:2626 |
| legacy:app.py:2970:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:2970 |
| legacy:app.py:2978:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:2978 |
| legacy:app.py:3193:download_button | legacy:download_button / service:legacy | legacy.token / Streamlit session data | app.py:3193 |
| legacy:app.py:3222:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:3222 |
| legacy:app.py:3223:download_button | legacy:download_button / service:legacy | legacy.token / Streamlit session data | app.py:3223 |
| legacy:app.py:3322:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:3322 |
| legacy:app.py:3531:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:3531 |
| legacy:app.py:353:text_input | legacy:text_input / service:legacy | legacy.token / legacy pre-auth shared-token entry form | app.py:353 |
| legacy:app.py:354:button | legacy:button / service:legacy | legacy.token / legacy pre-auth shared-token entry form | app.py:354 |
| legacy:app.py:3779:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:3779 |
| legacy:app.py:3882:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:3882 |
| legacy:app.py:3909:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:3909 |
| legacy:app.py:3980:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:3980 |
| legacy:app.py:404:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:404 |
| legacy:app.py:4110:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:4110 |
| legacy:app.py:4120:download_button | legacy:download_button / service:legacy | legacy.token / Streamlit session data | app.py:4120 |
| legacy:app.py:412:file_uploader | legacy:file_uploader / service:legacy | legacy.token / Streamlit session data | app.py:412 |
| legacy:app.py:4205:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:4205 |
| legacy:app.py:4222:data_editor | legacy:data_editor / service:legacy | legacy.token / Streamlit session data | app.py:4222 |
| legacy:app.py:422:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:422 |
| legacy:app.py:4239:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:4239 |
| legacy:app.py:4255:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:4255 |
| legacy:app.py:4281:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:4281 |
| legacy:app.py:4364:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:4364 |
| legacy:app.py:4372:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:4372 |
| legacy:app.py:4419:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:4419 |
| legacy:app.py:4436:data_editor | legacy:data_editor / service:legacy | legacy.token / Streamlit session data | app.py:4436 |
| legacy:app.py:4453:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:4453 |
| legacy:app.py:4469:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:4469 |
| legacy:app.py:4492:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:4492 |
| legacy:app.py:4618:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:4618 |
| legacy:app.py:4696:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:4696 |
| legacy:app.py:4768:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:4768 |
| legacy:app.py:4787:data_editor | legacy:data_editor / service:legacy | legacy.token / Streamlit session data | app.py:4787 |
| legacy:app.py:4804:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:4804 |
| legacy:app.py:4836:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:4836 |
| legacy:app.py:4856:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:4856 |
| legacy:app.py:4940:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:4940 |
| legacy:app.py:496:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:496 |
| legacy:app.py:5004:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5004 |
| legacy:app.py:501:text_input | legacy:text_input / service:legacy | legacy.token / Streamlit session data | app.py:501 |
| legacy:app.py:502:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:502 |
| legacy:app.py:503:text_input | legacy:text_input / service:legacy | legacy.token / Streamlit session data | app.py:503 |
| legacy:app.py:504:text_input | legacy:text_input / service:legacy | legacy.token / Streamlit session data | app.py:504 |
| legacy:app.py:505:text_input | legacy:text_input / service:legacy | legacy.token / Streamlit session data | app.py:505 |
| legacy:app.py:506:text_area | legacy:text_area / service:legacy | legacy.token / Streamlit session data | app.py:506 |
| legacy:app.py:5110:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:5110 |
| legacy:app.py:5129:data_editor | legacy:data_editor / service:legacy | legacy.token / Streamlit session data | app.py:5129 |
| legacy:app.py:513:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:513 |
| legacy:app.py:5146:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5146 |
| legacy:app.py:5173:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:5173 |
| legacy:app.py:5196:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5196 |
| legacy:app.py:5306:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5306 |
| legacy:app.py:5374:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5374 |
| legacy:app.py:5439:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:5439 |
| legacy:app.py:5458:data_editor | legacy:data_editor / service:legacy | legacy.token / Streamlit session data | app.py:5458 |
| legacy:app.py:5475:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5475 |
| legacy:app.py:5502:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:5502 |
| legacy:app.py:5525:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5525 |
| legacy:app.py:562:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:562 |
| legacy:app.py:5632:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5632 |
| legacy:app.py:5671:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5671 |
| legacy:app.py:5753:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:5753 |
| legacy:app.py:5772:data_editor | legacy:data_editor / service:legacy | legacy.token / Streamlit session data | app.py:5772 |
| legacy:app.py:5789:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5789 |
| legacy:app.py:5813:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:5813 |
| legacy:app.py:5839:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5839 |
| legacy:app.py:5918:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5918 |
| legacy:app.py:5957:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:5957 |
| legacy:app.py:6003:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:6003 |
| legacy:app.py:6157:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:6157 |
| legacy:app.py:6176:data_editor | legacy:data_editor / service:legacy | legacy.token / Streamlit session data | app.py:6176 |
| legacy:app.py:6193:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:6193 |
| legacy:app.py:6225:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:6225 |
| legacy:app.py:6251:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:6251 |
| legacy:app.py:6319:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:6319 |
| legacy:app.py:6369:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:6369 |
| legacy:app.py:6409:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:6409 |
| legacy:app.py:6468:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:6468 |
| legacy:app.py:6490:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:6490 |
| legacy:app.py:651:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:651 |
| legacy:app.py:6713:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:6713 |
| legacy:app.py:6726:download_button | legacy:download_button / service:legacy | legacy.token / Streamlit session data | app.py:6726 |
| legacy:app.py:6735:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:6735 |
| legacy:app.py:6886:download_button | legacy:download_button / service:legacy | legacy.token / Streamlit session data | app.py:6886 |
| legacy:app.py:6973:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:6973 |
| legacy:app.py:713:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:713 |
| legacy:app.py:720:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:720 |
| legacy:app.py:7327:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:7327 |
| legacy:app.py:7329:download_button | legacy:download_button / service:legacy | legacy.token / Streamlit session data | app.py:7329 |
| legacy:app.py:732:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:732 |
| legacy:app.py:7338:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:7338 |
| legacy:app.py:7367:download_button | legacy:download_button / service:legacy | legacy.token / Streamlit session data | app.py:7367 |
| legacy:app.py:739:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:739 |
| legacy:app.py:762:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:762 |
| legacy:app.py:7845:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:7845 |
| legacy:app.py:7858:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:7858 |
| legacy:app.py:7859:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:7859 |
| legacy:app.py:7872:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:7872 |
| legacy:app.py:7901:data_editor | legacy:data_editor / service:legacy | legacy.token / Streamlit session data | app.py:7901 |
| legacy:app.py:7918:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:7918 |
| legacy:app.py:7934:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:7934 |
| legacy:app.py:7960:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:7960 |
| legacy:app.py:8034:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8034 |
| legacy:app.py:8058:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8058 |
| legacy:app.py:8065:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8065 |
| legacy:app.py:8126:multiselect | legacy:multiselect / service:legacy | legacy.token / Streamlit session data | app.py:8126 |
| legacy:app.py:8160:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:8160 |
| legacy:app.py:8186:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:8186 |
| legacy:app.py:8190:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:8190 |
| legacy:app.py:8194:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:8194 |
| legacy:app.py:8198:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:8198 |
| legacy:app.py:8200:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:8200 |
| legacy:app.py:8205:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8205 |
| legacy:app.py:8245:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:8245 |
| legacy:app.py:8266:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:8266 |
| legacy:app.py:8290:data_editor | legacy:data_editor / service:legacy | legacy.token / Streamlit session data | app.py:8290 |
| legacy:app.py:8308:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8308 |
| legacy:app.py:8323:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:8323 |
| legacy:app.py:8343:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8343 |
| legacy:app.py:8393:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8393 |
| legacy:app.py:8444:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8444 |
| legacy:app.py:8449:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8449 |
| legacy:app.py:8514:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8514 |
| legacy:app.py:8696:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:8696 |
| legacy:app.py:8704:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:8704 |
| legacy:app.py:8725:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:8725 |
| legacy:app.py:8737:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:8737 |
| legacy:app.py:8744:slider | legacy:slider / service:legacy | legacy.token / Streamlit session data | app.py:8744 |
| legacy:app.py:8749:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8749 |
| legacy:app.py:8753:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8753 |
| legacy:app.py:8758:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8758 |
| legacy:app.py:8773:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:8773 |
| legacy:app.py:8886:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:8886 |
| legacy:app.py:9005:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:9005 |
| legacy:app.py:9189:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:9189 |
| legacy:app.py:9197:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:9197 |
| legacy:app.py:9223:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:9223 |
| legacy:app.py:9234:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:9234 |
| legacy:app.py:9237:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:9237 |
| legacy:app.py:9246:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:9246 |
| legacy:app.py:9272:number_input | legacy:number_input / service:legacy | legacy.token / Streamlit session data | app.py:9272 |
| legacy:app.py:9284:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:9284 |
| legacy:app.py:9288:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:9288 |
| legacy:app.py:9728:selectbox | legacy:selectbox / service:legacy | legacy.token / Streamlit session data | app.py:9728 |
| legacy:app.py:9779:radio | legacy:radio / service:legacy | legacy.token / Streamlit session data | app.py:9779 |
| legacy:app.py:9799:checkbox | legacy:checkbox / service:legacy | legacy.token / Streamlit session data | app.py:9799 |
| legacy:app.py:9801:slider | legacy:slider / service:legacy | legacy.token / Streamlit session data | app.py:9801 |
| legacy:app.py:9816:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:9816 |
| legacy:app.py:9820:button | legacy:button / service:legacy | legacy.token / Streamlit session data | app.py:9820 |

## page

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| page:embedded:/ | ui:embedded:/ / service:platform | ui.page / UI navigation only | apps/embedded/app/page.tsx:1 |
| page:embedded:/account | ui:embedded:/account / service:platform | account.team / current Account/membership/confirmed capacity | apps/embedded/app/account/page.tsx:1 |
| page:embedded:/admin | ui:embedded:/admin / service:admin | ui.admin / UI navigation only | apps/embedded/app/admin/page.tsx:1 |
| page:embedded:/admin/demo-campaigns | ui:embedded:/admin/demo-campaigns / service:platform | demo.admin / campaign policy | apps/embedded/app/admin/demo-campaigns/page.tsx:1 |
| page:embedded:/admin/logs | ui:embedded:/admin/logs / service:admin/logs | ui.admin / UI navigation only | apps/embedded/app/admin/logs/page.tsx:1 |
| page:embedded:/admin/progress | ui:embedded:/admin/progress / service:admin/progress | ui.admin / UI navigation only | apps/embedded/app/admin/progress/page.tsx:1 |
| page:embedded:/admin/research | ui:embedded:/admin/research / service:admin/research | ui.admin / Current Account research cabinet UI | apps/embedded/app/admin/research/page.tsx:1 |
| page:embedded:/admin/resources | ui:embedded:/admin/resources / service:platform | admin.resources / Account resource policy/budgets/credit | apps/embedded/app/admin/resources/page.tsx:1 |
| page:embedded:/analytics/ts-analysis | ui:embedded:/analytics/ts-analysis / service:analytics/ts-analysis | ui.page / UI navigation only | apps/embedded/app/analytics/ts-analysis/page.tsx:1 |
| page:embedded:/demo | ui:embedded:/demo / service:platform | demo.entry / private demo grant | apps/embedded/app/demo/page.tsx:1 |
| page:embedded:/eda | ui:embedded:/eda / scientific:eda | ui.page / UI navigation only | apps/embedded/app/eda/page.tsx:1 |
| page:embedded:/forecasting | ui:embedded:/forecasting / scientific:forecasting | ui.page / UI navigation only | apps/embedded/app/forecasting/page.tsx:1 |
| page:embedded:/login | ui:embedded:/login / service:platform | ui.login / personal login UI | apps/embedded/app/login/page.tsx:1 |
| page:embedded:/modeling | ui:embedded:/modeling / scientific:modeling | ui.page / UI navigation only | apps/embedded/app/modeling/page.tsx:1 |
| page:embedded:/navigator | ui:embedded:/navigator / service:navigator | ui.page / UI navigation only | apps/embedded/app/navigator/page.tsx:1 |
| page:embedded:/preprocessing | ui:embedded:/preprocessing / scientific:preprocessing | ui.page / UI navigation only | apps/embedded/app/preprocessing/page.tsx:1 |
| page:embedded:/tasks | ui:embedded:/tasks / service:tasks | ui.page / UI navigation only | apps/embedded/app/tasks/page.tsx:1 |
| page:embedded:/upload | ui:embedded:/upload / scientific:upload | ui.page / UI navigation only | apps/embedded/app/upload/page.tsx:1 |
| page:embedded:/validation | ui:embedded:/validation / scientific:validation | ui.page / UI navigation only | apps/embedded/app/validation/page.tsx:1 |
| page:standalone:/ | ui:standalone:/ / service:platform | ui.page / UI navigation only | apps/standalone/app/page.tsx:1 |
| page:standalone:/account | ui:standalone:/account / service:platform | account.team / current Account/membership/confirmed capacity | apps/standalone/app/account/page.tsx:1 |
| page:standalone:/admin | ui:standalone:/admin / service:admin | ui.admin / UI navigation only | apps/standalone/app/admin/page.tsx:1 |
| page:standalone:/admin/demo-campaigns | ui:standalone:/admin/demo-campaigns / service:platform | demo.admin / campaign policy | apps/standalone/app/admin/demo-campaigns/page.tsx:1 |
| page:standalone:/admin/logs | ui:standalone:/admin/logs / service:admin/logs | ui.admin / UI navigation only | apps/standalone/app/admin/logs/page.tsx:1 |
| page:standalone:/admin/progress | ui:standalone:/admin/progress / service:admin/progress | ui.admin / UI navigation only | apps/standalone/app/admin/progress/page.tsx:1 |
| page:standalone:/admin/research | ui:standalone:/admin/research / service:admin/research | ui.admin / Current Account research cabinet UI | apps/standalone/app/admin/research/page.tsx:1 |
| page:standalone:/admin/resources | ui:standalone:/admin/resources / service:platform | admin.resources / Account resource policy/budgets/credit | apps/standalone/app/admin/resources/page.tsx:1 |
| page:standalone:/dashboard | ui:standalone:/dashboard / service:dashboard | ui.page / UI navigation only | apps/standalone/app/dashboard/page.tsx:1 |
| page:standalone:/dashboard/ts-analysis | ui:standalone:/dashboard/ts-analysis / service:dashboard/ts-analysis | ui.page / UI navigation only | apps/standalone/app/dashboard/ts-analysis/page.tsx:1 |
| page:standalone:/demo | ui:standalone:/demo / service:platform | demo.entry / private demo grant | apps/standalone/app/demo/page.tsx:1 |
| page:standalone:/documentation | ui:standalone:/documentation / service:documentation | ui.page / UI navigation only | apps/standalone/app/documentation/page.tsx:1 |
| page:standalone:/eda | ui:standalone:/eda / scientific:eda | ui.page / UI navigation only | apps/standalone/app/eda/page.tsx:1 |
| page:standalone:/education | ui:standalone:/education / service:education | ui.page / UI navigation only | apps/standalone/app/education/page.tsx:1 |
| page:standalone:/forecasting | ui:standalone:/forecasting / scientific:forecasting | ui.page / UI navigation only | apps/standalone/app/forecasting/page.tsx:1 |
| page:standalone:/login | ui:standalone:/login / service:platform | ui.login / personal login UI | apps/standalone/app/login/page.tsx:1 |
| page:standalone:/modeling | ui:standalone:/modeling / scientific:modeling | ui.page / UI navigation only | apps/standalone/app/modeling/page.tsx:1 |
| page:standalone:/navigator | ui:standalone:/navigator / service:navigator | ui.page / UI navigation only | apps/standalone/app/navigator/page.tsx:1 |
| page:standalone:/preprocessing | ui:standalone:/preprocessing / scientific:preprocessing | ui.page / UI navigation only | apps/standalone/app/preprocessing/page.tsx:1 |
| page:standalone:/pricing | ui:standalone:/pricing / service:platform | ui.page / UI navigation only | apps/standalone/app/pricing/page.tsx:1 |
| page:standalone:/tasks | ui:standalone:/tasks / service:tasks | ui.page / UI navigation only | apps/standalone/app/tasks/page.tsx:1 |
| page:standalone:/tasks/causes | ui:standalone:/tasks/causes / application:causal | ui.page / UI navigation only | apps/standalone/app/tasks/causes/page.tsx:1 |
| page:standalone:/tasks/decisions | ui:standalone:/tasks/decisions / application:decision | ui.page / UI navigation only | apps/standalone/app/tasks/decisions/page.tsx:1 |
| page:standalone:/tasks/monitoring | ui:standalone:/tasks/monitoring / application:monitoring | ui.page / UI navigation only | apps/standalone/app/tasks/monitoring/page.tsx:1 |
| page:standalone:/tasks/scenarios | ui:standalone:/tasks/scenarios / application:scenario | ui.page / UI navigation only | apps/standalone/app/tasks/scenarios/page.tsx:1 |
| page:standalone:/upload | ui:standalone:/upload / scientific:upload | ui.page / UI navigation only | apps/standalone/app/upload/page.tsx:1 |
| page:standalone:/validation | ui:standalone:/validation / scientific:validation | ui.page / UI navigation only | apps/standalone/app/validation/page.tsx:1 |

## proxy

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| proxy:embedded:/api/v1/:path* | proxy:embedded / service:transport | proxy.transport / forwarded HTTP request | apps/embedded/app/api/v1/[...path]/route.ts:1 |
| proxy:standalone:/api/v1/:path* | proxy:standalone / service:transport | proxy.transport / forwarded HTTP request | apps/standalone/app/api/v1/[...path]/route.ts:1 |

## renderer

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| renderer:GET:/healthz | renderer:/healthz / service:documentation | public.metadata / frozen print payload / PNG output | apps/print-renderer/src/server.ts:331 |
| renderer:GET:/readyz | renderer:/readyz / service:documentation | renderer.service / frozen print payload / PNG output | apps/print-renderer/src/server.ts:335 |
| renderer:POST:/v1/render | renderer:/v1/render / service:documentation | renderer.service / frozen print payload / PNG output | apps/print-renderer/src/server.ts:352 |
| renderer:POST:/v1/smoke | renderer:/v1/smoke / service:documentation | renderer.service / frozen print payload / PNG output | apps/print-renderer/src/server.ts:356 |

## static_asset

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| asset:standalone:/logo_TS.png | public.asset / service:platform | public.metadata / public static logo | apps/standalone/next.config.mjs:1 |

## storage

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| auth.team.schema | auth.team.schema / service:platform | account.team.operator / auth schema versions and team tables | apps/api/accounts/team_migrations.py:20 |
| compute.cache | compute.cache / service:platform | compute.calibrated / current-authority signed content-addressed compute result replay | apps/api/billing/compute_cache.py:46 |
| demo.lifecycle.cleanup | demo.lifecycle.cleanup / service:platform | demo.entry / private demo authority | apps/api/authentication/demo_cleanup.py:14 |
| demo.lifecycle.schema | demo.lifecycle.schema / service:platform | demo.entry / private demo authority | apps/api/authentication/demo_lifecycle_migrations.py:18 |
| storage:admin.resources.0038 | storage:admin.resources.0038 / service:platform | admin.resources / Account resource allocation | apps/api/migrations/0038_admin_resources.sql:1 |
| storage:admin.resources.0039 | storage:admin.resources.0039 / service:platform | admin.resources / Account resource allocation | apps/api/migrations/0039_resource_unlimited.sql:1 |
| storage:admin.resources.0042 | storage:admin.resources.0042 / service:platform | admin.resources / Immutable worker removal tombstones and command receipts; financial history retained | apps/api/migrations/0042_admin_worker_deletions.sql:1 |
| storage:admin.resources.0043 | storage:admin.resources.0043 / service:platform | admin.resources / Immutable administrative hold decisions linked to worker removal, reservation, actor and command receipt | apps/api/migrations/0043_admin_hold_decisions.sql:2 |
| storage:artifacts | storage:artifacts / service:storage | storage.internal / snapshot/artifact/rendition bytes | apps/api/artifact_store.py:321 |
| storage:auth.accounts | auth.repository.account / service:platform | auth.storage / Account/tenant/membership/versions | apps/api/accounts/repository.py:6 |
| storage:auth.billing | storage:auth.billing / service:platform | billing.provider / durable provider authority / immutable quote / included allocation | apps/api/billing/subscription_migrations.py:20 |
| storage:auth.demo | storage:auth.demo / service:platform | demo.entry / private demo authority | apps/api/authentication/demo_migrations.py:36 |
| storage:auth.identities | auth.repository.identity / service:platform | auth.storage / Identity/external issuer-sub mapping | apps/api/authentication/repository.py:8 |
| storage:auth.mfa | storage:auth.mfa / service:platform | auth.storage / MFA durable authority / operator-only singleton bootstrap | apps/api/authentication/mfa.py:68 |
| storage:auth.sessions | auth.session.authority / service:platform | auth.storage / auth session authority or audit delivery | apps/api/authentication/sessions.py:68 |
| storage:billing.job_outbox | storage:billing.job_outbox / service:platform | billing.authority / Account-scoped resource reservation / ledger / transactional job intent | apps/api/billing/coordinator.py:260 |
| storage:billing.ledger | storage:billing.ledger / service:platform | billing.authority / Account-scoped resource reservation / ledger / transactional job intent | apps/api/billing/coordinator.py:236 |
| storage:datasets | storage:datasets / service:storage | storage.internal / uploads + per-run source provenance + checkpoints | apps/api/research_runs.py:3048 |
| storage:db.load | storage:db.load / scientific:upload | storage.internal / SQL and remote/local DB data | app/data/db_guard.py:352 |
| storage:db.probe | storage:db.probe / scientific:upload | storage.internal / user-supplied DB host/port/path/credentials | app/data/file_loader.py:60 |
| storage:rule_templates | storage:rule_templates / scientific:validation | storage.internal / server rules YAML + shared overrides | apps/api/routers/public.py:81 |
| storage:run.restore | storage:run.restore / service:platform | storage.internal / raw file restore; typed durable research workspace; immutable logical-deletion receipt | apps/api/routers/progress.py:1508 |

## task_alias

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| task_alias:/tasks/causes | application:causes / application:causal | task.alias / task route | packages/ui/lib/task-stops.ts:90 |
| task_alias:/tasks/decisions | application:decisions / application:decision | task.alias / task route | packages/ui/lib/task-stops.ts:103 |
| task_alias:/tasks/monitoring | application:monitoring / application:monitoring | task.alias / task route | packages/ui/lib/task-stops.ts:116 |
| task_alias:/tasks/scenarios | application:scenarios / application:scenario | task.alias / task route | packages/ui/lib/task-stops.ts:73 |

## transport

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| transport:cors-preflight | transport:cors-preflight / service:transport | cors.transport / CORS preflight metadata | apps/api/main.py:199 |
| transport:renderer-unix-http | renderer.ipc / service:platform | renderer.ipc / isolated PNG renderer socket | apps/api/png_renderer_client.py:1 |
| transport:streamlit-runtime | transport:streamlit-runtime / service:legacy | legacy.token / Streamlit websocket/uploads/download transport | app.py:1 |

## worker

| ID / метод и путь | Operation / stage | Policy / resource | Источник |
|---|---|---|---|
| compute.runtime | compute.runtime / service:platform | compute.calibrated / protected PELT/tuning isolated runtime | apps/api/billing/compute_runtime.py:183 |
| execution:worker.subprocess | execution:worker.subprocess / service:platform | worker.authority / bounded pure child process; no database or service credential | apps/api/workers/process.py:123 |
| worker:apps/api/authentication/demo_sweeper.py:47 | apps/api/authentication/demo_sweeper.py:run / service:platform | compute.calibrated / independent physical wall deadline and aggregate Linux process-group RSS | apps/api/authentication/demo_sweeper.py:47 |
| worker:apps/api/authentication/ops_sweeper.py:104 | apps/api/authentication/ops_sweeper.py:run / service:platform | auth.ops_delivery / mandatory audit outbox, revocation ledger retention, and first-trial admin email delivery | apps/api/authentication/ops_sweeper.py:104 |
| worker:apps/api/delivery_worker.py:182 | apps/api/delivery_worker.py:self._loop / service:platform | worker.authority / queued operation | apps/api/delivery_worker.py:182 |
| worker:apps/api/document_render_worker.py:731 | apps/api/document_render_worker.py:run / service:platform | worker.authority / authorized frozen print input | apps/api/document_render_worker.py:731 |
| worker:apps/api/document_render_worker.py:768 | apps/api/document_render_worker.py:target / service:platform | worker.authority / queued operation | apps/api/document_render_worker.py:768 |
| worker:apps/api/document_render_worker.py:790 | apps/api/document_render_worker.py:self._loop / service:platform | worker.authority / queued operation | apps/api/document_render_worker.py:790 |
| worker:apps/api/png_renderer_client.py:505 | apps/api/png_renderer_client.py:watch / service:platform | renderer.ipc / request-owned IPC connection | apps/api/png_renderer_client.py:505 |
| worker:apps/api/workers/process.py:176 | apps/api/workers/process.py:supervise / service:platform | compute.calibrated / independent physical wall deadline and aggregate Linux process-group RSS | apps/api/workers/process.py:176 |
| worker:delivery.run_once | worker:delivery.run_once / service:platform | worker.authority / delivery outbox; research runs; checkpoint files | apps/api/delivery_worker.py:118 |
| worker:document.process | worker:document.process / service:documentation | worker.authority / render job; snapshot; rendition | apps/api/document_render_worker.py:384 |
| worker:document.system_snapshot | worker:document.system_snapshot / service:documentation | worker.authority / durable snapshot bytes | apps/api/document_render_worker.py:170 |

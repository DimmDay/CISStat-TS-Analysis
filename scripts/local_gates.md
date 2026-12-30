# PA-13 — решения по удержаниям (30.12.2026)

База 0d11c68. Один новый named ADMIN/MFA POST hold-decision и аддитивная0043;
обновлены AUTH00/01/proxy/ARP08 и отдельный PA13 review без переписывания frozen PA08/11/12.
Native admin-resources-postgres обязательно включает test_admin_hold_decisions.py:
CU0, release/charge/accrued floor, CAS/replay/concurrency, audit rollback,
late result/stop и immutable receipt. Локальный helper scripts/pa13/run_postgres.py --full
создаёт disposable loopback PG; production DSN ему не передаётся.
Полные штатные гейты сохраняются. Профиль: admin-resources, auth19, auth06,
auth01, auth00, pgv-png-overflow, personal-account, jest. Сборки обеих оболочек,
затем scripts/pa13/verify_ui.cjs (fixture browser; native отдельно).
Журнал — python scripts/pa13/append_worklog.py. После review staging manifest
scripts/pa13/files.txt и отдельно worklog/worklog16.md; AUTH00 INDEX до commit,
--auth00-target head после. Новые API/web и обязательная0043 внутри coherent
release по docs/pa13/vm-release.md. Автоматического release/Actions агент не делает.

# PA-10 — подтверждение удаления и обновления списка (29.12.2026)

База a936b7fd2438f6352787fffad7a64a9ab5afc407. DELETE200 подтверждает
серверную запись; диалог остаётся до явного закрытия и различает проверку
списка, успех, ошибку и stale read. Проверить список — только GET; принятый
DELETE из этого диалога не повторяется. 20 — размер страницы, не лимит удаления.
Runtime API/DTO/SQL/guards не меняются, route delta пуст (298/302/694).

Jest подхватывает новые регрессии pa05-runs. После обеих Next builds:
CISSTAT_TEST_CHROMIUM_PATH на локальный Chromium, node scripts/pa10/verify_ui.cjs.
8 сценариев на двух оболочках, 320/1440, light/dark: 23→0, заполнение страницы,
видимая квитанция, failed/stale перечитывание без повторного DELETE, genuine409.
Это browser fixtures; отдельно реальные PostgreSQL tests:
python scripts/pa09/run_postgres.py и python scripts/pa07/run_postgres.py.
Новых обязательных зависимостей/CI jobs нет. Сохраняется полный обычный регламент.
Targeted gates: auth19, auth06, admin-resources, pgv-png-overflow и auth00.

Журнал дополняется python scripts/pa10/append_worklog.py. После review:
git add --pathspec-from-file=scripts/pa10/files.txt, затем
python scripts/local_gates.py --only auth00 --skip-install --staging-manifest scripts/pa10/files.txt.
После commit — --auth00-target head. Для VM нужен новый web image;
coherent API/web/renderer release после зелёного CI: docs/pa10/vm-release.md.
Worker uncertain/holds не сбрасываются. Исследование с таким заданием
по-прежнему получает409; этот релиз не является recovery задания.

# PA-09 — удаление исследований без потери результата (28.12.2026)

База production/CI 09712b7080e2599ac6aab159171323b0042558fd. UI fix:
сохранение таблицы/диалога при same-context overview/auth refresh; видимый
409/403/unknown внутри подтверждения DELETE; запрет uncertain replay.
Backend, API/DTO/SQL/права не меняются. Маршруты прежние:298/302/694.
AUTH00 обновлён по fingerprints/review, route entries прежние.

Jest подхватывает pa05-runs и pa08-admin-research regressions. Native auth19
автоматически включает test_auth19_pa09_delete.py (23→20→0, ADMIN/MFA/CSRF).
Отдельно: python scripts/pa09/run_postgres.py (dev pgserver, fresh loopback PG).
Browser после обеих builds: CISSTAT_TEST_CHROMIUM_PATH на Chromium,
node scripts/pa09/verify_ui.cjs — 8 синтетических built-page сценариев.
Targeted gates: auth19, auth06, admin-resources, pgv-png-overflow и auth00;
полный обычный local_gates/CI регламент сохраняется.

Журнал: python scripts/pa09/append_worklog.py. После review staging:
git add --pathspec-from-file=scripts/pa09/files.txt, затем
python scripts/local_gates.py --only auth00 --skip-install --staging-manifest scripts/pa09/files.txt.
После commit — --auth00-target head. Для VM нужен новый web image, штатный
coherent release трёх образов по docs/pa09/vm-release.md после CI.

# PA-08 — исследования администратора (28.12.2026)

База ca0c4c790151f8715ec39af03272108f5d505083. Ровно две новые UI-страницы
/admin/research (standalone/embedded); API остаётся 298, bindings 302,
entries 694. Closed route-delta lists и ARP08 entries pin обновлены явно;
SQL/wire/API registry/proxy без изменений. Новых ENV/миграций нет.

Существующий auth19 unit/native автоматически включает test_auth19_pa08_admin.py,
Jest — pa08-admin-research.test.tsx и обновлённый AdminHome.test.tsx.
Локальные targeted gates: auth19, auth06, auth07, personal-account,
admin-resources, pgv-png-overflow и auth00. Общий полный local_gates/CI
сохраняется. AUTH00 до commit проверяет явно подготовленный INDEX:
`git add --pathspec-from-file=scripts/pa08/files.txt`, затем
`python scripts/local_gates.py --only auth00 --skip-install --staging-manifest scripts/pa08/files.txt`.

Дополнительно: `python scripts/pa08/run_postgres.py` (необязательный pgserver,
только свежий loopback PostgreSQL, 2 обязательных ADMIN/MFA HTTP сценария без skips).
Браузер: обе Next builds, затем CISSTAT_TEST_CHROMIUM_PATH на локальный Chromium
и `node scripts/pa08/verify_ui.cjs`. Synthetic first-party browser fixtures не
заменяют реальный AuthN/SQL тест. Проверки в scripts/pa08/protocols/.

Worklog16 дополняется через `python scripts/pa08/append_worklog.py`.
VM — согласованный релиз трёх образов по docs/pa08/vm-release.md, после CI.

# PA-07 CIFIX — worklog16 и полный вывод гейтов (28.12.2026)

Журнал проекта ведётся в worklog/worklog16.md. Удалена ошибочная ссылка
на worklog17 из reviewed_sources; операторский журнал не является входом
AUTH00 runtime/source policy. Проверки runtime/guard/catalog источников,
exact route delta, proxy и INDEX сохранены. AUTH11:173 прежних +3 новых
guarded routes; дополнительно пиннятся capabilities и browser-only binding.

Каждый gate сохраняет UTF-8 stdout/stderr и exit code в
logs/local_gates/<gate>.log. Ранее отдельный журнал создавался только для
AUTH00. Для missing reviewed source теперь явно различаются WORKTREE и INDEX;
ошибка WORKTREE не сопровождается предложением исправить её staging.

Перед commit: после review явно использовать manifest PA07, а не auth26:
`git add --pathspec-from-file=scripts/pa07/files.txt`, затем
`python scripts/local_gates.py --only auth00 --skip-install --staging-manifest scripts/pa07/files.txt`.
Опция меняет только подсказку; автоматического staging нет. После commit
проверяется --auth00-target head. Полный порядок в docs/pa07/cifix/README.md.

CIFIX не меняет runtime/API/DDL PA07, новых VM-пересборок сам по себе не требует.
Для исходной PA07 остаётся штатный coherent release после полного зелёного CI.

# PA-07 — исследования кабинета (28.12.2026)

Добавлены workspace save/restore и логическое удаление, spec_personal_account.md
§11.5. Ровно3 новых API: POST /v1/progress/runs/{run_id}/workspace,
POST /v1/progress/runs/{run_id}/workspace/restore, DELETE /v1/progress/runs/{run_id}.
AUTH00/01/policy/proxy и точные closed route-delta gates обновлены явно.
Миграция0041 добавочная; новые ENV не нужны. Runtime marker research.workspace/1
проверяется штатным release до/после stop и при rollback.

Существующий auth19 unit автоматически включает test_auth19_pa07_workspace.py;
существующий auth19-postgres/CI16/18 автоматически включает одноимённый native
модуль через discover (strict load_tests). Новых имён гейтов и workflow нет.
Jest автоматически включает регрессии pa05-runs и ProgressCheckpointBar.

Дополнительно локально, в disposable среде:
`python scripts/pa07/run_postgres.py` (нужен pgserver;15+ native SQL/HTTP,
без пропусков). Browser runner: `node scripts/pa07/verify_ui.cjs` после обеих
Next builds; задать CISSTAT_TEST_CHROMIUM_PATH на локальный Chromium и
CISSTAT_PA_STRICT_LAYOUT=1.84 сценария, реальные built pages с синтетическими
first-party ответами; эта проверка не заменяет native SQL/AuthN.

Гейты: auth19, auth09, auth13, auth00, auth01, auth06, admin-resources,
pgv-png-overflow и jest; обе Next production builds и renderer build.
Полный default local_gates/CI по регламенту тимлида сохраняется.
До локального commit проверять AUTH00 INDEX, после — HEAD; не объявлять
неизменённый HEAD эквивалентом ещё не закоммиченного изменения.

VM: только coherent release API/web/renderer, docs/pa07/vm-release.md.
После drain/stop перед apply выполнить scripts/pa07/migrate_vm.py из runbook.
После первого workspace/tombstone rollback на старый API блокируется.
Физический purge/возврат квот/сброс uncertain в эту поставку не входят.

# PA-02 — API и маршруты (23.12.2026)

База f3ef8169d5f9947166967cca8c9a841f78f84a39, spec_personal_account.md §14,
строка PA-02. HTTP-слой пользовательского чтения: два новых GET
`/v1/personal-account/overview` и `/v1/personal-account/runs` в новом
`apps/api/routers/personal_account.py` (router `SafeAuthRoute`,
response_model = PA-01 wire-модели). Query-параметры без FastAPI-ограничений:
валидация только в сервисе PA-01 — uniform 404 `invalid_request`
(limit 1..50/default 20, RUN_STATUSES, cursor ≤512), никогда 422-расщепление.
Указатель научной сессии — сырое чтение cookie `cisstat_session_id` без
`session_pointer`/`get_or_create` (GET не провиженит сессию). service() —
паттерн accounts/billing: override `app.state.personal_account_read_service` →
`PersonalAccountReadService(auth_access_store, run_store=get_research_run_store())`.
include_router добавлен в самый конец `apps/api/main.py` — `line_shifts=[]`
для существующих entries AUTH-00.

Карты: `access_registry.v1.json` + operation `account.personal.read`
(service/platform/external) и ровно 2 bindings `programmatic_api=false`
(§12.1); `policy_review.json` + policy `account.personal.read` и 2 reviewed
bindings (effects `["read"]`); PA-01 wire-модели добавлены в
`contract_openapi()`; регенерированы `inventory.py --write` (api 295,
entries 689), `generate_proxy_routes.py --write` (allowlist 295),
`auth01/generate.py --write` (generated TS + openapi.json). Фактическая дельта
подтверждена actual route check (`docs/pa02/route-review.json`): added ровно
2 GET, removed [], line shifts [].

Существующий `auth19` Linux/Windows подхватывает `test_auth19_pa02_http.py`
(поверхность/wiring/карты/denial-контракты, 20 unit-тестов) и обновлённую
оркестрацию `test_auth19_pa00_baseline.py` (PA-00+PA-01+PA-02 required
suites). Существующий `auth19-postgres` и CI PostgreSQL16/18 обязаны прогонять
прежний корпус AUTH19/ARP06, затем strict PA-00, PA-01 и новый strict PA-02
runner: `scripts/pa02/verify_postgres.py` — отсутствие DSN, skips, failures,
collection drift — не PASS. Описание гейтов в `scripts/local_gates.py`
обновлено, команды/флаги прежние.

Hotfix (23.12.2026, красные гейты на VM): (1) `pgv-png-overflow` и
`admin-resources` пиннили разрешённые добавки к inventory относительно старых
баз — 2 маршрута PA-02 внесены в их reviewed-списки явно (другие правки
списков запрещены: «unexpected_added» по-прежнему красит гейт); (2) denial
HTTP-маршрутов PA-02 вычислялся ПОСЛЕ конструирования `service(request)` —
на хосте без `DATABASE_URL` конструктор `PostgresAccessStore.from_env()`
бросал `AuthStoreUnavailable` и запрос с API-ключом получал 503
`auth_authority_unavailable` вместо 401 `invalid_credential` (в песочнице
дефект маскировался заданным `DATABASE_URL`); порядок исправлен на
entry-first на обоих GET (denial до конструирования любых сторов), добавлен
regression-lock unit-тест (patch `from_env` → AssertionError, ожидается 401).
Инкрементальная дельта AUTH-00: 1 entry (evidence.line `/runs` 49→54),
set entries/counts канонически неизменны; ARP-08 `inventory_entries_sha256`
обновлён документированным review. Подтверждение: `auth19` unit 81 PASS без
`DATABASE_URL` и с ним; нативная цепочка `--suite auth19` exit 0
(AUTH19/ARP06 62 + PA-00 14 + PA-01 16 + PA-02 11); оба route-гейта,
auth00/auth01/auth06/arp08 --check — PASS (`scripts/pa02/protocols/
hotfix-evidence.txt`).

Hotfix 2 (23.12.2026, повторный красный прогон на VM): `run_gate` останавливает
гейт на первом упавшем шаге, поэтому в hotfix 1 верифицировались не те шаги —
реально красными были unittest-шаг `pgv-png-overflow` и
`scripts/arp04/check_routes.py` (шаг 5 `admin-resources`); `scripts/arp05/
check_routes.py` (шаг 6) не выполнялся ни в одном VM-прогоне. Исправлено:
`arp04`/`arp05` — reviewed-дельты расширены теми же 2 GET PA-02
(`PA02_READ`, semantic-пины не тронуты); синтетические fixture-тесты
`test_pgv_overflow_route_delta.py` (5→7 добавок) и `test_arp05_profile.py`
(expected added = sorted([ADDED, *PA02_READ])) синхронизированы с
reviewed-множеством. Entries канонически не менялись — ARP-08 пин не трогаем;
отпечатки inventory обновлены ровно 4 источников, `--check` PASS.
Верификация по каждому шагу гейта отдельно (не только по скрипту из
сообщения падения): pgv-png-overflow 16 unittest + check_routes (7) PASS;
admin-resources 71 unittest + admin_resources/arp01/arp04/arp05/arp08 —
PASS; auth19 unit 81 PASS. Протокол `scripts/pa02/protocols/
hotfix02-evidence.txt`.

После review/staging: `python scripts/local_gates.py --only auth19,auth00,auth01,auth06 --skip-install`.
С disposable DSN: `python scripts/local_gates.py --only auth19-postgres --skip-install`.
Optional local loopback cluster: `python scripts/pa02/run_local_postgres.py --suite pa02`
(нужен pgserver) либо `--suite auth19` для полной цепочки. Отдельный evidence:
`python scripts/pa02/run_local_postgres.py --suite pa02 --out pa02-native.json`.
Runtime-модули API изменены (новый router-модуль), поэтому для VM после
зелёного CI действует штатный coherent-релиз по
regular_release/08_december_2026.md. Существующие endpoints/ADMIN-маршруты
поведенчески не менялись; новых DDL/ENV нет.

# PA-01 — контракты пользовательского чтения (23.12.2026)

База 89006f60c3ec0f7cd5c0c4ae29673b180e70cf89, spec_personal_account.md §14,
строка PA-01. Сервисный слой DTO `personal_account.overview/1` и
`personal_account.runs/1`: каталог причин, семантика чисел (micro-CU
десятичные строки, состояния finite/unlimited/not_applicable/not_configured/
unavailable), privacy OWNER/MEMBER, no-touch readers (`_load(touch=False,
lock=False)` → один `read_snapshot()` READ ONLY REPEATABLE READ) и
account-scoped `list_runs_scoped` в Memory/Postgres stores (фильтр
owner_account_id/tenant_id и keyset `(last_active_at DESC, run_id DESC)` в
самом запросе, страница 20, максимум 50).

**Новых HTTP routes нет** — пакет `apps/api/personal_account` не регистрирует
ни одного роутера (unit-guard в `test_auth19_pa01_contracts.py`); карта
AUTH-00 entries/policies равна базе, обновлены только reviewed fingerprints.

Существующий `auth19` Linux/Windows подхватывает
`test_auth19_pa01_contracts.py` (wire/precision/reason/privacy/cursor/unit
контракты и contracts строгого runner-а). Существующий `auth19-postgres` и CI
PostgreSQL16/18 обязаны прогонять прежний корпус AUTH19/ARP06, затем strict
PA-00 и новый strict PA-01 runner: `scripts/pa01/verify_postgres.py` —
отсутствие DSN, skips, failures, collection drift — не PASS. Описание гейтов
в `scripts/local_gates.py` обновлено, команды/флаги прежние.

После review/staging: `python scripts/local_gates.py --only auth19,auth00,jest --skip-install`.
С disposable DSN: `python scripts/local_gates.py --only auth19-postgres --skip-install`.
Optional local loopback cluster: `python scripts/pa01/run_local_postgres.py --suite pa01`
(нужен pgserver) либо `--suite auth19` для полной цепочки. Отдельный evidence:
`python scripts/pa01/run_local_postgres.py --suite pa01 --out pa01-native.json`.
Runtime-модули изменены (новый пакет + additive метод store), поэтому для
VM после зелёного CI действует штатный coherent-релиз по
regular_release/08_december_2026.md; вызываемых поведенческих изменений
существующих endpoints нет. Jest/builds затронутых UI-файлов нет.

# PA-00 — baseline кабинета (22.12.2026)

База aeff3749815b2b48a6f998d4ed25180068645f7e. PA-00 не реализует кабинет,
новые endpoints и не исправляет наблюдаемые AUTH gaps. Каталог:
`tests/fixtures/pa00/baseline.json`; ADMIN UI fixture: `admin-ui.json` рядом.

Существующий `auth19` Linux/Windows подхватывает
`test_auth19_pa00_baseline.py` (strict runner/catalog contracts).
Существующий `auth19-postgres` и CI PostgreSQL16/18 обязательно запускают
прежний AUTH19/ARP06 корпус, затем отдельный strict PA00 runner. Все 14
наблюдений обязательны; empty/partial/skip/failure/mismatch — FAIL. Known gaps
явно маркируются, characterization PASS не означает их исправление.
`jest` автоматически включает `pa00-account-baseline.test.tsx` для двух
реальных Account page wrappers/ADMIN и прежних entry links.

После review/staging: `python scripts/local_gates.py --only auth19,auth00,jest --skip-install`.
С disposable DSN: `python scripts/local_gates.py --only auth19-postgres --skip-install`.
Полный default local_gates/CI нового SHA по регламенту тимлида сохраняется.
Безопасный optional local runner, создающий только новый loopback cluster:
`python scripts/pa00/run_local_postgres.py --suite auth19` (нужен pgserver).
Отдельный evidence JSON: `python scripts/pa00/run_local_postgres.py --out pa00-native.json`.
Wrapper не принимает production DSN. Сам strict runner требует явно заданный
`CISSTAT_AUTH_TEST_DSN` только disposable PostgreSQL; отсутствие DSN не skip.
Runtime source/route map unchanged; AUTH00 reviewed fingerprints обновлены
для тестов/runner/fixtures/gate docs. VM rebuild для PA-00 не нужен.

# PGV-SVIS — панель экспорта PNG (21.12.2026)

Существующий `svis-sheet` (Linux/Windows) уже запускает расширенный
`packages/ui/components/svis11-profile.test.tsx`: ровно два A4 варианта,
explicit selection/re-export, единый ряд, compact/disabled, modeling PDF/data
и отдельный ForecastExportMenu с прежними CSV/JSON ссылками. Полный `jest`
подхватывает его автоматически. Команды gates/workflows прежние.

Дополнительная настоящая CSS/DOM проверка, без API/VM и PNG certification:
`node scripts/pgv_svis_controls/verify_ui.cjs browser-report.json` при явно
заданном `CISSTAT_TEST_CHROMIUM_PATH`. Требуются установленные npm зависимости
и рабочий Chromium. Отсутствие браузера — FAIL. Скрипт проверяет 84 измерения:
320/768/1440px × light/dark × A4 portrait/landscape × семь вариантов controls;
нет переноса print row, прокрутка внутри узкой панели, contrast >=4.5:1.
Подробности и поставка: `docs/pgv-svis-controls/`. Роуты и backend unchanged;
AUTH00 обновляет reviewed fingerprints после проверки, записи карты прежние.

# SVIS — PNG активной вкладки Предобработки (15.12.2026)

Существующий `svis-validation-preprocessing` (Ubuntu/Windows workflow прежний)
включает HTTP корпус `tests.api.test_preprocessing_tabs`, UI переключения и
response binding, сборку renderer и `scripts/preprocessing_tabs/verify.py --check`.
Декларативный знаменатель `config/preprocessing_print_scenes.json`: 10 остановок,
46 вкладок. Verify создаёт источники реальным API на synthetic CSV, экспортирует
все вкладки без screen SVG, проверяет compiled SSR, честный empty и отрицательные
контроли числовых значений, неизвестной версии и потери companion panel.
Это не native PNG / VM-сертификат. Документация: `docs/preprocessing-tabs/`.

AUTH00 reviewed inputs дополнены новыми presenter/source/certification файлами.
Карта routes/policies прежняя. ARP08 reviewed evidence hash обновляется после
проверки лишь line-shift diff; HTTP/SQL baseline и verifier не ослабляются.

# ARP-08 — контракты и поставка (12.12.2026)

Default admin-resources дополнен tests.unit.test_arp08_delivery и read-only
`python scripts/arp08/verify.py --check`. Он проверяет фактический ASGI/proxy/
AUTH00, AUTH01 DTO/registry, ARP01 schemas/examples, exact wire семи admin
маршрутов со всеми32 referenced schemas и checksum40 старых SQL. Golden
docs/arp08/contract-baseline.json закреплён на8dc27b8; --check его не меняет.
Будущие осознанные HTTP/SQL изменения требуют отдельного review baseline.
Source hashes в AUTH00 обновляются вместе с review, не обходятся staging-ом.

После ZIP stage scripts/arp08/files.txt, затем
`python scripts/local_gates.py --only admin-resources,auth00,auth01,auth06 --skip-install`.
Strict native отдельно: `admin-resources-postgres,auth19-postgres` на disposable
DB; CI PG16/18 и Windows сохранены. Пакет/VM-приёмка: docs/arp08/vm.md.
PASS verifier не является production issue/readiness актом (vm_accepted=false).
Runtime/SQL не меняются, образам VM этой поставки rebuild не требуется.

---

# ARP-07 CIFIX01 — V01 fixture без pytest (12.12.2026)

Native unittest suite больше не импортирует pytest-набор PGV ради package
helper. `scripts/arp07/page_set_fixture.py` содержит одноцелевой V01 protocol
fixture без новых сторонних dependencies. Новый unit в существующем
`test_arp07_gate` запускает fresh Python subprocess с запретом imports pytest,
_pytest и прежних fixture suites; проверяет HTTP/PNG/page-set/frozen binding
трёх профилей настоящим API validator. Он выполняется существующим
`admin-resources` в CI contracts (включая Windows) без отдельной установки pytest.
Сами91 native tests и обязательный PostgreSQL16/18 matrix сохраняются.

После overlay stage `scripts/arp07/cifix01/files.txt`, затем
`python scripts/local_gates.py --only admin-resources,auth00 --skip-install`.
На disposable DB отдельно `admin-resources-postgres`; факт native не заменяется
unit PASS. Детали — `docs/arp07/cifix01.md`. Роуты/runtime/DDL/CI dependencies
не меняются, VM image rollout не нужен.

---

# ARP-07 — обязательный security/regression corpus (12.12.2026)

База `1d62a1472feae806b03eff016a33b839f62297d6`. Default `admin-resources`
включает `tests.unit.test_arp07_gate`: отсутствие нового native-корпуса,
пустой/пропущенный/упавший результат либо отсутствие disposable DSN не PASS.
`admin-resources-postgres` требует восемь непустых suites, включая
`test_arp07_regressions.py`. Существующий CI `admin_resources.yml` выполняет
тот же runner на PostgreSQL16/18; native evidence запускается отдельно от unit/UI.

Новый корпус проверяет expired trial→diagnostics→edit→preview→issue→login→upload→
EDA→PNG ready/download, immutable history/spent, Origin/CSRF/MFA/API-key boundary,
replay/CAS, двух named ADMIN, audit/late receipt rollback, конечные ресурсы,
MULTI, session/key policy refresh и worker publication fence. PNG transport —
protocol double; SSR/pixels/sandbox и полная PGV13/14 certification не заявляются.

После review: `git add --pathspec-from-file=scripts/arp07/files.txt`, затем
`python scripts/local_gates.py --only admin-resources,auth00,auth01,auth04,auth05,auth06,auth07,auth19,rules --skip-install`.
Native на disposable DB:
`python scripts/local_gates.py --only admin-resources-postgres,auth19-postgres --skip-install`.
Полный CI/local_gates по регламенту тимлида сохраняется. Роуты/DTO/proxy и runtime
не меняются; для test/docs-only поставки отдельный VM image rollout не нужен.

---

# ARP-04 HOTFIX01 (11.12.2026)

admin-resources: preflight fixture проверяет native/Windows пути без hardcoded
Unix argv; route-delta reader явно UTF-8 с cp1251/cp1252 regression. AUTH07:
FakeStore различает absent optional schema table и absent schema version row;
production fail-closed checks сохранены. Gate selection/команды не меняются.
После overlay ZIP: stage scripts/arp04/hotfix01/files.txt; затем
`python scripts/local_gates.py --only "admin-resources,auth07,auth00" --skip-install`.
Полный прогон перед commit/push остаётся обязательным. Детали:
docs/arp04_hotfix01.md. Новых HTTP routes/DDL/VM действий в этой поправке нет.

---

# ARP-04, база241087c

`admin-resources` дополнен test_arp04_resources и exact route-delta check;
strict native runner теперь требует все6 suites, включая ARP-04, без skips.
Реальный PostgreSQL проверяет expired trial→new period→login→upload, положительный
CU admission, source capacity/approval, immutable history, audit rollback,
renewal/CAS/replay/concurrency и uncertain holds. CI PostgreSQL16/18 вызывает тот
же strict runner. Native требует disposable DSN и не считается выполненным
одним default gate. Локальный TCP-only fixture runner опционален (pgserver),
production DSN в нём не используется.

Роуты: +POST /v1/admin/resources/access-preview (READ preview); existing lifecycle
получил edit/issue, изменения resource/admission явно reviewed. Historical PGV
allowlists расширены только точным новым путём, unknown/missing/removal guards
сохранены. Полная паритетная карта: AUTH00; OpenAPI/TS: AUTH01; proxy: AUTH06.

После распаковки: `git add --pathspec-from-file=scripts/arp04/files.txt`, затем
`python scripts/local_gates.py --skip-install`; с disposable PG — отдельно
`python scripts/local_gates.py --only admin-resources-postgres --skip-install`.
Две оболочки: `npm run build:all`. VM: docs/arp04_resources_vm.md, explicit0040,
coherent3image release, совместимый rollback перед activation, без новых секретов.

---

# Локальные гейты перед передачей в GitHub

## ARP-03 lifecycle (11.12.2026)

База cd792e1. admin-resources дополнен tests.unit.test_arp03_lifecycle,
AccountLifecycleControls UI и lifecycle proxy regression. Native runner требует
пять непустых suites включая test_arp03_lifecycle.py, отсутствие/skip — FAIL.
Проверяются named MFA/Origin/CSRF, target/Account/Identity CAS, MULTI, replay,
конкурентные команды, audit rollback, terminal SID fencing, locked wallet,
expiry preservation и отказ issue_access до ARP-04 без CU/deadline mutations.

AUTH00/01 и proxy allowlist включают ровно POST /v1/admin/resources/lifecycle;
PGV exact route additions обновлены без ослабления drift checks. Новый UI —
не научный render-site; обязательный coverage oracle остаётся в обоих gates.
Staging: `git add --pathspec-from-file=scripts/arp03/files.txt`. Затем
`python scripts/local_gates.py --only "admin-resources,pgv-png-overflow,auth00,auth01,jest" --skip-install`.
Native: `python scripts/local_gates.py --only admin-resources-postgres --skip-install`
на disposable CISSTAT_AUTH_TEST_DSN. Build обеих оболочек: `npm run build:all`.
VM — полный coherent release по docs/arp03_lifecycle_vm.md; SQL/ENV/secrets нет.


## ARP-02 CI repair: PGV route delta и coverage (10.12.2026)

База a6595f7. Два сбоя воспроизводятся на Linux без смены окружения:
PGV PNG overflow сравнивал routes с98e8018, но explicit reviewed additions
не содержали POST /v1/admin/resources/diagnostics; PGV00 html-table scan
видел AccountDiagnostics.tsx, но ops_admin exclusion и JSON-твин не были
обновлены. Это пропущенные интеграционные классификации ARP-02.

check_routes сохраняет exact additions, запрет removals и все прежние
semantic-field guards. Unknown/missing addition/removal/old-policy changes
проверяются tests.unit.test_pgv_overflow_route_delta в pgv-png-overflow.
AccountDiagnostics включён точным pathname в существующее ops_admin
исключение с причиной ARP-02. Научные92 sites/12 exclusion groups прежние;
сканер, denominator и CERT unknown-site refusal не ослаблены. TS/JSON parity
перегенерирована scripts/pgv00/export_registry.ts.

Coverage oracle дополнительно запускается в targeted pgv-png-overflow и
admin-resources, чтобы новый admin table не проходил только узкие UI tests.
Существующие CI workflows используют те же gates, полный jest также проверен.
AUTH00 inventory fingerprints обновлены; новых/изменённых API routes в этой
корректирующей поставке нет. Runtime/DDL/transport/financial behavior прежние.

После review/staging файлов поставки:
`python scripts/local_gates.py --only pgv-png-overflow,admin-resources,jest,auth00 --skip-install`.
В native PowerShell quoted --only list также допустим. Перед AUTH00 нужен
INDEX с этими файлами: `git add --pathspec-from-file=scripts/arp02_ci_fix/files.txt`.
Специальные настройки/переустановка нового ПК для этих двух сбоев не нужны.
Эта поставка не требует отдельной VM операции; ещё не развёрнутый ARP-02
включает её в обычный новый committed coherent image release.

## ARP-02: администраторская диагностика и UX (10.12.2026)

База6f12b51. Default `admin-resources`: новые unit test_arp02_diagnostics и
Jest AccountDiagnostics.test.tsx плюс расширенный AdminResources.test.tsx.
Native admin-resources-postgres требует четвёртую непустую suite
`test_arp02_diagnostics.py`; отсутствие любой обязательной suite/DSN/skip
не считается PASS. Прежние ARP-00/01/quota/wallet/uncertain проверки остаются.
Новых dependencies/workflows не требуется: admin_resources.yml выполняет
оба гейта. Дополнительно проверены native auth04 sessions и auth19 email/OIDC.

Новый read-only POST /v1/admin/resources/diagnostics: named session/MFA,
Origin/CSRF, target membership binding, independent RO/RR snapshot. Новый
status/expiry UI сохраняет write guards/CAS/replay, трактует NULL/0/план и
expired CU раздельно, показывает МСК/UTC, сохраняет inactive selection и
отбрасывает запоздавшие StrictMode ответы. Mutation и session touch без
locks явно запрещены; default writer locks прежние. Tests include VM-case
10/10 через настоящие postings/claims без UPDATE spent, revoked/suspended,
parent inactive, locked wallet, PG write refusal/concurrent snapshot и
revoked MFA. Actual API/registry/proxy/OpenAPI parity обновлены (один route).

После staging: `python scripts/local_gates.py --only admin-resources,auth00,auth01 --skip-install`.
Native: `python scripts/local_gates.py --only admin-resources-postgres --skip-install`
на disposable CISSTAT_AUTH_TEST_DSN. Build обеих оболочек: `npm run build:all`.
VM: docs/arp02_admin_diagnostics_vm.md и полный штатный coherent release;
DDL0040/новые secrets/ENV не нужны. Новая модель периода не активируется.

## ARP-01: контракт персонального профиля и нового периода (10.12.2026)

Поверх fa06b78 + ARP-00, с production-результатом ARP-00 из чата. В default
`admin-resources` добавлены `tests.unit.test_arp01_contract` и
`python scripts/arp01/check_contract.py --check` (strict DTO/parser, pure
planning, schema/examples parity). `admin-resources-postgres` теперь требует
три непустые suite: прежнюю admin resources, ARP-00 и
`test_arp01_schema_constraints.py`. Отсутствие любой suite/DSN/skips — FAIL.
Существующий CI admin_resources.yml подхватывает обе проверки; dependencies
и gates не ослаблены. Номер0040 только запланирован, DDL не выполняется.

Проверяются nullable inheritance против omission/0, total cap20/spent10,
expired CU exclusion, integer micro-CU, явный finite funding с versions и
полным покрытием окна/месяцев, MULTI ack, статусы/finance/quiescence/CAS,
безопасные JSON/serializer errors, UTC/digest, границы period/year/month.
Native proof сохраняет старые unique account/grant и immutable scope/trial/
lot guards; новых периодов в БД не создаёт. Build: py_compile и
`check_contract.py --check`. Новые HTTP маршруты/TS DTO не добавляются,
AUTH00 fingerprints обновляются после review контракта/ADR/fixtures/tools.
После staging: `python scripts/local_gates.py --only admin-resources,auth00 --skip-install`.
Native: `python scripts/local_gates.py --only admin-resources-postgres --skip-install`
только на disposable PG. ADR: docs/arp01/adr_individual_access.md.
VM restart/build/migration для contract-only поставки не требуются.

## ARP-00: диагностика Account без записи (10.12.2026)

База `fa06b78`. Существующий default `admin-resources` включает
`tests.unit.test_arp00_diagnostics`; `admin-resources-postgres` включает
`tests/integration/test_arp00_diagnostics.py` вместе с прежними ресурсными
регрессиями. Native runner требует disposable `CISSTAT_AUTH_TEST_DSN`;
пустая suite, skip или отсутствие БД не являются PASS. CI jobs остаются
`admin_resources.yml` (unit Ubuntu/Windows, PG16/18). Новых зависимостей нет.

Проверяются безопасные CLI-отказы, точные границы UTC/expiry, полный
READ ONLY REPEATABLE READ снимок истёкшего trial без изменения любой строки,
вход отдельно от grant/wallet, explicit Account selection, revoked/suspended,
неоднозначный и unverified email, wallet/budget ограничения, отсутствие схемы,
конкурентное изменение и запрет UPDATE в reader. Native stdin smoke в public
schema проверяет запуск pulled-скрипта в существующем API-окружении.
Сборочная проверка — py_compile и CLI --help; фронтенд/runtime не меняются.
После staging: `python scripts/local_gates.py --only admin-resources,auth00 --skip-install`.
Native: `python scripts/local_gates.py --only admin-resources-postgres --skip-install`
только на disposable PG. VM: `docs/arp00_account_diagnostics.md` — read-only
команда через stdin без rebuild/restart/DDL. Роуты/registry/proxy прежние;
AUTH00 fingerprints обновляются после review операторского reader и гейтов.

## PGV-SVIS: response-bound экспорт ряда (08.12.2026)

База `1479ca4`. В default `svis-freeze` добавлен
`packages/ui/components/upload-panel-chart-refresh.test.tsx`: экспорт
использует identity именно показанного ответа timeseries, сохраняет revision
0, блокируется при ошибке/неполных заголовках/ожидании преобразованного ряда.
Native finance-регрессии добавлены в существующий
`tests/integration/test_pgv_png_overflow.py`: реальный multipart OHLCV,
таблица типов → worker → Chromium → публикация → download; график принимает
identity ответа и отклоняет stale context/revision до создания job.
Они входят в прежний `pgv-png-overflow-native`, требующий disposable PG и
реального `CISSTAT_TEST_CHROMIUM_PATH`. Host-прогон не заменяет VM UDS и
final-image certification. Существующие guards и требования не ослаблены.

В default `pgv-png-overflow` добавлен `tests.unit.test_pgv_svis_transport`:
нет явного IPC/URL →503 renderer_transport_unconfigured до AUTH-13 admit,
без job/hold; explicit UDS/TCP допустимы, foreign account →404 первым,
Python D01–D12 не требуют container transport. В `pgv-png` проверяется
понятный текст обоих print-семейств. Существующий `pgv-png-postgres`
подхватывает реальный HTTP-тест no-job/no-reservation/no-posting и retry
после восстановления конфигурации. Fixture немедленного preview-export
передаёт выбранную дату в команде, как UI; отдельный context-changing
POST подтверждения даты не имитируется между показом и экспортом.
Protocol double этого набора отдаёт bound page-set/manifest/metadata;
native workflow и local_gates используют scripts/pgv_png_fix/requirements.txt
(включает pytest для существующего package fixture). Два native overflow
сценария используют реальную oversized-строку таблицы из CSV: отказ413,
положительное remote completion, slot release/следующий успешный экспорт,
rollback при audit failure и recovery подписанного spool остаются обязательны.

## SVIS-PRIMITIVES (01.12.2026)

База 6cb9773, manifest `scripts/svis04/`. Новый default gate
`svis-primitives` (зеркало `svis_primitives.yml`, Ubuntu/Windows): Jest
`packages/ui/lib/scientificPresenters.test.ts` + компонентные сьюты
`packages/ui/components/scientific/` (FigureFrame, ScientificChart,
ScientificTable, ScientificHeatmap, ScientificCards — 62 теста). Гейт
держит общие экранные primitives научных представлений (SVIS-04,
upgrade_science_visual.md §5.2/§5.4/§6): дословный колонтитул
platform_notice/1 в FigureFrame над КАЖДЫМ самостоятельным представлением,
составная форма (FigureSection) не дублирует его; постоянный смысл без
наведения (оси с единицами, легенда из реальных серий, caption/coverage/
warnings — Tooltip дополнительный); единый набор серий/цветов/штрихов/
маркеров compact/expanded/print — hex ТОЛЬКО из светлой карты chartVars
(паритет printTheme/chartVars гвардится тестами), ролевые штрихи
actual/forecast/bounds/anomaly; детерминированные UTC-инстанты и ru-числа
без зависимости от таймзоны машины (паритет printLayout.formatNumberRu/
describeSampling общим корпусом); лестница counts с раздельными
причинами; view-модели таблиц (число отдельно от текста, data-value),
теплокарт (fixed domain, честный зажим, diverging требует центр — без
фабрикации середины, отдельный цвет/штрих NA, absent не рисуется) и
карточек. Доступность: tabIndex/aria/фокус, текстовая альтернатива
(sr-only) со значениями и честными недоборами. Компоненты НЕ подключены
к действующим runtime-путям и barrel'у (миграция 92 сайтов — SVIS-05+):
роуты не затронуты, фактический check_routes PASS; AUTH-00 fingerprints
обновлены (`python scripts/auth00/inventory.py --write`). После staging
manifest: `python scripts/local_gates.py --only svis-primitives,auth00
--skip-install`. Пересборка образов на VM для этой задачи не требуется.

## SVIS-VALIDATION-PREPROCESSING (02.12.2026)

База 12e0e6e, manifest `scripts/svis06/`. Новый default gate
`svis-validation-preprocessing` (зеркало
`svis_validation_preprocessing.yml`, Ubuntu/Windows): unittest
`tests.unit.test_svis06_preprocessing_meta` +
`tests.api.test_svis06_units_http` + Jest
`packages/ui/lib/scientificPreprocessingSource.test.ts`,
`packages/ui/lib/scientificValidationSource.test.ts`,
`packages/ui/components/svis06-source-wiring.test.tsx`. Гейт держит
источники «Валидация» и «Предобработка» (SVIS-06,
upgrade_science_visual.md §6 SVIS-06): единицы признака на конвертах
остановок Предобработки (variance/smoothing/stationarity/spectral/
scaling/feature_generation/decomposition + outlier line/histogram/
density/boxplot) из доверенного слоя SVIS-02 (аддитивные `units`
XOR {value}|{reason}; без декларации — честное unknown); ось «после
преобразования» variance/scaling — факт метода
(`scientific_preprocessing_meta.transformed_units_decl` /
`scaled_units_decl`: степенные/логарифмические шкалы НЕ наследуют
исходные единицы — честная not_applicable, нормировка — честная
dimensionless); спектральные `frequency_units`/`period_units` из
фактического frequency-алиаса/порядка строк; строки факта парной
выборки до/после и окна скользящей σ диагностики; «Валидация»:
источник правил/порогов и знаменатель явными строками (пропуски —
не нарушения, examples до 5 уникальных — НЕ полный список); матрица
покрытия пропусков различает NA и 0 (отсутствующий ключ бина —
честное «нет данных», не 0%); producer-адаптеры переносят unit-факты
в frozen срезы (SVIS-09/10 получают self-describing источник).
Роуты не затронуты; после staging manifest:
`python scripts/local_gates.py --only svis-validation-preprocessing,auth00 --skip-install`.

## SVIS-UPLOAD-SOURCE (02.12.2026)

База 2d6a940, manifest `scripts/svis05/`. Новый default gate
`svis-upload-source` (зеркало `svis_upload_source.yml`, Ubuntu/Windows):
unittest `tests.unit.test_svis05_upload_source` + Jest
`packages/ui/lib/scientificUploadSource.test.ts`,
`packages/ui/components/DistributionCharts.test.tsx`,
`packages/ui/components/DecompositionSeriesChart.test.tsx`,
`packages/ui/components/TimeSeriesLineChart.test.tsx`,
`packages/ui/components/scientific/FigureFrame.test.tsx`,
`packages/ui/components/TsAnalysisUpload.test.tsx`,
`packages/ui/components/NavigatorChartPreview.test.tsx`,
`packages/ui/components/NavigatorDistributionPreview.test.tsx`,
`packages/ui/components/TsAnalysisNavigator.test.tsx`. Гейт держит
эталонный источник «Загрузка» и демо Навигатора (SVIS-05,
upgrade_science_visual.md §6 SVIS-05, этап B «Источник пилота»): единицы
признака на экране ИЗ доверенного слоя SVIS-02 (аддитивные `units`
XOR {value}|{reason} в ответах timeseries/distribution/decomposition(-series);
без декларации — честное unknown, единицы не выводятся из значений);
dataset/source в caption каждой научной формы (аддитивные
`source_kind`/`source_description` UploadResponse: upload/restore/demo,
legacy "" — честное «не зафиксирован», имя файла не выдаётся за
первоисточник); KDE метод/полоса из ФАКТИЧЕСКОГО расчёта
(`build_kde_meta`: scipy gaussian_kde, Scott-фактор) и различённая честная
неприменимость (мало наблюдений/константный столбец/ошибка/пусто);
scatter ось X — «Позиция в очищенном ряде» (экран + печатные оси
CHART_AXES, прежняя вторая ось «Значение» устранена); гистограмма —
count явный («Число наблюдений»), тики formatAxisNumber без сваливания
малых чисел в одинаковые подписи; KDE ось Y «Плотность» с обратной
единицей 1/ед.X при известной единице; декомпозиция — метод/частота/
период ИЗ РЕЗУЛЬТАТА (`period_used`/`frequency_label` в
decomposition-series, общий гейт с бейджами), доли без значения — «—»;
head/tail-превью — ЯВНЫЙ пропуск середины (счётчик из фактического rows)
с исходными именами колонок; служебный subtitle навигации окна «Обзор»
убран; составные формы остановок «График»/«Распределение» и превью —
ОДИН FigureFrame §5.4 на форму (FigureSection без дублирования
колонтитула); демо Навигатора (Chart/Distribution previews) — ТЕ ЖЕ
presenters (TimeSeriesLineChart/DistributionCharts + FigureFrame) с
ОТДЕЛЬНОЙ демо-меткой demoLabel и честным demo-источником, прежний
запрет бейджа DistributionPreview снят явным решением задачи,
demo-export остаётся закрытым (SC_V025). Роуты не затронуты (аддитивные
поля, прежние пути/методы/статусы); AUTH-00 fingerprints обновлены
(`python scripts/auth00/inventory.py --write`); policy_review
reviewed_sources +7 (новый Jest/unittest/препроценты-слой, workflow,
ADR). После staging manifest: `python scripts/local_gates.py --only
svis-upload-source,auth00 --skip-install`. Пересборка образов на VM
для этой задачи не требуется.

## SVIS-TEMPORAL (01.12.2026)

База 728cd2c, manifest `scripts/svis03/`. Новый default gate `svis-temporal`
(зеркало `svis_temporal.yml`, Ubuntu/Windows): unittest
`tests.unit.test_svis03_temporal_geometry` + `tests.api.test_svis03_timeseries_api`
+ Jest `packages/ui/components/TimeSeriesLineChart.test.tsx`. Гейт держит
правильную временную геометрию линейного графика (SVIS-03,
upgrade_science_visual.md §6, пробы A/B): числовая временная ось
(`points[].t` = epoch-ms UTC при прежнем `x`), честная лестница наблюдений
`input/valid/displayed` с раздельными причинами исключений (bad_date/
missing_value/non_finite — сумма сходится), разрывы gaps по ЯВНОМУ правилу
«интервал > 1.5 × медианный интервал» (`gap_rule`/`median_interval_days`,
points без служебных null — frozen-слой получает чистые данные), дубли дат
и панельные данные (`duplicate_date_count`/`duplicate_row_count`,
`render_mode="scatter"` — точки без соединения, среднее не вычисляется),
LTTB с сохранением границ gap и фактическими `lttb_kept`/`forced_extra`,
стабильная mergesort-сортировка. Экранный компонент
`TimeSeriesLineChart.tsx` строит `XAxis type="number"` по t с
детерминированными UTC-тиками (без `toLocaleDateString` — без TZ-сдвига),
обрывает линию на разрывах (`connectNulls=false`) и честно печатает
counts; DoD-проба x-spacing для неравных интервалов — измерение
фактического DOM-пути кривой в jsdom с явными размерами (честная граница:
реальный Chromium в песочнице недоступен, пиксельные приёмки — VM).
Runtime-роуты НЕ затронуты (actual 288 = inventory 288, bindings 292,
entries 678, added/missing пусты; ответ аддитивен); AUTH-00 fingerprints
обновлены (`python scripts/auth00/inventory.py --write`). После staging
manifest: `python scripts/local_gates.py --only svis-temporal,auth00
--skip-install`. Пересборка образов на VM для этой задачи не требуется.

## SVIS-DATASET-META (01.12.2026)

База 996b9e8, manifest `scripts/svis02/`. Новый default gate
`svis-dataset-meta` (зеркало `svis_dataset_meta.yml`, Ubuntu/Windows):
unittest `tests.unit.test_svis02_dataset_meta` + Jest
`packages/ui/lib/scientificDatasetMeta.test.ts`. Гейт держит слой
происхождения датасета, единиц и lifecycle-метаданных (SVIS-02,
upgrade_science_visual.md §6): модуль `apps/api/scientific_dataset_meta.py`
(чистый stdlib, строит блок `dataset` контракта SVIS-01), аддитивные поля
DatasetInfo (`source_kind`/`source_description`) в точках регистрации
(`upload_common` file/db, `routers/session.py` demo, `routers/progress.py`
restore из меты файлового слоя), доверенный metadata-слой колонок
(`session.column_metadata`: authority=analyst, versioned, CAS по
`expected_version`, персистенция, честное unknown; единицы не выводятся
из значений), аддитивные поля provenance в реестре происхождения
(`column_origin.register_derived_columns`: source_columns/method/
units_after — без безусловного наследования свойств датасета), снимок
dataset identity в момент сохранённого ответа и его перенос в refs
durable-артефакта (`visual_producers`/`visual_artifacts`, payload
VisualResult/1 не меняется). Паритет-корпус
`tests/fixtures/scientific_dataset_meta` (4 валидных + 4 мутации +
`expected.json`, одинаковые коды SP_V023/SP_V024/SP_V025/SP_V034 в обоих
рантаймах), генератор `scripts/svis02/make_fixtures.py`. Runtime-wire
v1, маршруты и DDL не меняются; AUTH-00 fingerprints обновлены
(`python scripts/auth00/inventory.py --write`). После staging manifest:
`python scripts/local_gates.py --only svis-dataset-meta,auth00 --skip-install`.
Пересборка образов на VM для этой задачи не требуется.

## SVIS-SCENES (01.12.2026)

База1c09b5d, manifest `scripts/svis00/`. Новый default gate `svis-scenes`
(зеркало `svis_scenes.yml`, Ubuntu/Windows): unittest
`tests.unit.test_svis00_scenes` + Jest
`packages/ui/lib/scientificScenes.test.ts`. Гейт держит инвентарь научных
сцен `pgv.scientific_scene_inventory/1` (SVIS-00, upgrade_science_visual.md
§6/§8): канон TS `packages/ui/lib/scientificScenes.ts` (самодостаточен,
реестр передаётся параметром), JSON-twin `config/scientific_scenes.json`
(генератор `scripts/svis00/export_inventory.ts`), Python-зеркало
`apps/api/scientific_scenes.py`, общий корпус мутаций
`tests/fixtures/scientific_scenes` (26 фикстур + `expected.json`, одинаковые
точные коды SC_V001…SC_V026 в обоих рантаймах). Полный знаменатель: 92 сайта
реестра 1:1 + подвид `upload.overview.preview#full`; 86 секций 16 mixed-сайтов;
переключаемые состояния (ACF/PACF/table, decomposition, expanded ×30, панель);
честные статусы SOURCE/FREEZE/PRINT (демо — not_applicable, паспорта — через
P01/P02); каталог §8 sc01…sc23 с покрытием; корпус 14 именованных датасетов;
паспортная матрица §5.5 (18 строк). Registry coverage (PGV-00/16) остаётся
гейтом классификации маунтов, не научного качества. Runtime/wire/DDL/маршруты
не меняются; AUTH-00 fingerprints обновлены
(`python scripts/auth00/inventory.py --write`). После staging manifest:
`python scripts/local_gates.py --only svis-scenes,auth00 --skip-install`.
Пересборка образов на VM для этой задачи не требуется.

## SVIS-CONTRACT (30.11.2026)


База7d027f3, manifest `scripts/svis01/`. Новый default gate `svis-contract`
(зеркало `svis_contract.yml`, Ubuntu/Windows): unittest
`tests.unit.test_svis01_contract` + Jest
`packages/ui/print/scientificPresentation.test.ts`. Гейт держит паритет
контракта научного представления `pgv.scientific_presentation/1`
(SVIS-01, upgrade_science_visual.md §6): канон TS
`packages/ui/print/scientificPresentation.ts`, JSON-twin
`config/scientific_presentation.json` (генератор
`scripts/svis01/export_contract.ts`), Python-зеркало
`apps/api/scientific_presentation.py`, общий корпус фикстур
`tests/fixtures/scientific_presentation` c manifest `expected.json`.
Одинаковые наборы кодов нарушений SP_V001…SP_V034 в обоих прогонах;
дословный колонтитул platform_notice/1; честное чтение legacy v1 без
фабрикации. Runtime/wire/DDL/маршруты не меняются; AUTH-00 fingerprints
обновлены (`python scripts/auth00/inventory.py --write`). После staging
manifest: `python scripts/local_gates.py --only svis-contract,auth00 --skip-install`.
Пересборка образов на VM для этой задачи не требуется.

## PGV-PNG-DATE (26.11.2026)

База804d411; manifest `scripts/pgv_png_date/files.txt`. Default pgv-png теперь
проверяет реальный UI Upload→ChartScope→Button→POST: fresh/restored, дата из
показанного представления без подтверждения «Структуры», все4 graph/distribution
views и честный disabled при неизвестной дате. Новый native case остаётся в
strict opt-in pgv-png-postgres: frozen артефакт существует, старый payload409
из-за date_column; существующий контракт с явной датой202, refs правильные,
session.date_column=None и science GET при экспорте не запускается.
Только2 UI runtime файла; HTTP/DTO/DDL не меняются. После staging manifest:
`python scripts/local_gates.py --only pgv-png,auth00 --skip-install`.
Выпуск требует нового web image через штатный coherent release:
`docs/pgv_png_date_context_vm.md`. Worker repair повторять не требуется.

## PGV-PNG-PINFIX (26.11.2026)

Срез поверх7e09e57: `scripts/pgv_png_pinfix/files.txt`. Исправлен host image
preflight: Compose images включает зависимости. Образы API и зависимостей
различаются read-only probe, с сохранением fail-closed на mismatch и CLI
failure; private env/полный config не запрашиваются. Default pgv-png уже
вызывает tests.unit.test_pgv_png_ops:13 проверок, включая реальный срез VM,
порядок/дубликаты, API image только у зависимости, cleanup и исходные overlays
для bootstrap/recreate. Нового gate/Node/requirements не требуется.
`python scripts/local_gates.py --only pgv-png,auth00 --skip-install` после
explicit staging task manifest. Для VM images не пересобираются.

## PGV-PNG-OPS (26.11.2026): worker credential и отказы admission

База `20b835b`, manifest `scripts/pgv_png_ops/files.txt`. Default `pgv-png`
дополнен trusted AuthHTTPException (503/429/402/401), закрытием произвольных
upstream ошибок, private worker repair и Jest фактических flat/error/detail
ответов обоих клиентов. Нужны Node22 + `npm ci`; CI contracts выполняет это
на Ubuntu/Windows (Linux-only операции repair в Windows отмечены skip).
Native opt-in runner дополнен missing credential → bootstrap → AUTH13 worker
с isolated child → выдача PNG bytes → освобождение слота; renderer HTTP ответ
задан protocol double, Chromium/UDS/визуальная сертификация не заявляются.
Пропущенный native DSN, ноль тестов или skips в native по-прежнему FAIL.

```bash
python scripts/local_gates.py --only pgv-png --skip-install
git add --pathspec-from-file=scripts/pgv_png_ops/files.txt
python scripts/local_gates.py --only auth00 --skip-install
# Только disposable PostgreSQL:
python scripts/local_gates.py --only pgv-png-postgres --skip-install
```

На VM перед/после rollout обязательно отдельно проверить
`python3 scripts/pgv_png_ops/worker_ops.py check`. Readiness renderer и
transport live PASS не проверяют авторизацию очереди. Для установленного
`state=missing` — инструкция `docs/pgv_png_ops_vm.md`: существующий образ
можно исправить без rebuild, сохранив ordered overlays/immutable pin.
Обновление API/UI кода поставки требует обычного coherent release.

## PGV-PNG-FIX (25.11.2026): первый экспорт загрузки и ревизия 0

Поставка поверх `389b930`, manifest `scripts/pgv_png_fix/files.txt`.
Новый default-гейт `pgv-png` проверяет сохранение ревизии 0, честный отказ
для отсутствующей версии и freeze окончательного UploadResponse в общем
пути file/DB. Отдельный `pgv-png-postgres` исключён из default:
`--only pgv-png-postgres` или `--with-pgv-png-postgres`; нужен disposable
`CISSTAT_AUTH_TEST_DSN`. Без DSN runner возвращает 2, skips не дают PASS.
Native проверяет настоящий fresh-upload → первый managed PNG job без
GET dataset, идемпотентный повтор, отказ чужому и три научных вида.
Это admission/queue-проверка, не сертификат PNG-пикселей или final image.

```powershell
python scripts/local_gates.py --only pgv-png --skip-install
git add --pathspec-from-file=scripts/pgv_png_fix/files.txt
python scripts/local_gates.py --only auth00 --skip-install
# Отдельно, только при настроенном disposable PostgreSQL:
python scripts/local_gates.py --only pgv-png-postgres --skip-install
```

CI `.github/workflows/pgv_png_fix.yml`: Ubuntu/Windows contracts и native
PostgreSQL16/18. VM-выпуск — новый согласованный bundle по
`docs/pgv13_release.md`; нужны новые API bytes, DDL не меняется.

AUTH-17 применяется поверх 201a3b1f12eac55525fb07301b5e37f8e962d938. AUTH-01…16 и Dockerfile CRLF hotfix уже в базе. Команды из корня checkout. Состав: `python scripts/local_gates.py --list`.

## До коммита: явно подготовить Git index

После распаковки ZIP просмотрите и добавьте только файлы текущей поставки:

```bash
git status --short
git add --pathspec-from-file=scripts/auth20/files.txt
git diff --cached --stat
python scripts/local_gates.py
```

Распаковки недостаточно: до git add INDEX содержит прежние версии. AUTH-00 сначала проверяет INDEX snapshot; при несовпадении останавливает этот gate, показывает staging hint и сохраняет полный UTF-8 вывод в `logs/local_gates/auth00.log` (ignored runtime log, не добавлять в Git). После изменения файла повторите его git add. Runner сам не stage/commit/push. Hint выбирает manifest самой новой поставки AUTH; старые manifests AUTH-09/10 на базе bf57630 повторять не требуется.

При установленных зависимостях добавьте `--skip-install`. Повтор AUTH-00 и чтение лога в Windows:

```powershell
python scripts/local_gates.py --only auth00 --skip-install
Get-Content -Raw -Encoding UTF8 logs/local_gates/auth00.log
```

Если FAIL сохраняется после git add, нужен этот лог: итоговая сводка не содержит причины. `FAILED STEP` и путь лога выводятся после сводки. Лог перезаписывается следующим AUTH-00. Пустой/неполный index — FAIL, LF/CRLF нормализуются collector; защита от пропущенных файлов не ослаблена.

## После локального коммита, до push

```bash
python scripts/local_gates.py --auth00-target head --skip-install
```

Прямой `python scripts/auth00/check_committed.py` сохраняет строгий HEAD default; для precommit задайте `--target index`. Проверяется snapshot без его изменения.

## Состав проверок

Default: kabinet-demo-cert, warmup, authcert, auth25, auth24, auth23, auth22, auth21, auth20, auth19, auth18, auth17, auth16, auth15, auth14, auth13, auth12, auth11, auth10, auth09, auth08, auth06, auth07, auth05, auth04, auth03, auth02, auth01, auth00, rules, jest. Все `*-postgres` гейты — opt-in: без соответствующего `--with-authXX-postgres` они не входят в прогон (в сводке после зелёного прогона честно печатается, какой live PostgreSQL остался непроверен). Jest включает renderer build и typecheck обеих оболочек. Production builds: `npm run build:all`. Scientific pytest — `--with-pytest`; средовые сбои сравниваются с чистой базой.

AUTH-12 unit использует scripts/auth12/requirements.txt без полного scientific runtime. Native gate требует полный API runtime и настоящий disposable PostgreSQL, никогда production БД:

```bash
# CISSTAT_AUTH_TEST_DSN уже задан в защищённом окружении.
python scripts/local_gates.py --only auth12,auth12-postgres
# либо вместе с default:
python scripts/local_gates.py --with-auth12-postgres --skip-install
```

Без DSN/при skips native не PASS. `.github/workflows/auth12.yml`: Ubuntu/Windows unit; PostgreSQL16/18 native Ubuntu. Linux проверки не заменяют настоящий Windows CI. Все прежние PostgreSQL opt-in сохранены; auth07 также выполняет windows_parity.py с запретом Unix-only resource.

## F-CERT-H1 — прогрев durable-слоёв до обслуживания (поверх a38c4a4)

Закрытие находки приёмки AUTH-CERT: lazy-миграция durable-слоёв (ops-каталог с `ALTER ... ACCESS EXCLUSIVE` даже как no-op) внутри первого запроса самодедлочится против незакрытой транзакции того же запроса (conn A/conn B). Default-гейт `warmup` (unit-контракты: реестр 12 слоёв, fail-closed обязательных слоёв, AC11-исключение телеметрии, идемпотентность ensure_schema, порядок `_lifespan` «фабрики → прогрев → worker bootstrap → телеметрия → воркеры», отсутствие секретов в статусе) и opt-in `warmup-postgres` (native: воспроизведение класса дедлока на сыром lazy-пути — lock_timeout → 55P03, сквозной прогрев через настоящий lifespan с /health/ops `storage_warmup.state=primed`, coexistence-оракул audit-append под незакрытой транзакцией conn A, advisory no-op; без DSN runner возвращает 2, skips запрещены):

```bash
python scripts/local_gates.py --only warmup --skip-install
python scripts/local_gates.py --only warmup,warmup-postgres --skip-install
# либо вместе с default:
python scripts/local_gates.py --with-warmup-postgres --skip-install
```

`.github/workflows/warmup.yml`: Ubuntu/Windows contracts + PostgreSQL16/18 native. Роуты не затронуты; /health/ops получил аддитивный facts-only ключ `storage_warmup`. Дизайн/границы — docs/authcert/h1fix.md. Новый durable-слой с lazy-DDL присоединяется к реестру `apps/api/storage_warmup.py` одной строкой + пин `EXPECTED_LAYERS` в unit-тесте.

## AUTH-CERT — сквозная приёмка сервиса (поверх 3c3e8b7)

Default-гейт `authcert` (browser-слой: статические оракулы обеих оболочек — first-party cookies, отсутствие credentials в URL/browser storage, поверхности login/admin/demo/account/upload, транспорт LoginScreen; DSN не нужен) и opt-in `authcert-postgres` (native: полный apps.api.main на disposable PostgreSQL 0019→0035, required-режим, реальные HTTP-куки/CSRF/Origin — suite'ы api/demo/concurrency/failures/billing; без DSN runner возвращает 2, skips запрещены):

```bash
python scripts/local_gates.py --only authcert --skip-install
python scripts/local_gates.py --only authcert,authcert-postgres --skip-install
# либо вместе с default:
python scripts/local_gates.py --with-authcert-postgres --skip-install
```

`.github/workflows/authcert.yml`: Ubuntu/Windows contracts + PostgreSQL16/18 native. Матрица AC01…30 → тесты/границы — docs/authcert/verification.md. Real browser E2E / IdP / SMTP / provider-магазин — честные границы акта, не заявляются.

## AUTH-20 — audit/operations и миграционный rollout (поверх c08ee9e)

Default-гейт `auth20` (unit: lockdown fail-closed values, marks validation, каталог 42 с обязательным `auth_ops_changed`, bounds sweeper) и opt-in `auth20-postgres` (native: capture-триггеры 0032 на восьми таблицах, marks export, restore-эмуляция + reconcile/idempotency, tombstone grant, unrepairable consumed, quarantine, lockdown на 4 входах, идемпотентная delivery audit outbox, prune retention, health auth_ops). Native требует disposable PostgreSQL и полный API runtime:

```bash
python scripts/local_gates.py --only auth20 --skip-install
python scripts/local_gates.py --only auth20,auth20-postgres --skip-install
# либо вместе с default:
python scripts/local_gates.py --with-auth20-postgres --skip-install
```

`.github/workflows/auth20.yml`: Ubuntu/Windows unit; PostgreSQL 16/18 native Ubuntu. Роуты НЕ затронуты: HTTP methods/paths, DTO/OpenAPI/TS/BFF bindings без изменений (274 API, 278 bindings; добавлен один non-HTTP surface — in-process sweeper-поток `worker:apps/api/authentication/ops_sweeper.py:103`, policy `ops.diagnostics`, inventory 650→651, worker 10→11). Проверка: `python scripts/auth06/check_routes.py`. Каталог audit честно скорректирован: пин DOCLOG-8 37 был устаревшим (фактически 41 после AUTH-13/15/16), AUTH-20 добавляет обязательное `auth_ops_changed` → 42; пин обновлён с объяснением.

Новая explicit migration 0032 через `scripts/auth20/migrate.py --apply/--check` (цепочка гарантированно применяет 0029/0030 перед 0031/0032; request-time auto-DDL нет). VM требует пересборку api; web байты прежние. Отчёт об операциях: `scripts/auth20/reconcile.py --export|--reconcile|--quarantine|--drain-audit|--prune`. Kill-switch rollback — env `CISSTAT_AUTH_LOCKDOWN` (пустое/`0` = выключено). Порядок развёртывания, backup/export/restore, quarantine и откат — docs/auth20/runbook.md.

## Маршруты AUTH-12

HTTP methods/paths, DTO/OpenAPI/TS/BFF bindings не изменены:239 API,243 bindings. Новых публичных финансовых writer endpoints нет. AUTH-12 — trusted domain coordinator и transactional job intent/outbox; реальная интеграция очередей/worker adapters AUTH-13, коэффициенты CU AUTH-14. Не объявлять текущие HTTP scientific handlers финансово metered до этих этапов.

AUTH-00 reviewed map добавляет шесть non-HTTP surfaces:reserve,settle,policy operator,schema apply,ledger store,job outbox. Полный inventory574→580, discovery545 прежний. Обновлена карта docs/auth00/inventory.md. Проверка actual ASGI: `python scripts/auth06/check_routes.py`.

Новая explicit authority migration0025 через scripts/auth12/migrate.py --apply/--check; request-time auto-DDL нет. VM требует пересборку api; web байты прежние. Порядок развёртывания/границы и команды в docs/auth12/deploy.md. Локальные тесты используют только disposable DSN и не изменяют VM.

AUTH-13 добавляет default `auth13` portable process/stop-proof contracts и
опциональный `--with-auth13-postgres` (или `--only auth13-postgres`) с обязательным
disposable `CISSTAT_AUTH_TEST_DSN`. Миграция и service provisioning —
`docs/auth13/runbook.md`; отсутствие DSN/пропуски не считаются native PASS.

## AUTH-14 — CU benchmark и runtime

Default `auth14`: portable fixed-point/coverage/meter/profile/physical-process contracts, минимальные dependencies из `scripts/auth14/requirements.txt`. Native `--with-auth14-postgres` или `--only auth14-postgres` требует disposable `CISSTAT_AUTH_TEST_DSN`, полный API runtime; missing DSN/skips/zero tests — FAIL. CI: Ubuntu/Windows contracts, PostgreSQL16/18 native. Это не утверждение локального запуска Windows/PG18. Все прежние opt-in gates сохранены.

HTTP paths/methods и DTO сохранены; изменено исполнение существующих PELT GET, sync/stateless tuning и async aliases. AUTH-00 карта отражает calibrated pricing/meter/profile/cache/supervisor boundaries, BFF forwarding Idempotency-Key. Actual ASGI gate: `python scripts/auth06/check_routes.py`; route/BFF parity: `python scripts/pgv11/check_routes_auth00.py`.

Raw локальный benchmark/отдельный holdout — `scripts/auth14/reference/`; его profile не является замером VM и не включается автоматически. В calibrated режиме неизвестный домен отказывается, configured corrupt/mismatched profile даёт503 без unpriced fallback. Новых migrations нет. Для VM пересобрать **api и web**, сохранить protected volumes/keys; measurement/install/checksum и переключение — `docs/auth14/runbook.md`. Docker engine отсутствует в сессии; сборка images выполняется на VM. Финансовый wallet/commercial rollout/AUTH-CERT этим gate не объявляются пройденными.

## AUTH-14 HOTFIX-01 — разбор `Inventory drift`

Патч поверх AUTH-14 уточняет **какой snapshot** упал: WORKTREE, INDEX или HEAD. Лог содержит reviewed source paths и expected/actual SHA-256, изменения entry fields/metadata; прежняя общая строка не позволяла установить локальную причину. Защита не ослаблена и inventory не перезаписывается автоматически.

После распаковки hotfix явно stage объединённый `scripts/auth16/files.txt` и повторить `python scripts/local_gates.py --only auth00 --skip-install`. Если WORKTREE не согласован, одного git add недостаточно: просмотрите названные файлы/карту против поставки. Не выполняйте `inventory.py --write` только для устранения FAIL. Полная инструкция: `docs/auth14/hotfix01.md`. Неполный INDEX, незаписанный guard и новые/ignored routes по-прежнему дают FAIL.

## AUTH-15 (база b9af29b)

Добавлены 14 HTTP bindings и страницы /demo и /admin/demo-campaigns в обеих оболочках. Новый default auth15; native — `--with-auth15-postgres` или `--only auth15-postgres`, disposable `CISSTAT_AUTH_TEST_DSN`. Native CI PG16/18; отсутствие DSN/skip не PASS. Локальный WASM proof не заменяет native locking/restart.

После распаковки: `git add --pathspec-from-file=scripts/auth16/files.txt`, затем `python scripts/local_gates.py --skip-install`; до push после вашего commit — `--auth00-target head`. Обновлены AUTH-00 inventory/review, функциональные bindings, generated OpenAPI/TS и proxy allowlist. Production build обеих оболочек — `npm run build:all`. Установка на VM требует api+web build и explicit0027, см. docs/auth15/deploy.md. AUTH-16 admission codes/cleanup и эксплуатационная сертификация остаются отдельной задачей.

## AUTH-13-HOTFIX-1 (база 58a46f9) — bootstrap worker-credential (OPS-DIAG-1)

Новых гейтов нет. Существующие паттерны подхватывают новые файлы автоматически: `auth13` (unittest discover `tests/unit -p "test_auth13*.py"`) включает `test_auth13_worker_bootstrap.py` (22 unit-сценария: формат ключа, состояния disabled/missing/invalid, отображение строки, отсутствие утечки секрета/дайджеста, startup_check, legibility ошибок воркера), `auth13-postgres` (`scripts/auth13/verify_postgres.py`) — `tests/integration/test_auth13_bootstrap.py` (6 native-сценариев: воспроизведение дефекта 503 на пустом ключе и на ключе без строки, включая пользовательский admit; bootstrap+восстановление воркера; идемпотентность; запрет воскрешения revoked; запрет продления expired).

AUTH-00: после правок document_render_worker/main.py выполнена официальная перегенерация `inventory.py --write`; в `policy_review.json` две worker-записи пере-ключены на новые строки (676→715, 698→737) с байт-идентичной классификацией; entries 614→614, counts прежние (api 253, page 38, worker 9); отпечатки 390→391 — единственный новый reviewed source `apps/api/workers/bootstrap.py`; прочие изменения записей — только evidence-строки main.py (+10). Роуты не затронуты, actual-ASGI `scripts/auth06/check_routes.py` PASS (added/missing пусто). Обновлены docs/auth00/inventory.md|json и docs/auth13/runbook.md (раздел bootstrap). VM: пересборка ТОЛЬКО api, web байты прежние; доставка `scripts/auth13-hotfix1/files.txt`.


## AUTH-16 (база 2f48120)

Default `auth16` проверяет конечные policy/admission contracts; live `--only auth16-postgres` или `--with-auth16-postgres` требует disposable CISSTAT_AUTH_TEST_DSN. CI: PostgreSQL16/18, contracts Linux/Windows. Нет DSN/есть skip — не PASS. `check_routes` подтверждает 255 API методов, 259 bindings и 621 inventory entry; добавлены POST admin admissions и GET own limits. Обновлены review/inventory, OpenAPI/TS, proxy allowlist. `npm run build:all` — production обеих оболочек.

VM требует api+web rebuild, explicit0028 и переноса scientific files в science_data; инструкции `docs/auth16/deploy.md`. Если CU profile настроен, изменённые kernel fingerprints требуют повторной калибровки. `cleanup.py --sweep` — SQL, `--collect-files --quiesced` и восстановление crash HTTP calls — только при остановленных publishers. Retention/holds/uncertain не снимаются принудительно. Общая operational сертификация остаётся AUTH-CERT.


## AUTH-16 HOTFIX-01 — Dockerfile LF/CRLF в INDEX

При `INDEX inventory check failed` с единственным `apps/api/Dockerfile` и expected34659093… / actual0da21e1f… причина — CRLF в staged blob, LF в поставке. AUTH-00 теперь нормализует CRLF для текстового basename Dockerfile, как для .py/.sql/.txt. Содержательные изменения Dockerfile и бинарные bytes по-прежнему вызывают FAIL. Runtime/API/routes/образы этим hotfix не меняются.

Применить `cisstat-auth16-hotfix01.zip` поверх уже распакованной AUTH-16 поставки, затем из корня checkout:

```powershell
git add --pathspec-from-file=scripts/auth16/files.txt
python scripts/local_gates.py --only auth00 --skip-install
```

Manifest AUTH-16 объединён с hotfix; git config/core.autocrlf менять, выполнять reset или генерировать inventory локально не требуется. При другом FAIL нужен полный UTF-8 logs/local_gates/auth00.log. Прежние runtime/native/Jest проверки AUTH-16 относятся к тем же bytes; дополнительная пересборка VM из-за hotfix не нужна.


## AUTH-17 (база201a3b1)

Default `auth17`: portable team command/target/hash/finite-limit tests. `--only auth17-postgres` или `--with-auth17-postgres` — native Invitations/seats/OWNER/concurrency/rollback и реальный HTTP, нужен disposable CISSTAT_AUTH_TEST_DSN; отсутствие DSN/skip не PASS. CI: contracts Linux/Windows, native PG16/18. Новые11 API routes и /account в обеих оболочках; reviewed inventory/registry/OpenAPI/TS/proxy allowlist обновлены. Не ослаблять strict INDEX и нормализацию CRLF Dockerfile.

После распаковки stage scripts/auth17/files.txt и прогнать default gates; production builds: npm run build:all. На VM: api+web rebuild, explicit0029 --apply/--check, настройки/volumes/worker/MFA/CU profile сохранять. Pending seat request не оплачивает/не активирует место; trusted CLI manage_seats.py только после внешней проверки entitlement. Provider/proration/credit saga AUTH-18. Полная инструкция docs/auth17/deploy.md.

## AUTH-18 — ЮKassa / subscription seats

`auth18` входит в default прогон и проверяет HTTP adapter + integer proration без магазина.
`auth18-postgres` — обязательный отдельный native gate, DSN disposable PostgreSQL16/18:

```powershell
git add --pathspec-from-file=scripts/auth18/files.txt
python scripts/local_gates.py --skip-install
python scripts/local_gates.py --only auth18,auth18-postgres --skip-install
```

Без `CISSTAT_AUTH_TEST_DSN` native runner возвращает2; skip не PASS. CI `.github/workflows/auth18.yml`: Windows/Linux contracts, PG16/18 native. Протоколы `scripts/auth18/protocols/`. Настоящие provider credentials не нужны для gates, все HTTP ответы controlled MockTransport; реальная сеть магазина не вызывается. После commit перед push — `--auth00-target head`. `check_routes` подтверждает четыре добавленных API surfaces. Live checkout запрещён кодом; инструкция тестового магазина — `docs/auth18/deploy.md`.

## AUTH-19 — OIDC / personal trial / email self-service (база 8ec771d)

`auth19` входит в default прогон и проверяет OIDC adapter (PKCE/state/nonce/RS256 JWKS), email-секреты (keyed HMAC, uniform ответы) и POST-only consume контракты без сети.
`auth19-postgres` — обязательный отдельный native gate, DSN disposable PostgreSQL16/18:

```bash
git add --pathspec-from-file=scripts/auth19/files.txt
python scripts/local_gates.py --skip-install
python scripts/local_gates.py --only auth19,auth19-postgres --skip-install
```

Без `CISSTAT_AUTH_TEST_DSN` native runner возвращает 2; skip не PASS. CI `.github/workflows/auth19.yml`: Windows/Linux contracts, PG16/18 native. IdP/SMTP заменяются controlled fakes (httpx.MockTransport/FakeDelivery), RSA-ключи генерируются в тесте; реальная сеть не вызывается. После commit перед push — `--auth00-target head`. `check_routes` подтверждает четыре добавленных POST surfaces (`/v1/auth/oidc/start`, `/v1/auth/oidc/callback`, `/v1/auth/email/start`, `/v1/auth/email/consume`) и расширение каталога audit 36→37 (`auth_identity_changed` mandatory). Оба контура выключены по умолчанию (OIDC: ISSUER+CLIENT_ID; email: EMAIL_KEY+SMTP_HOST) — флаги видны в GET /v1/auth/csrf. Миграция 0031 расширяет AUTH-15 `auth15_session_family` на третий тип сессии (credential NULL + grant NULL); checksums 0019–0030 не меняются. Миграция/готовность — `scripts/auth19/migrate.py --apply/--check`; инструкция `docs/auth19/deploy.md`.

## AUTH-21 — Source-aware Wallet/CreditLot (поверх a0a2af6)

`auth21` входит в default прогон первым и проверяет контракты FEFO/выдачи/классификации хвостов без БД. `auth21-postgres` — обязательный отдельный native gate (disposable PostgreSQL 16/18), паттерн запуска прежний:

```bash
git add --pathspec-from-file=scripts/auth21/files.txt
python scripts/local_gates.py --skip-install
python scripts/local_gates.py --only auth21,auth21-postgres --skip-install
```

Без `CISSTAT_AUTH_TEST_DSN` native runner возвращает 2; skip не PASS. CI `.github/workflows/auth21.yml`: Ubuntu/Windows contracts + PG16/18 native. Роуты НЕ затронуты: ни одного нового/удалённого HTTP-маршрута (actual 274 = inventory 274, bindings 278, added/missing=[]); изменения исполнения — хуки кошелька внутри существующих AUTH-12 handlers (reserve/extend/settle/release), inventory 651, отпечатки 456→464. Каталог audit 42→43: новое обязательное `auth_wallet_changed` (пины test_auth20_ops/test_doclog8 обновлены с обоснованием). До операторского `create-wallet` поведение платформы идентично AUTH-20: строка кошелька — аддитивный выключатель; деньги/платежи — AUTH-22/23, UI — AUTH-24. Инструкция VM — `docs/auth21/deploy.md` (пересборка только api, миграция explicit 0033; web/compose/env не менялись).

## AUTH-22 — Quote/top-up checkout и credit (поверх 7d233ad)

`auth22` входит в default прогон первым и проверяет контракты каталога/снимка/state machine/DTO/webhook-словаря без БД. `auth22-postgres` — обязательный отдельный native gate (disposable PostgreSQL 16/18), паттерн прежний:

```bash
git add --pathspec-from-file=scripts/auth22/files.txt
python scripts/local_gates.py --skip-install
python scripts/local_gates.py --only auth22,auth22-postgres --skip-install
# либо native вместе с default:
python scripts/local_gates.py --with-auth22-postgres --skip-install
```

Без `CISSTAT_AUTH_TEST_DSN` native runner возвращает 2; skip не PASS. CI `.github/workflows/auth22.yml`: Ubuntu/Windows contracts + PG16/18 native. **Роуты затронуты: +3 OWNER-маршрута** (`GET /v1/billing/{account_id}/topups`, `POST /v1/billing/{account_id}/topup-quotes`, `POST /v1/billing/{account_id}/topups`): actual 277 = inventory 277, bindings 281 (+3, операция `billing.topup`), added/missing=[]; научные пути не переименованы. Inventory 651→654, OpenAPI/TS/proxy allowlist перегенерированы (порядок: производные → inventory). Webhook-маршрут не добавлялся — существующий wake-up расширен на topup-заказы (to_regclass-гвард до применения 0034).

Миграция 0034 explicit: `scripts/auth22/migrate.py --apply/--check` (цепочка гарантирует 0019…0033). Контур выключен по умолчанию: без провижиненных пакетов (`manage_topups.py add-package`) и кошелька (AUTH-21 CLI) проверка честно отвечает `topup_not_configured`/`wallet_required`. UI-секция «Пополнение баланса CU» (TopupPanel) в обеих оболочках только для paid MULTI. Инструкция VM — `docs/auth22/deploy.md` (пересборка api И web, миграция 0034; compose/env не менялись — billing-worker прежний образ получает шаг topup-саги автоматически). Refund/dispute — AUTH-23, wallet/ledger READ-эндпоинты — AUTH-24.

## AUTH-22 HOTFIX-01 — auth22-postgres выполнялся без флага (база 7d233ad)

Дефект первой поставки AUTH-22: гейт `auth22-postgres` добавлен в `GATES`, но не в opt-in механику — отсутствовали `--with-auth22-postgres` и `excluded.add("auth22-postgres")`. Поэтому он один из всех native-гейтов запускался в default прогоне, без `CISSTAT_AUTH_TEST_DSN` честно возвращал 2 (`Set CISSTAT_AUTH_TEST_DSN... No tests ran`) и ронял прогон за <1 c. Заодно устранён дрейф того же класса от AUTH-20/21: `missing_live`-подсказка не называла auth21, footnote `--list` и строки `--only`/`parser.error` — флаги/имена auth20–22; эти строки теперь строятся из `GATES` программно. Поведенческие изменения только в выборе гейтов: default-прогон снова зелёный без DSN (native — по флагу), сам native-гейт и его CI не менялись. После распаковки hotfix: `git add --pathspec-from-file=scripts/auth22/files.txt`, затем `python scripts/local_gates.py --skip-install`; smoke: `python scripts/local_gates.py --list` (`auth22-postgres` без `*`) и `python scripts/local_gates.py --only auth22,auth22-postgres --skip-install` с DSN.

## AUTH-23 — Refund/dispute/chargeback workflow (поверх 004dba5)

`auth23` входит в default прогон первым и проверяет state-машины возврата/спора, окно, валидацию provider-refund, DTO и safe-коды без БД. `auth23-postgres` — обязательный отдельный native gate (disposable PostgreSQL 16/18), паттерн прежний:

```bash
git add --pathspec-from-file=scripts/auth23/files.txt
python scripts/local_gates.py --skip-install
python scripts/local_gates.py --only auth23,auth23-postgres --skip-install
# либо native вместе с default:
python scripts/local_gates.py --with-auth23-postgres --skip-install
```

Без `CISSTAT_AUTH_TEST_DSN` native runner возвращает 2; skip не PASS. CI `.github/workflows/auth23.yml`: Ubuntu/Windows contracts + PG16/18 native. **Роуты затронуты: +2 OWNER-маршрута** (`POST /v1/billing/{account_id}/topups/{order_id}/refunds`, `GET /v1/billing/{account_id}/refunds/{refund_id}`): actual 279 = inventory 279, bindings 283 (+2, операция `billing.refund`), added/missing=[]; научные пути не переименованы; webhook-маршрут прежний (refund-статус подтверждает только сага через GET). Inventory 654→656, OpenAPI/TS/proxy allowlist перегенерированы (порядок: производные → inventory); policy_review: политика `billing.refund` + 2 классификации + честное обновление target `billing.topup`.

## AUTH-25 — Payment reconciliation/restore и launch runbook (поверх f6dbec9)

`auth25` входит в default прогон первым (unit-контракты: словарь находок и severity, bounding отчёта, валидация watermark-документа `cisstat-auth25-watermark/1`, режимы провайдера, парсинг окна возврата, подсказки trusted-команд, сборка вердикта launch-check). `auth25-postgres` — обязательный отдельный native gate (disposable PostgreSQL 16/18), паттерн прежний:

```bash
git add --pathspec-from-file=scripts/auth25/files.txt
python scripts/local_gates.py --only auth25,auth25-postgres --skip-install
# либо вместе с default:
python scripts/local_gates.py --with-auth25-postgres --skip-install
```

Без `CISSTAT_AUTH_TEST_DSN` native runner возвращает 2; skip не PASS. CI `.github/workflows/auth25.yml`: Ubuntu/Windows contracts + PG16/18 native. **Роуты НЕ затронуты**: ops-CLI (`scripts/auth25/reconcile.py`: --report / --export-watermark / --reconcile-watermark / --lock-flagged / --launch-check) не добавляет HTTP-маршрутов — actual 281 = inventory 281, bindings 285, added/missing=[]; access_registry/OpenAPI/TS/proxy не менялись. Новых миграций нет: reconciliation живёт на схеме 0033/0034/0035. Модуль `apps/api/billing/reconciliation.py` — read-only детектирование (отчёт ≤500 находок), финансовый watermark вне pgdata (атомарная запись 0600, ≤100000 записей), сравнение после restore БЕЗ автоматического переналожения денег (только restore_regression + подсказки trusted-команд), карантин `lock_flagged` (finance hold кошельков аккаунтов с blocking-находками) и pre-launch gate `launch_check` (terms/catalog/provider/schema/report; ничего не включает — live-платежи остаются отдельной поставкой §13.9). Аудит мутаций — существующее ops-действие `auth_ops_changed` с kind/details (паттерн AUTH-20); словарь аудита не менялся.

## AUTH-24 — Wallet permissions/UI и lifecycle (поверх 32e0f50)

`auth24` входит в default прогон первым (unit-контракты проекций: member-минимум против owner-полного набора, флаги `can_purchase_cu`/`can_spend_cu`, bounded ledger, отсутствие денег в wallet-проекции, safe-коды, регистрация маршрутов). `auth24-postgres` — обязательный отдельный native gate (disposable PostgreSQL 16/18), паттерн прежний:

```bash
git add --pathspec-from-file=scripts/auth24/files.txt
python scripts/local_gates.py --only auth24,auth24-postgres --skip-install
# либо вместе с default:
python scripts/local_gates.py --with-auth24-postgres --skip-install
```

Без `CISSTAT_AUTH_TEST_DSN` native runner возвращает 2; skip не PASS. CI `.github/workflows/auth24.yml`: Ubuntu/Windows contracts + PG16/18 native. **Роуты затронуты: +2 READ-маршрута** (`GET /v1/billing/{account_id}/wallet`, `GET /v1/billing/{account_id}/wallet/ledger`): actual 281 = inventory 281, bindings 285 (+2, операция `billing.wallet`), added/missing=[]; научные пути не переименованы. Inventory 656→658, OpenAPI/TS/proxy allowlist перегенерированы (порядок: производные → inventory); policy_review: политика `billing.wallet` + 2 классификации. Урок AUTH-22-HOTFIX-01 соблюдён: гейт `auth24-postgres` добавлен вместе с `--with-auth24-postgres` и `excluded.add` в одном изменении.

Новой миграции нет: READ-поверхность живёт на схеме 0033. UI обеих оболочек: WalletPanel («Аккаунт → Баланс CU», OWNER-разбивка + журнал, MEMBER — только usage-проекция и подсказка к владельцу), TopupPanel только при `can_manage` (§13.3) с self-service возвратом credited-заказов (AUTH-23). Инструкция VM — `docs/auth24/deploy.md` (пересборка api И web; миграции/env не менялись). Payment reconciliation/launch runbook — AUTH-25.

Миграция 0035 explicit: `scripts/auth23/migrate.py --apply/--check` (цепочка гарантирует 0019…0034). Контур выключен по умолчанию: без credited-заказа (AUTH-22) возврат невозможен; споры открываются только trusted CLI `scripts/auth23/manage_refunds.py` (dispute-open/dispute-resolve/refund-reconcile), клиентского HTTP-маршрута спора нет. Окно возврата — env `CISSTAT_TOPUP_REFUND_DAYS` (default 14, границы 0…90, фиксируется в записи). Инструкция VM — `docs/auth23/deploy.md` (пересборка api, миграция 0035; web не менялся — только авто-генерируемый TS-контракт). Refund-панель UI и wallet/ledger READ-эндпоинты — AUTH-24, payment reconciliation/launch runbook — AUTH-25.

## AUTH-KABINET-DEMO — сертификация TASK-1…TASK-7

Default дополнен `kabinet-demo-cert`, CI `.github/workflows/kabinet_demo_cert.yml` (Linux/Windows).
Он проверяет Compose→Docker build args, disabled default, отсутствие ложного обещания доступа после expiry,
metadata/полноту предыдущего manifest и8 адресных Jest suites (включая real env helper и loading пивота).

```powershell
git add --pathspec-from-file=scripts/kabinet_demo_cert/files.txt
python scripts/local_gates.py --skip-install
# Отдельно, только с disposable CISSTAT_AUTH_TEST_DSN:
python scripts/kabinet_demo_cert/verify_postgres.py
```

Без DSN native runner возвращает2, skips не PASS. Production browser smoke требует готовые .next и Chromium:
`node scripts/kabinet_demo_cert/browser_smoke.js standalone enabled` (или embedded; disabled для сборки без пары).
Только синтетические build-time fixtures `cert-public-demo`/`cert-public-pair-not-personal` — не настоящие credentials;
обычная production сборка задаётся оператором. Smoke использует настоящий first-party proxy/HTTPS, но controlled authority stub;
PostgreSQL authority подтверждается отдельным native gate, smoke не выдаётся за production AUTH-CERT.
Акт/границы: docs/kabinet_demo_cert/report.md. Пара для VM — build args из .env, одной смены runtime env недостаточно.

## Личный MONO trial и SMTP (база da6cd8c)

В default-набор добавлен `personal-demo`: Python contracts SMTP/config/profile и Jest двух колонок `/demo`.
`python scripts/local_gates.py --only personal-demo,kabinet-demo-cert --skip-install` — быстрый повтор.
Нативный `--with-personal-demo-postgres` (либо `--only personal-demo-postgres --with-personal-demo-postgres`)
требует **disposable** `CISSTAT_AUTH_TEST_DSN`, права CREATE DATABASE и API requirements.
Он проверяет email proof → finite wallet → HTTP upload/validation/EDA/baselines/forecast/export,
повторный вход, expiry, mandatory-audit rollback и race последнего места; отсутствие DSN/skips — FAIL.
SMTP заменён контролируемым transport: реальная отправка на VM отдельно через `scripts/personal_demo/manage.py smtp-test --to ...`.
CI `.github/workflows/personal_demo.yml`: contracts Linux/Windows; native PostgreSQL 16/18.

Роуты затронуты: добавлен GET `/v1/auth/personal-demo` (публичная безопасная проекция availability/limits).
POST email/start/consume сохраняют пути; consume теперь атомарно выдаёт личный trial, письмо возвращает на `/upload`.
Обновлены registry, AUTH00 inventory/review, generated contract/OpenAPI/map и Next proxy allowlist.
До commit явно подготовить INDEX: `git add --pathspec-from-file=scripts/personal_demo/files.txt`.
AUTH00 `--target index` до commit, `--target head` после commit; автоматического staging нет.

## Уведомления администратору о новом личном демо (база709c520)

Существующий default `personal-demo` автоматически включает `tests/unit/test_personal_demo_admin.py` через прежний pattern `test_personal_demo*.py`. Проверяются безопасный текст/МСК/фактические лимиты без proof, неизменный Message-ID повтора, single recipient, API-only env и независимость аудита от ошибки SMTP. `personal-demo-postgres` и CI personal_demo.yml автоматически подхватывают `tests/integration/test_personal_demo_admin.py`: atomic notice/receipt rollback, отсутствие повторов на re-login, outage/retry, две публикации, crash lease/fence, immutable payload, default ENV factory и фактическая отправка через существующий ops cycle. Missing DSN/skips не PASS; запуск только на disposable PostgreSQL.

```powershell
git add --pathspec-from-file=scripts/demo_admin/files.txt
python scripts/local_gates.py --only personal-demo,auth20,auth00 --skip-install
# Отдельно native:
python scripts/local_gates.py --only personal-demo-postgres --with-personal-demo-postgres --skip-install
```

Нового гейта/флага/workflow нет: существующий discovery включает tests автоматически. API/Next маршруты не добавлены; AUTH00 review описывает новый внутренний enqueue-effect consume и SMTP-effect существующего ops worker, fingerprints обновлены. **Нужна аддитивная0037 до запуска нового api**, когда включены уведомления. Compose default ENABLED=1, получатель admin@datasetup.ru; прежний SMTP используется только API. VM build/migrate/recreate/status/smtp-test: docs/demo_admin/deploy.md. Отправка асинхронна, ошибки SMTP не ломают login; отдельная очередь/retry не содержит кодов/ссылок входа. Это уведомление о первой выдаче trial, не рассылка о каждом входе и не backfill прежних пользователей.


## EMAIL-UPLOAD-FIX (17.11.2026, база68430f7)

`personal-demo` автоматически включает новый `test_personal_demo_entry_pointer.py`: email OTP/link/Account selection и SSO callback/selection очищают прежний research pointer только после выдачи AuthSession. Отказы и binding/selection-ответы сохраняют cookie. `personal-demo-postgres` автоматически включает `test_personal_demo_upload_e2e.py`: полный apps.api.main/lifespan, реальный PostgreSQL/CSRF/OTP/cookies, смена прежнего пользователя, четыре фактических UI CSV, current/dataset/trace, foreign-pointer404 и отсутствие refill trial. Это HTTP E2E, не визуальный browser click test.

Нативный прогон теперь требует **Node>=22 и `npm ci` из корня**: `scripts/email_upload_fix/demo_files.js` исполняет настоящие UI-генераторы вместо копии CSV. CI personal_demo.yml postgres job получил setup-node22/npm ci; новых гейтов/флагов нет. Без DSN/skips не PASS.

```powershell
git add --pathspec-from-file=scripts/email_upload_fix/files.txt
python scripts/local_gates.py --only personal-demo,auth19,auth06,auth00 --skip-install
# Только disposable PostgreSQL, не БД платформы:
python scripts/local_gates.py --only personal-demo-postgres --with-personal-demo-postgres --skip-install
```

Методы/пути/DTO прежние (282 API/286 bindings), Set-Cookie успешных email/consume и oidc/callback изменён; review/карта обновлены. Только api rebuild, без migrations/web rebuild; после деплоя повторить email-вход свежим кодом. Инструкция/риски: docs/email_upload_fix.md.

## PGV-13 (2026-11-18) — P01/P02 builders: карта роутов расширена аддитивно

**Роуты затронуты: +2 READ/WRITE-маршрута документации** (`GET /v1/documentation/runs/{run_id}/passport-sources`, `POST /v1/documentation/runs/{run_id}/passport-documents`): actual 284 = inventory 284, bindings 288 (+2, операции `documentation.list_passport_sources_route` / `documentation.request_passport_document_route`, policy `document.object`), added/missing=[]; научные пути не переименованы. Inventory 661→663, OpenAPI/TS (auth01), proxy allowlist (auth06) перегенерированы (порядок: access_registry → auth01 → auth06 → inventory). policy_review: +2 классификации +1 reviewed source (`apps/api/passport_documents.py`). Новый task-specific гейт: `python scripts/pgv13/check_routes_auth00.py` (AST-дифф с картой fc510f0 = ровно 2 added/0 removed + классификации + basis-каталог V01/P01/P02 + согласованность kinds/валидаторов). Гейты local_gates.py НЕ менялись (корпус PGV-13 — tests/api/test_pgv13_passport_documents.py, 39 тестов; TS — apps/print-renderer/src/rendererCore.test.ts +5). Предсуществующий красный на fc510f0 (не PGV-13): test_pgv05_cert_findings::test_b1 — докстринг scripts/pgv05/check_reader.py содержит «13 метрик».

## PGV-13-CERT — независимая приёмка 5d83967 (18.11.2026)

Вердикт базы — **NOT CERTIFIED**. Default local_gates не заменяет эту приёмку:
штатные PGV-13 39 Python / 41 renderer-тест зелёные, независимый контрактный
прогон выявляет блокеры Python→TS envelope, profile cache, reused/confirmation
и checkpoint identity; отдельно проверяются ошибки rollout. Акт и границы —
`docs/pgv13_certification.md`. Runtime этой поставкой не исправляется.

Явный opt-in (из корня, после установки API scientific runtime):

```bash
python -m pip install -r scripts/pgv13cert/requirements.txt
npm ci
python scripts/pgv13cert/verify.py
# На 5d83967 ожидается exit 1: 10 failed / 8 passed, NOT CERTIFIED.
# Только disposable PostgreSQL с CREATE DATABASE, не production DSN:
# CISSTAT_PGV13_CERT_DSN задаётся в защищённом окружении.
python scripts/pgv13cert/verify.py --postgres
```

Без DSN native возвращает 2 до запуска; skips/no tests не PASS. Нужна история
`fc510f0` для source-проверки BFF rollout. Memory mode использует настоящие
builder/registry/object-store пути, native — отдельные временные PostgreSQL БД.
Renderer собирается автоматически. `python scripts/pgv13cert/mutations.py`
повторяет два канала executable mutants после сборки, с GREEN control и
только положительными oracle-тестами; это не сертификат всей задачи.

Этот gate намеренно не включён в default `scripts/local_gates.py` и не маскирует
известные FAIL через xfail. После доработки продукта нужен raw GREEN и отдельная
приёмка final image / sandbox / содержимого PNG на VM. Read-only диагностика:
`bash scripts/pgv13cert/diagnose_vm.sh`; она не меняет sysctl/права/контейнеры,
не отключает sandbox и не выводит environment/credentials. Exit 0 подтверждает
лишь readiness/transport; отсутствующий Docker даёт 2.

Сертификационная поставка не меняет роуты/DTO/BFF: 284 API / 288 bindings /
663 entries. Reviewed fingerprints дополнены сертификационными Python-источниками.
Перед строгим precommit AUTH-00: `git add --pathspec-from-file=scripts/pgv13cert/files.txt`,
затем `python scripts/auth00/check_committed.py --target index` и
`python scripts/auth06/check_routes.py`. Эта поставка не требует rebuild образов.

## PGV-13-CERT-VM — уточнение диагностики поверх 338b15a

Вывод VM подтвердил Chromium `No usable sandbox!` и отдельный API URLError.
Причину AppArmor/seccomp уточняем по current profile/audit; runtime не меняется.
Read-only probe дополнен профилями/uid maps и раздельными HTTPError/URLError.
Контроль shell/probe с Docker stub: `python -m pytest scripts/pgv13vm/test_diagnose.py -q`.
Это 4 unit-сценария, не final-image/VM acceptance и не замена красному PGV-13 cert gate.
Default local_gates.py не меняется. Детали/команды VM — docs/pgv13_vm_followup.md.
HTTP/DTO/BFF/роуты не затронуты; rebuild этой поставке не требуется.


## PGV-13-SANDBOX-AB — изолированная трёхвариантная диагностика поверх857a4d9

Контроли без Docker: `python -m pytest scripts/pgv13sandbox/test_probe.py -q`.
VM-эксперимент отдельно: `python3 scripts/pgv13sandbox/probe.py --out /tmp/pgv13-seccomp-ab.json`.
Запускает/удаляет три временных контейнера с image ID действующего renderer,
не меняет running services/host profiles/compose. Нужен доступ к Docker;
дополнительных Python/npm зависимостей и rebuild images нет. Комплект vendor
поставляется offline с pinned source/checksum/LICENSE и eol=lf.
Exit0 — только namespace-rule candidate (не PGV-13 PASS), 1 — blocked/неатрибутированный
результат, 2 — setup failure/нет Docker. Полный отчёт в --out, на stdout краткая
матрица. Builtin и reference НЕ считаются идентичными; causal diff только ref→namespaces.
Это не default local_gates и не замена final-image/content certification.
Границы/расшифровка: docs/pgv13_sandbox_ab.md. Роуты не меняются.


## PGV-13-SANDBOX-CHROOT (19.11.2026), поверх9ed09d7

Контроли того же инструмента: `python -m pytest scripts/pgv13sandbox/test_probe.py -q`
(14 тестов; включая реальный nullable smoke error). VM: `python3 scripts/pgv13sandbox/probe.py --with-chroot --out /tmp/pgv13-chroot-ab.json`.
Добавляется только четвёртая временная ветвь namespaces+ALLOW chroot, без выдачи
capabilities/изменения служб/host policy/образов. Exit0 CHROOT_RULE_CANDIDATE —
диагностический кандидат, не сертификат. Default local_gates.py/HTTP routes прежние.
Краткий smoke_error теперь есть в stdout; подробности docs/pgv13_sandbox_ab.md.


## PGV-13-SANDBOX-ROLLOUT (19.11.2026), поверх9cffdcd

Тимлид подтвердил на VM CHROOT_RULE_CANDIDATE: отрицательные первые3 и
положительный namespaces-chroot, isolation true у всех. Это mini-PNG sandbox
candidate; не вся PGV-13. Контроли: `python -m pytest scripts/pgv13sandbox -q`
(49 тестов:23 activation +14 probe +12 service verification). Default runner не меняется.
Host-side activate.py без флагов только preflight полного сохранённого JSON,
image ID и merged Compose config. --apply/--rollback пересоздают один renderer
на том же immutable image, --no-build/--pull never/--no-deps. Docker default
seccomp заменяется pinned Moby+4 syscall профильным кандидатом, а не unconfined;
base Compose и hardening прежние. Нужен Docker CLI/daemon; pytest controls используют
stubs, реальный Compose merge и working-service rollout агентом не исполнялись.
Операторский порядок, post-checks и rollback — docs/pgv13_sandbox_rollout.md.
Новых HTTP routes/DTO/BFF нет, inventory fingerprints обновлены для deployment
assets/операторского инструмента. Миграций/пересборки образов не требуется.


## PGV-13-CAPACITY (19.11.2026), поверхf614a90

VM evidence peak128/max-events92 подтвердили PID/thread ceiling. Новый opt-in
capacity overlay —512, forward activate --apply использует его по умолчанию;
rollback128 сохранён, память2g/остальные security limits прежние. Full working
smoke — `python3 scripts/pgv13sandbox/verify_service.py --out /tmp/pgv13-service-smoke.json`
через existing HTTP worker/cgroup deltas, не отдельный PrintRenderWorker.
Локально: `python -m pytest scripts/pgv13sandbox -q` —49 controls, Docker/HTTP/fs
подменены (реальный Node client исполнен с doubles). Default runner не меняется.
Без images rebuild/миграций; routes/methods прежние. Native512 acceptance только
на VM, код0 verification всё равно не сертификат PGV-13. docs/pgv13_sandbox_rollout.md.

## PGV-13-FC13-FIX (19.11.2026), база 2014fdf

F-C13-00…03: raw durable Python → compiled TS validation/SSR (без тестового
`diagnostic_envelope`), все single/set/compare профили, reused без четвёртой
копии, source/confirmation, versioned cache/legacy immutable revision и jobs.
Explicit gate (npm dependencies и Python requirements PGV13 должны быть установлены):

```bash
python scripts/pgv13cert/verify.py --contracts-only
# Только disposable PostgreSQL, роль с CREATE DATABASE; DSN не production:
# задайте CISSTAT_PGV13_CERT_DSN в окружении
python scripts/pgv13cert/verify.py --contracts-only --postgres
python -m pytest tests/api/test_pgv13_passport_documents.py -q
```

Contracts-only: 24 теста, без skips; отдельный author suite: 39 тестов.
Без --contracts-only прежний полный certification gate сохранён: deployment
F-C13-04 даёт 3 FAIL, их не скрывают xfail/исключения. Успешные contracts не
означают финальный PGV-13 сертификат или native P01/P02 PNG acceptance.
Дополнительно AUTH-00 `scripts/auth06/check_routes.py`, renderer build, print TS
и обе web production builds. На базе расширенного PGV-05/06/09 прогона есть
старый FAIL docstring PGV-05 «13 метрик» (воспроизведён отдельно на 2014fdf).
Default local_gates.py и CI workflows не меняются. Новых роутов/миграций нет.
Дизайн, протоколы, rebuild и границы rollout: docs/pgv13_fixes.md.

## PGV-13-UDS (19.11.2026), база db10ada

Новая transport boundary: opt-in HTTP/Unix socket, dedicated external volume,
renderer10001:10001 RW, API RO+GID10001, dir0750/socket0660, lifetime kernel flock.
API image остаётся root (прежнее состояние). Network:none/NNP/cap_drop ALL/
read-only renderer/512pids/2g и reviewed seccomp сохранены. Base-only legacy
compose сам по себе не замыкает transport; нужны оба новых UDS overlays.

Explicit contract gate, без установки новых runtime dependencies:

```bash
npm run build --workspace=@cisstat/print-renderer
python -m pytest scripts/pgv13uds scripts/pgv13cert tests/api/test_pgv13_passport_documents.py tests/api/test_pgv09_jobs_renderer_integration.py tests/api/test_pgv09fix_write_path.py tests/unit/test_auth13_workers.py tests/unit/test_auth13_worker_bootstrap.py scripts/pgv13sandbox -q
node node_modules/jest/bin/jest.js --runInBand --runTestsByPath apps/print-renderer/src/socketTransport.test.ts apps/print-renderer/src/transportCancel.test.ts apps/print-renderer/src/rendererFix.test.ts apps/print-renderer/src/rendererCore.test.ts apps/print-renderer/src/launchGuard.test.ts packages/ui/print/printPassport.test.tsx packages/ui/print/printLayout.test.tsx packages/ui/print/printSchema.test.ts
python scripts/auth06/check_routes.py
```

Python wire tests используют реальный HTTP по явному TCP adapter для AF_UNIX;
FS/net doubles в Node запускаются и на Windows CI, без skips. Это не native UDS
доказательство. Нативный Linux kernel flock отдельно проверен с exec Node и
освобождением при SIGTERM. Docker отсутствует, AF_UNIX bind в среде агента
запрещён (EPERM). New-image A/B, UID/GID/shared-RO-volume, TCP closed, actual
Unix HTTP/PNG/cancel/deadline и SIGKILL-recreate требуют VM gate:

```bash
python3 scripts/pgv13uds/verify_vm.py --renderer-project cisstat-pgv13-uds-candidate --sandbox-report /tmp/pgv13-uds-ab.json --api-image cisstat-api:pgv13-uds --out /tmp/pgv13-uds-candidate.json
```

Сначала полный candidate/init/A-B порядок docs/pgv13_uds_transport.md; live-API
mode без --api-image — после выбранного rollout. Nonzero не PASS; pg13_certified
false всегда. Новые API/renderer images нужны, web включён в согласованный rollout
из-за прежнего PGV13 BFF allowlist. Нет миграций/host policy changes. Legacy
activate.py теперь отказывает при UDS mount; исторические ops helpers не
переключают новый transport назад. HTTP paths/methods/BFF прежние; AUTH-00
получает отдельный transport и два control threads, source/line review обновлён.
Default local_gates.py не меняется. Полная PGV-13 пока NOT CERTIFIED.

## PGV-13-UDS HOTFIX1 (20.11.2026), база c305bd9

`auth00(5).log` и GitHub Linux/Windows: INDEX принят, но старый PGV09/10
unit требует два thread starts вместо трёх после UDS и не допускает новый
`private_renderer_request`. Исправлен точный контракт canonical operations,
targets, policies и effects; новый test закрепляет отдельные полномочия
client watchdog. Missing/extra/duplicate и неверные classifications остаются FAIL.

```bash
git add --pathspec-from-file=scripts/pgv13uds/hotfix1/files.txt
python scripts/local_gates.py --only auth00 --skip-install
python scripts/pgv13uds/hotfix1/verify_contract.py
```

Новый gate/изменение runner или workflow не требуется: оба tests выполняются
существующим `test_auth00*.py`. Карта обновляется для reviewed test/tool/docs
fingerprints, semantic HTTP/non-HTTP entries прежние. Runtime/образы/миграции
hotfix не меняет; обычный VM pull без дополнительного build/recreate.
Порядок применения и границы: `docs/pgv13_uds_hotfix1.md`.

## PGV-13-LOCAL-CERT (20.11.2026), база fe9d131 — этап 3

Явный независимый local gate, без нового default/неявного native PostgreSQL:

```bash
python -m unittest discover -s tests/unit -p test_pgv13_local_gate.py -v
python scripts/pgv13local/verify.py --memory --out ../pgv13local-memory
# Только disposable PostgreSQL, CISSTAT_PGV13_CERT_DSN задан отдельно:
python scripts/pgv13local/verify.py --both --out ../pgv13local-both
```

Раннер собирает свежий renderer, требует exact manifest47 и actual backend
в JUnit43 contracts; ещё4 source deployment checks. Missing DSN для native
даёт2 до build. Отсутствующий/неполный отчёт, nonzero, skips/xfail — FAIL,
старый PASS не сохраняется. Memory не наследует native DSN; исходный Python
payload проходит compiled validation/SSR без дописывания полей. Документ:
`docs/pgv13_local_acceptance.md`. Полный PGV-13 сертификат не выдаётся.

Runtime/маршруты/образы/DDL не меняются, source fingerprints карты обновлены.
После применения ZIP: `git add --pathspec-from-file=scripts/pgv13local/files.txt`,
затем штатный `python scripts/local_gates.py --only auth00 --skip-install`.

## PGV-13-RELEASE (20.11.2026), база b27b62f — согласованный релиз

```bash
python -m unittest discover -s tests/unit -p test_pgv13_release.py -v
python -m pytest scripts/pgv13sandbox scripts/pgv13uds/test_vm.py scripts/pgv13cert/test_deployment.py -q
```

Новый explicit host-operator tool `scripts/pgv13release/release.py` собирает три
образа с revision/tree markers и immutable IDs, готовит pinned IPC overlays,
сохраняет baseline и разделяет check/apply/rollback. Default runner не меняется.
Новый A/B: explicit image/revision/tree/512 PID, старый1837bee8 report не подходит.
Candidate/recreate native evidence привязано и к фактическому API image ID.
Production/rollback не запускаются без quiesced assertion; DB/volumes не удаляются.
Docker-backed проверки выполняет оператор VM по `docs/pgv13_release.md`;
локальные doubles не сертификат образов. Новая operator boundary reviewed в
AUTH-00, HTTP/DTO/OpenAPI/proxy неизменны. Полный manifest `scripts/pgv13release/files.txt`.

## PGV-13-DOCUMENTS (20.11.2026), база dd6ce31 — P01/P02/jobs/OCR

```bash
python -m unittest discover -s tests/unit -p test_pgv13_accept.py -v
# Real Tesseract + rus/eng data, отдельный opt-in control:
python -m unittest scripts.pgv13accept.test_ocr -v
# Только disposable PostgreSQL, CISSTAT_PGV13_CERT_DSN уже задан:
python -m unittest scripts.pgv13accept.test_native -v
```

Default runner прежний. Host/Pillow/Tesseract dependencies и точные VM команды:
`docs/pgv13_document_acceptance.md`. `verify_vm.py run` использует существующие
pinned API/renderer images и dedicated candidate, создаёт только собственный
internal network/PostgreSQL tmpfs/API-client. Real ASGI/AuthSession/CSRF/
managed-worker/jobs/download проверяются на11 сценариях без production DB.
OCR только из скачанных PNG, visual review — отдельное hash-bound подтверждение
всех11 случаев; до него `p01_p02_accepted:false`. Whole `pgv13_certified:false`
сохраняется; TCP PNG double в local native control не выдаётся за Chromium/UDS.
AUTH-00: новая manual operator boundary, HTTP/worker methods/paths/DTO прежние.
Новых runtime images/миграций production из-за этой поставки нет. Для staging
только task files используйте `scripts/pgv13accept/files.txt`, затем обычный
`python scripts/local_gates.py --only auth00 --skip-install`.

PGV-13-IMAGE-ASSETS: дополнительный deployment gate
`python -m unittest discover -s tests/unit -p test_pgv13_image_assets.py -v`
воспроизводит отсутствующий `/app/config/print_schema.json` в проекции прежнего
API recipe. Исправленный COPY двух twins и build guard, а также image-asset
preflight проверяются без обращения к production. Не выдавать projection за
Docker build. После этого исправления нужен НОВЫЙ согласованный image bundle
и новый A/B/candidate/recreate/live; порядок — `docs/pgv13_api_image_assets.md`.
Прежнее утверждение «новые images не нужны» относится к initial host-only
поставке, не к этому подтверждённому packaging исправлению. Default runner прежний.


## PGV-13-OCR-FIX (20.11.2026)

```bash
python -m unittest tests.unit.test_pgv13_ocr_pipeline tests.unit.test_pgv13_accept tests.unit.test_pgv13_image_assets tests.unit.test_pgv13_release -v
python -m unittest scripts.pgv13accept.test_ocr -v
npm run build --workspace=@cisstat/print-renderer
npx jest packages/ui/print/printPassport.test.tsx packages/ui/print/printLayout.test.tsx --runInBand
```

Tesseract rus/eng обязателен для explicit pixel controls; synthetic pixels не
являются VM acceptance. Default runner не меняется. Native disposable PG test
остаётся прежним. Меняется compiled P01/P02 layout: новый согласованный bundle,
A/B/candidate/recreate/live и 11 новых PNG необходимы; прежний report не чинить.
Полный порядок: `docs/pgv13_ocr_fix.md`. Routes/guards/DTO/IPC прежние.

## PGV13-VIS-01-CERT (23.11.2026), база a6429e3

Независимая проверка физической типографики:

```bash
npm run build --workspace=@cisstat/print-renderer
node --test scripts/pgv13typocert/oracle.spec.js
node --test scripts/pgv13typocert/contracts.spec.js
npx jest packages/ui/print apps/print-renderer/src scripts/pgv07cert scripts/pgv08cert --runInBand
python scripts/auth06/check_routes.py
```

На указанной базе contracts ожидаемо **RED9/3 (exit1)** по F-TYPO-01…03;
controls6/6 GREEN. Это opt-in акт находок, default local_gates.py/Jest не меняется.
Нет xfail/skip и нет «PASS сертификата» по зелёному default. Пояснения/границы
модели DOM, missing p01-corrupt, неправильного 413 и native BLOCKED —
`docs/pgv13_typography_cert_2026-11-23.md`.
Дополнительный реальный local Chromium layout gate (69 собственных frozen inputs):
`node scripts/pgv13typocert/native.js --out /NEW/OUTSIDE/DIRECTORY`.
Требуется установленный pinned browser (optional `--browser`), sandbox=true;
BLOCKED exit2, final-container/PGV13 certificate не выдаёт.
Поставка только сертификат/инструменты: образы, SQL и HTTP paths прежние.
Stage для этой задачи — `git add --pathspec-from-file=scripts/pgv13typocert/files.txt`,
затем обычный AUTH00 INDEX gate. Commit/push выполняет тимлид.

## PGV-14 — пагинация всех 11 сценариев (база5be3e29)

Default gate `pgv14` и `.github/workflows/pgv14.yml` (Ubuntu/Windows contracts)
проверяют bounded PNG/ZIP/manifest, frozen binding, каждую страницу,
публикацию/rollback/cancel/replay и human-review coverage. Jest существующего
workflow включает DOM pagination controls; это finite модель, не Chromium.

```bash
python scripts/local_gates.py --only pgv14 --skip-install
npm run build --workspace=@cisstat/print-renderer
npx jest packages/ui/print apps/print-renderer/src scripts/pgv07cert scripts/pgv08cert --runInBand
node --test scripts/pgv13typocert/oracle.spec.js scripts/pgv13typocert/contracts.spec.js
# disposable CISSTAT_PGV13_CERT_DSN, не production:
python -m unittest scripts.pgv14.test_native -v
```

Native PG control использует controlled ZIP renderer, не подтверждает Chromium/
UDS/OCR. Новый coherent bundle и обязательная VM every-page приёмка:
`docs/pgv14_deploy.md`, `scripts/pgv14/verify_vm.py run|finalize`. Все11 cases
сохранены; page-sets требуют report version2 и review каждой PNG. Нет новых
HTTP paths/methods/BFF или DDL; ready job DTO аддитивно содержит output_format и
metadata_url прежнего protected content route. AUTH00 reviewed source/line
карта обновляется штатным collector; staging manifest `scripts/pgv14/files.txt`.

### PGV14 CI UTF-8 hotfix (2db9f9c, 23.11.2026)

Реальный Windows CI упал3 UnicodeDecodeError при `.read_text()` UTF-8 report
через CP1252; Ubuntu прошёл. Локальный runner принудительно включает UTF8 mode
и скрывал ошибку. Explicit UTF-8 добавлен в host verifier/tests; теперь default
`pgv14` gate и CI дополнительно исполняют
`python scripts/pgv14/cifix/windows_parity.py` — те же три исходных теста с
принудительным CP1252 pathlib default даже под PYTHONUTF8=1. Negative probe
проверяет чувствительность модели; missing/error/skips не считаются PASS.
Все11 scenarios/PNG hashes/review сохранены. Нативный Windows после fix
подтверждается отдельным новым CI run, не локальной симуляцией.
Подробности: `docs/pgv14_ci_encoding_fix.md`; hotfix manifest:
`scripts/pgv14/cifix/files.txt`. Runtime/routes/образы/миграции не меняются.

## PGV13/PGV14 — окончательный task-scoped сертификатор (77cbd70)

Default `pgv1314cert` и CI Ubuntu/Windows проверяют issuer/coverage/подмены
без Docker; отдельный Linux CI сохраняет полный local evidence artifact.
Явный `scripts/pgv1314cert/verify.py local|plan|run|issue` замыкает local →
новый A/B/candidate/recreate/live →11 native cases/каждая PNG → review →
immutable certificate двух задач. `local` сам по себе не сертификат.
Подробности/продолжение уже captured VM baseline:
`docs/pgv1314_final_certification.md`. Набор exact pytest153/print Jest357,
18 typography controls, CP1252 и обе production builds; skips/xfail/stale
sources/непроверенная последняя страница блокируют выдачу. HTTP routes/SQL
не меняются. Task manifest `scripts/pgv1314cert/files.txt`, затем штатный
strict INDEX AUTH00. Post-fix native image/OCR/visual требуется на VM.

### PGV1314 CI parity fix (086b4f6, 24.11.2026)

Default `pgv1314cert` теперь выполняет issuer17 + CI8 controls и **полный**
`local-evidence` pipeline через общий Node22 driver, включая pytest161,
Jest357, typography18, CP1252, routes/inventory, typechecks и обе production
сборки. Требуются Node22 и API + certificate Python requirements; npm ci
с workspace dependencies выполняется заранее. Вывод сообщает новый каталог
evidence вне checkout. Это дольше прежнего controls-only gate, но повторяет
объём GitHub Linux job; native certificate по-прежнему не выдаётся.

CI сохраняет evidence в абсолютный `runner.temp` путь; упавший stage и tail
его лога выводятся в console. Старые local reports stale по fingerprints.
Историческая причина `web_builds` run45361226628 неизвестна из-за утраты
artifact, повторные Node22 сборки прошли. Применение/TDD/риски:
`docs/pgv1314_ci_parity_fix.md`, task manifest
`scripts/pgv1314cert/cifix/files.txt`. Runtime/роуты/образы прежние.


### PGV1314 Windows route streams fix (24.11.2026)

Уточнение к предыдущему CI fix: controls теперь28 (issuer17 +CI11), exact
pytest164 (все161 прежних +3 stream regression), Jest357/typography18 прежние.
На Windows DEBUG от tzlocal/clickhouse в stderr смешивался с routes JSON;
все10 этапов проходили, но итоговый strict JSON parse падал. Для routes
stdout и stderr теперь сохраняются раздельно: routes.log и routes.stderr.log,
оба входят в evidence hashes/artifact. Строгий JSON reader не ослаблен;
ненулевой route exit сохраняет FAIL и console diagnostics stderr.
Workflow/default gate уже запускают этот test module, их команды прежние.
Дизайн/применение: docs/pgv1314_route_streams_fix.md; delta task manifest:
scripts/pgv1314cert/routefix/files.txt. VM images/runtime/routes прежние.

### PGV13/14 — полный акт на PGV-15-образах (ce88414, 24.11.2026)

`HOST_FILES` сертификатора дополнен корневым `files.txt` (манифест поставки,
коммит акта этапа4 ce88414; runtime-байтов не содержит). Классификация
закрыта тестом `test_delivery_manifest_is_host_only_after_docs_commit`
(RED→GREEN; exact pytest-манифест 164→165; product-файлы по-прежнему требуют
rebuild). Сам cert-гейт/CI команды прежние; новый reviewed source — runbook
акта `docs/pgv1314_cert_vm_2026-11-24.md` (прямой local → run → review →
issue на bundle 922ff70c2381; plan/resume не используется, transport evidence
уже в bundle). Роуты/SQL/образы/миграции не меняются; pgv13_certified/task
flags выставляет только `issue` после операторского every-page review.

## PGV-15 — Documents picker/preview/PNG UI (база a224296, 24.11.2026)

**Роуты затронуты: +1 READ-маршрут документации** (`GET /v1/documentation/runs/{run_id}/print-documents`,
операция `documentation.list_print_documents_route`, policy `document.object`,
effects `[read]`, admission `authorize-before-operation`): actual ASGI 285 =
inventory 285, bindings 289 (+1), added/missing=[]; научные пути не
переименованы. Inventory 668→669, OpenAPI/TS (auth01), proxy allowlist
(auth06) перегенерированы (порядок: access_registry → auth01 → auth06 →
inventory). policy_review: +1 классификация +7 reviewed sources. Task-гейт:
`python scripts/pgv15/check_routes_auth00.py` (дифф полной карты с fc510f0 =
ровно 3 added: 2×PGV-13 + 1×PGV-15 / 0 removed; символы роутера,
классификации/binding; basis-каталог V01/P01/P02; read-only листинг без
write-вызовов). Гейты local_gates.py НЕ менялись: корпус PGV-15 —
tests/api/test_pgv15_print_documents_ui.py (штатный pytest tests/) и 4 Jest
suite (штатный jest); auth00/auth01/auth06 проверяют карту.

Субстрат листинга — DocumentDeliveryService.list_print_document_deliveries
(metadata-only: ревизии печатных документов V01/P01/P02 + ГОТОВЫЕ renditions
одной выборкой jobs; ≤3 документа на run). UI: фильтр семейств
«Документы/Паспорта свойств/Визуализации» (default — прежний D01–D12 поток;
D-каталог скрыт в печатных семействах), пикер «Восстановить паспорта»
(single/set/compare по версии через существующие passport-sources/
passport-documents; default set — траектория чекпоинта §8), честные статусы
content (present/missing/corrupt), reused-чекпоинт без ложной копии (AC11),
поллинг job → предпросмотр (PNG — blob того же content-маршрута; ZIP не
рисуется клиентом — состав страниц из frozen metadata) и скачивания
«Скачать PNG» / «Скачать все страницы PNG (ZIP)» + Metadata JSON (PGV-14
output_format/metadata_url). JobPayload получил аддитивные optional поля.
D02 «Паспорт источника» остаётся видом snapshot-каталога D01–D12 и не есть
P01 — подпись разведена, тест-гвард (критерий «D02 не P01», AC22).

RED/GREEN: tests/api 10 RED → 13 PASS (протоколы scripts/pgv15/protocols/
red_python.txt, green_python.txt); Jest 4 suite RED (модули отсутствуют) →
42 PASS (red_ts.txt, green_ts_pgv15.txt); регрессия прежних Documentation
suite 36 PASS. Дизайн/риски: docs/pgv15_documents_picker_ui.md.
Роуты PGV-13/маршруты D01–D12/jobs/renditions/content не менялись; VM
образы/runtime не затронуты; пересборка web-image нужна только при выпуске
новой сборки оболочки (обычный release-путь, без новых зависимостей).

## PGV-16 — Security/retention/ops/coverage (gate `pgv16`, 2026-11-25)

Новый default-гейт `pgv16` (первым в списке — самый быстрый python-корпус):
`pytest tests/api/test_pgv16_security_retention_ops.py` + `unittest
tests.unit.test_pgv16_coverage_gate` + `python scripts/pgv16/coverage_gate.py`.
Покрывает пять честных разрывов spec §11–§13 (строка PGV-16; точки изменения
identity/audit/pins/health/registry):

1. SEC-1 audit (AC11, §11): тройка download_requested/response_stream_started/
   finished и protected_document_viewed — record_mandatory (fail-closed:
   недоступный sink → 503 mandatory_audit_unavailable ДО раскрытия байт),
   решение честно по решающей таблице: allowed/denied/aborted; чужой больше
   не получает «allowed»-запись перед uniform 404.
2. SEC-2 SSRF (AC19): validate_screen_svg отклоняет внешние ресурсы
   (http/https/file/blob/ftp/javascript/chrome href/src/xlink:href) → 422
   invalid_screen_svg; внутренние якоря и data: легальны (паритет
   request-policy контейнера PGV-08).
3. RET-1 retention (§12/§16.1): sweep_retention покрывает печатные
   V01/P01/P02 (registry.list_print_renditions, Memory+Postgres), свой TTL
   CISSTAT_DOCUMENT_RETENTION_PRINT_DAYS (дефолт 30), hold печатного
   документа защищает, basis-артефакты/пины не трогаются (источники и PNG —
   разные сроки), purge — честный tombstone (410).
4. OPS-1 health (§12): /health/ops секция print_renderer — facts-only
   (enabled/transport/readiness/probe_ms), ограниченный probe GET /readyz
   контейнера печати (browser/fonts/bundle+smoke), печатный PNG
   классифицирован ОТДЕЛЬНО от python-матрицы render_dependencies;
   URL/путь IPC/секретов в payload нет; отказ probe не роняет health.
5. COV-1 registry (§5): config/visual_registry.json получил детерминированный
   registry_version (FNV-1a/64 UTF-8 от канонического JSON сайтов — паритет
   с visualRegistryVersion() TS); scripts/pgv16/coverage_gate.py — fail-closed
   CERT-гейт: схема/self-consistency версии, уникальность view_id, известные
   enum'ы, существование render_site/exclusion target-файлов, непустые
   модули, согласованность счётчиков, паритет print-схемы (семейства
   V01/P01/P02, basis-kinds PGV-13, профили §7, лимиты §7). AST-скан исходников
   остаётся jest-оракулом visualExportRegistry.coverage.test.ts (разделение
   труда задокументировано).

Запуск: `python scripts/local_gates.py --only pgv16 --skip-install`.
Изменённые surface: routers/documentation.py (content/preview), visual_exports.py,
document_jobs.py (registry), document_lifecycle.py (sweep/env), main.py (+секция),
print_renderer_ops.py (новый), visualExportRegistry.ts (+версия), config/visual_registry.json
(перегенерирован штатным export_registry.ts), local_gates.py (+гейт). Роуты
HTTP не менялись (added=[]/missing=[] — auth06-паритет проверен).


### PGV-PNG-SSR (27.11.2026)

Default `pgv-png-ssr`:10 payload/SSR tests, renderer tsc и настоящий compiled
htmlWorker на backend fixtures; отсутствующий warnings не ведёт к HTTP500.
`pgv-png-ssr-postgres` opt-in через `--with-pgv-png-ssr-postgres`, требует
disposable `CISSTAT_AUTH_TEST_DSN`, zero/skip/absent DSN означают FAIL.
CI PG16/18 генерирует payload реальным Python upload/freeze/export и вызывает
compiled Node worker. Нужны npm ci и API/native dependencies.

## ADMIN-RESOURCES

Default `admin-resources` runs contracts, shared UI and actual OpenAPI/AUTH00 route
parity including the exact 3 API + 2 page delta from af3c3d9. Native suite requires
all API + scripts/authcert requirements and a disposable PostgreSQL DSN:

```bash
python scripts/local_gates.py --only admin-resources --skip-install
python scripts/local_gates.py --only admin-resources-postgres --skip-install
```

The native gate fails on missing DSN, zero tests or any skipped test. CI runs
contracts on Linux/Windows with Node22 and PostgreSQL16/18 native matrices.
`--with-admin-resources-postgres` also includes it in the default run.

ADMIN-RESOURCES-2: default also runs `tests.unit.test_admin_unlimited` and the
shared UI null/finite25/pending/stale-read tests. The same strict native suite
now applies explicit0039 and covers two real uncertain holds, finite25,
unlimited INTERNAL admission/replay, ordinary/shared-chain denial, audit
rollback, downgrade and schema guards. Missing native execution is not a PASS.
VM schema/activation: `docs/admin_unlimited_vm.md`.

## PGV-PNG-OVERFLOW

Default `pgv-png-overflow`: proof/correlation tests, layout/navigation Jest, actual
AUTH00 routes and unchanged API/page semantics. `pgv-png-overflow-native` (or
`--with-pgv-png-overflow-native`) additionally requires a real test Chromium path
in `CISSTAT_TEST_CHROMIUM_PATH` and disposable `CISSTAT_AUTH_TEST_DSN`. It builds
the real renderer, verifies six Chromium fit/non-fit/probe cases and executes
the actual isolated Python child through the production renderer HTTP handler
and PostgreSQL publication/recovery. Missing prerequisites/zero/skips fail.
Host browser launch is a test adapter; final Docker/UDS/security certification
is separate. CI has Linux/Windows contracts and PostgreSQL16/18 native jobs.

PGV frozen viewport (base8675abc): existing pgv-png-overflow gate includes
root926×354 percentage-style SVG preservation/palette tests. Existing optional
pgv-png-overflow-native also executes scripts/pgv_png_viewport/chromium.cjs
(real926×354/too-wide/too-tall, dimensions/300ppi/paths/fonts/colors) before the
strict four native PG cases, which now use responsive Recharts-format SVG and
CSS-var pixels. No new default gate or catalog relaxation. New oracle is .cjs,
covered by the portable AUTH00 text normalization already fixed in8675abc.


## SVIS-EDA (02.12.2026)

База 91b59e0, manifest `scripts/svis07/`. Новый default gate `svis-eda`
(зеркало `svis_eda_sources.yml`, Ubuntu/Windows): unittest
`tests.unit.test_svis07_eda_meta` + `tests.api.test_svis07_eda_http` +
Jest `packages/ui/lib/scientificEdaSource.test.ts`,
`packages/ui/components/svis07-eda-source-wiring.test.tsx`. Гейт держит
источники EDA/IH и задач (SVIS-07, upgrade_science_visual.md §6
SVIS-07): честный уровень ДИ ACF/PACF из фактического alpha
(захардкоженные «95%» убраны) с фактами метода движка
(acf_method/pacf_method/ci_basis) и строкой метода/лагов на экране;
IH — факты оценщика/перестановочного baseline/FDR и знаменатели строк
условной карты (NaN-бины названы явно «Пропуски (NA)»); фазовые
границы сезонности из факта базиса (±1,96·SE), value-единицы осей из
доверенного слоя SVIS-02 (seasonality/structural/stationarity/
distribution); структурные сдвиги — строка метода (PELT/Холм/CUSUM
5%), статистика Чоу рядом с p, ось — порядковый номер наблюдения;
отбор признаков — ассоциация ≠ причинность (константа слоя), честный
VIF-зажим («∞»/«не рассчитан» не подменяются числами), p-экстремумы
как явные границы («<0,0001»/«≥0,9999»), знаковый домен матрицы;
знаменатели окон валидации; fold-важность — метод/усреднение/число
folds/единица из фактов без причинных формулировок; producer-адаптеры
переносят факты в frozen срезы (legacy — честное отсутствие). Общий
корпус фикстур `scripts/svis07/fixtures/eda_source_fixtures.json`
валидируется РЕАЛЬНЫМИ функциями обоих рантаймов. Роуты не затронуты;
после staging manifest: `python scripts/local_gates.py --only svis-eda,auth00 --skip-install`.


## SVIS-10 — общий print presenter

Default `svis-print`: Python bridge/identity/HTTP binding + настоящие Recharts
Jest + renderer build. Dependencies: Python3.12, requirements.txt,
apps/api/requirements.txt, requirements-dev.txt; Node22 + npm ci. Linux/Windows
CI — `.github/workflows/svis_print.yml`.

`--only svis-print-native` либо `--with-svis-print-native`: renderer build,
реальный Python wire → compiled htmlWorker → JS-off Chromium. Обязательно
задать CISSTAT_TEST_CHROMIUM_PATH к исполняемому браузеру; отсутствие/ошибка
browser — FAIL. Локальный gate не сертифицирует VM/PG/UDS sandbox. Native
Ubuntu CI устанавливает pinned Playwright Chromium явно. A4 и pagination
проверяются пиксельным PNG/DOM oracle, малый figure и огромная таблица —
честным overflow, без скрытой обрезки. См. docs/svis10_shared_print_adr.md.


### SVIS-10 hotfix01 — DKT-3

`svis-print` также запускает существующий `packages/ui/dkt3-chart-vars.test.ts`:
локальные hex-литералы в графических компонентах запрещены. Это обязательная
зависимость для изменений общей source/print палитры; whitelist не расширен.
Для NA с фиксированной светлой заливкой матрицы используется существующая
текстовая роль `CHART_VARS_LIGHT["chart-axis"]`, включая тёмную тему страницы.
Адресный гейт дополняет полный `jest`; успешный `svis-print` не заменяет
`npm run test:ci` перед push. Состав тестов, skips и exact PGV1314 catalog
данным hotfix не меняются.


### SVIS print defects — декомпозиция и таблицы «Валидации»

Дефекты UI-приёмки 14.12.2026 закрыты без новых роутов/DTO/миграций
(docs/svis-print-defects/design.md). Покрытие распределено по существующим
гейтам, состав шагов GATES не менялся:

- `svis-print` — bridge-тесты shared kind=scientific (axes/legend_ordering/
  units из presentation, wire {kind, presentation, series_data} на верхнем
  уровне) и shared_table «Валидации» (column_specs/labels/notes в spec);
  Jest SSR-оракул печатной геометрии ScientificChart (полная ширина между
  полями, 37.5% высоты листа, легенда из реальных серий, deterministic SSR).
- `svis-upload-source` — frozen срез декомпозиции несёт shared_chart
  kind=scientific из показанных точек (units XOR, hex светлой карты,
  role component); неканоничная точка — честный отказ от модели
  (legacy-ветка печати сохраняется).
- `svis-validation-preprocessing` — каноническая таблица срезов
  «Валидации»: data_types из type_profile (экранная матрица), обзоры из
  items, сводка проверки в notes; прежние ключи среза сохранены.
- `svis-sheet` — science metadata для kind=scientific (показанные
  диапазон/точки из series_data, observed не фабрикуется) и displayed_rows
  таблиц проверок.
- AUTH-00 — обновлены source_fingerprints изменённых reviewed-источников
  (inventory.py --write); counts/entries/роут-карта без изменений
  (API 293 / bindings 297 / entries 687, added/missing []).


### SVIS-11 — научный лист A4

Исправление validation PNG source (14.12.2026, база 5984998): существующий
`svis-sheet`/CI Ubuntu+Windows собирает также
`ValidationPrintAcceptanceTests` из `tests.api.test_svis11_1_source_acceptance`.
Реальный multipart CSV → `/dataset/validate` → экспорт всех девяти таблиц
без подтверждения «Структуры» проверяет сохранённый date_column, shared_table
и реальный worker payload builder. Дополнительно: lazy transfer, чтение
frozen даты без SessionStore fallback, версия result_ref при смене только
даты, immutable история, отсутствие выдуманной даты и stale CAS отказ.
Новых default gates/CI dependencies/Jest-кейсов нет; точный PGV1314 каталог
не меняется. Дизайн/поставка: `docs/validation-png-source/`.

ARP-08 pin hotfix (14.12.2026): адресный список проверки также включает
`admin-resources`. Его `scripts/arp08/verify.py --check` строго сравнивает
hash ВСЕХ `inventory.entries`, включая номера строк evidence. После reviewed
сдвига source lines в session.py на +6 (67 entries, семантика прежняя)
обновлён только `inventory_entries_sha256` в `docs/arp08/contract-baseline.json`.
wire/SQL baseline и сам verifier прежние; сравнение не ослабляется. Любой
следующий drift по-прежнему требует отдельного review. Подробности и RED/GREEN:
`docs/validation-png-source/arp08-pin-hotfix.md`.

`svis-sheet` входит в default; CI `.github/workflows/svis_sheet.yml` повторяет
его на Ubuntu/Windows. `svis-sheet-native` — отдельный обязательный Linux CI
с реальным Chromium; локально `--with-svis-sheet-native` либо
`--only svis-sheet-native` при заданном `CISSTAT_TEST_CHROMIUM_PATH`.
Отсутствие браузера/сборки/тестовых входов — FAIL. Проверяются размер plot-frame,
источник/счётчики, видимый цвет/легенда, полный состав строк/ячеек, повтор
заголовков/шкал, P01/P02, pHYs300, детерминированность, отказ oversized row и
page budget, API binding каждого настоящего ZIP + tamper rejection.


### SVIS-11.1 — приёмка метаданных исходного ряда

`svis-sheet` дополнен `tests.api.test_svis11_1_source_acceptance` и
`packages/ui/lib/svis11_1.test.tsx`, серверным demo catalog parity. Проверяются
настоящий multipart upload, отказ поддельного id/version/CSV до мутации, обычный
файл с теми же байтами, eager/lazy source facts, idempotency, metadata-only
изменение ref, session JSON и run-restore, календарные UTC-типы тиков и DST.
`svis-sheet-native` дополнительно запускает `scripts/svis11_1/run.py`: реальный
HTTP source → durable print input → compiled worker → JS-off Chromium, 147
наблюдений/3 разрыва, имя/demo/усл.ед./раздельные времена, A4 300ppi, 35–40%,
без переполнения/сетевых запросов; 15 исторических SSR сравниваются с oracle
чистой базы2f6b86e. Это локальная регрессия, не PGV13/14 VM certification.


PGV-DISTRIBUTION-3 (04.12.2026): existing `svis-sheet` / `svis_sheet.yml`
включает HTTP upload→distribution→response-bound общий экспорт без SVG,
проверки несовпадения признака/ref, идемпотентности и одиночного legacy.
Jest проверяет одну кнопку и три настоящих fixed-size графика/NA KDE.
`svis-sheet-native` дополнительно запускает `scripts/distribution_triptych/run.py`:
реальный Python→compiled htmlWorker→Chromium, 100% полезной ширины и 37,5%
высоты A4, 300ppi, no overflow/network и исторический SSR. Отсутствие браузера
останавливает opt-in gate с ошибкой. URL/HTTP methods/permissions без изменений;
composition=distribution-triptych/1 — явно разрешённый вариант существующего view.

PGV context identity fix (14.12.2026): тот же `svis-sheet` включает три
регрессии `DistributionTriptychTests`: одинаковые значения после выбора
признака/даты получают отдельный response-bound ref для нового контекста;
eager/lazy freeze не смешивают контексты; старый svis.source/2 не изменяется.
Повтор в том же контексте идемпотентен, устаревший экран по-прежнему получает
409 без новых артефактов. В native source fixture тот же HTTP переход
проверяется до реального Chromium PNG для demo/constant/retail. Новые роуты,
миграции, зависимости и workflow не добавляются.

PGV13/14 OCR v2 (04.12.2026): default `pgv14` и Linux/Windows matrix дополнены
`tests.unit.test_pgv13_ocr_pipeline`. Тот же модуль включён в точный pytest
inventory полного `pgv1314cert local`. Gap metadata controls находятся в
`tests.unit.test_pgv14_accept`. Explicit pixel controls:
`python -m unittest scripts.pgv13accept.test_ocr -v` (Tesseract rus/eng;
на Windows без Tesseract это не заменяет VM-проверку). Они проверяют исходные
diagnostic PNG crops, малые числа/кириллицу и точные counts. Routes/guards/runtime
без изменений; AUTH00 обновляет только reviewed-source hashes.
Host-only пакет не требует image rebuild. Старые local/native reports не
переиспользовать: порядок свежей полной приёмки — `docs/pgv1314_ocr_v2.md`.

PGV1314-LIMIT-CONTROLS (06.12.2026): существующий default `pgv1314cert`
включает `scripts/pgv1314cert/test_limit_controls.py` через SELECTION полного
Node22 local. Проверяются настоящие compiled v2 validator и Python builders;
exact pytest catalog дополнен без удаления старых cases. Linux/Windows controls
сохраняют независимые HTTP-status/code/retryability/header/output mutants и
allowlisted failure-diagnostics control в `test_pgv1314_certification.py`.
Для focused проверки сначала собрать renderer, затем
`python -m pytest scripts/pgv1314cert/test_limit_controls.py tests/unit/test_pgv1314_certification.py -q`.
HTTP routes/guards/runtime прежние; AUTH00 обновляет reviewed sources/hashes.
Это host-only fix harness; реальный Native413/Chromium остаётся обязательным
на VM. Новый local/native и per-page review — `docs/pgv1314_limit_controls_fix.md`.

## PGV-SVIS-PASSPORT-SOURCES (09.12.2026)

Паспорт start индексируется для печати в момент promotion, до modeling_entry.
В `pgv-png` добавлены PassportDocumentsPanel и passportDocuments client tests:
start-only → Single/A4; явное восстановление legacy-источников и отказ/retry.
`pgv-png-postgres` дополнен `test_pgv_passport_sources.py`: настоящий demo upload,
остановки, start, read-only список, POST recovery без SessionStore/науки,
целостность, идемпотентность/гонка, CSRF, uniform foreign/missing404 и storage503.
CI pgv_png_fix.yml автоматически выполняет эти же команды на PG16/18.
Новый случай `pgv-png-overflow-native` проверяет demo→capture→P01→AUTH13→
реальный Chromium→download/reopen/replay со снятой research-cookie.

Добавлен ровно один API-маршрут POST
`/v1/documentation/runs/{run_id}/passport-sources/recover` (write object ACL).
AUTH00/01 и compiled first-party proxy allowlist обновлены; исторические
route-delta validators admin_resources/pgv_png_overflow допускают ровно эту
просмотренную добавку, все прежние semantic comparisons сохранены.

## ARP-05 (11.12.2026)

Default `admin-resources`: PersonalProfileEditor/client tests, strict native
coverage unit и exact ARP-05 route delta. POST access-context read-only и оба
fixed first-party proxies проверяются вместе с прежними диагностикой/lifecycle.
Старые numeric/internal формы и scientific coverage oracle остаются в корпусе.
`admin-resources-postgres` требует семь непустых suites: прежние ARP00…04 +
ARP05 HTTP/PG. Missing DSN/empty suite/любые skips — отказ. CI admin_resources.yml
использует тот же runner на PostgreSQL16/18; нового workflow/dependency нет.
Native проверяет no-write RO/RR snapshot/concurrent read, approved source allowlist,
binding/CSRF/owner refusals и expired trial→read→prepare→preview→issue→login→upload.
Тестовые source capacities не являются production-настройками.

## ARP-06 — понятный отказ после proof (12.12.2026)

`auth04` автоматически включает tests/unit/test_auth04_arp06.py через прежний
pattern test_auth04*.py: bounded/foreign/mixed refusal и строгий native coverage.
`auth06` добавляет arp06-login.test.tsx и прежний auth19-login.test.tsx: password/
email/OIDC/selection сообщения, отсутствие navigate/refresh на отказе, очистка
старых account choices при смене логина/начале заново и удаление URL secrets.
`auth19-postgres` и прямой CI scripts/auth19/verify_postgres.py требуют обе
непустые suites: прежний test_auth19*.py и новый test_arp06_login.py. Missing DSN,
пустая suite или любой skip — отказ. CI auth19 PG16/18 уже устанавливает полный
apps/api stack, новые зависимости/workflows не нужны. Старые AUTH04/05/19
проверки сохраняются; default unit гейт не является native доказательством.
URL/методы/registry/proxy DTO неизменны. AUTH00 обновляет reviewed sources,
post-proof observed policy и fingerprints; admission/эффекты прежних entries
не меняются. ASGI parity и полный дифф entries проверяются отдельно.

### SVIS — EDA PNG активной вкладки (15.12.2026)

Существующий `svis-eda` / Ubuntu+Windows workflow включает API/asset tests,
UI всех43 вкладок10 остановок и compiled SSR `scripts/eda_tabs/verify.py --check`.
В `config/eda_print_scenes.json` закреплены tab/source/view/section и полный
состав рядов каждого графика; отсутствие companion series — отказ в обоих
schema validators и renderer. Методы Pearson/Spearman и expanded identity
проверяются явно. Старые preprocessing/upload/passport paths регрессируются.
API/web Docker stages копируют новый JSON; API проверяет denominator43.

Source/registry/scenes twins и mutation versions генерируются штатно; AUTH00
обновляется после review. HTTP paths/methods/DTO/admission и SQL прежние.
ARP08 entries pin менять только при фактическом reviewed entry delta;
верификаторы не ослабляются. Полный протокол Node22 включает обе production
сборки; он не выдаёт native PNG/VM/Windows-сертификат. Поставка/приёмка —
`docs/eda-tabs/`, full worklog15, safe changed/new ZIP.

### Демо-датасеты: единицы осей X/Y и остановка «График» на demo_finance_ohlcv (16.12.2026)

Точечная правка витрины «Загрузки». Покрытие — СУЩЕСТВУЮЩИМИ гейтами, состав
шагов GATES в `local_gates.py` НЕ менялся: единицы и дефект графика закрыты
списками `svis-sheet` (demo_catalog.cjs --check + unittest
tests.api.test_svis11_1_source_acceptance — новые DemoCatalogUnitsTests для
всех четырёх демо, и Jest TsAnalysisUpload.test.tsx — новый корпус
«Демо demo_finance_ohlcv: остановка „График“ при первичной загрузке») и
`svis-upload-source` (units XOR на ответах ряда; научная форма остановки),
`svis-dataset-meta` (доверенный слой column_meta_block), `svis-temporal`
(SVIS-03 ряд). AUTH-00: роуты НЕ затронуты — все 687 entries/counts/policies
прежние (API 293), штатный `inventory.py --write` обновил только
source_fingerprints четырёх изменённых reviewed-источников; карта роутов
без изменений. Поставка/приёмка/VM — `docs/demo_units/`, протокол —
`scripts/demo_units/protocols/gates.txt`.

### Демо demo_finance_ohlcv: первичный рендер остановки «Распределение» (16.12.2026)

Продолжение точечной правки витрины «Загрузки» после релиза DEMO-UNITS
16d8078: остановка «График» переведена на displayedFeature, а «Распределение»
осталась на зафиксированном selectedFeature -- при честной нефиксации признака
(ПРОГР-25-A: 5 числовых кандидатов, рекомендация open) эффект молча выходил,
запрос /dataset/distribution не уходил вовсе, остановка рендерила «—»/«Нет
данных»/«Статистика недоступна». Исправление -- чтение распределения и
описательной статистики по ОТОБРАЖАЕМОМУ признаку селектора (GET-only,
фиксация осталась исключительным правом явного выбора, ПРОГР-25-B не
нарушена); экспорт привязан к показанному ответу; пометка рекомендации
честно называет ОБЕ остановки. Покрытие -- СУЩЕСТВУЮЩИМИ гейтами, состав
шагов GATES в `local_gates.py` НЕ менялся: новый Jest корпус «Демо
demo_finance_ohlcv: остановка „Распределение“ при первичной загрузке»
(3 теста) входит в список `svis-sheet` (TsAnalysisUpload.test.tsx); смежные
наборы upload-* / useTargetColumn / database -- зелёные. Репродукция дефекта:
HTTP-контур `scripts/repro_finance_distribution.py` (бэкенд отдаёт
распределение по всем числовым колонкам, 200/500 точек, units доверенного
слоя -- дефект фронтовый) + RED-фаза Jest. AUTH-00: роуты НЕ затронуты --
все 687 entries/counts/policies прежние (API 293), штатный
`inventory.py --write` обновил только source_fingerprints двух изменённых
reviewed-источников (TsAnalysisUpload.tsx и local_gates.md -- этот раздел);
карта роутов без изменений.

## MODELING-PNG — active scientific results and full print width (16.12.2026)

База 8c83be6. В svis-modeling добавлены unit/HTTP/UI проверки моделирования,
сборка renderer и scripts/modeling_png/verify.py --check: реальные frozen HTTP
ответы -> worker wires -> compiled SSR и отрицательные контроли. Native width
oracle запускается отдельно scripts/modeling_png/chromium.cjs с явным
CISSTAT_TEST_CHROMIUM_PATH; автоматической установки браузера нет. Границы и
полный аудит 11 остановок + panel: docs/modeling-png/design.md.


## Modeling structured reports (85dec67)

`svis-modeling` дополнен tests.unit.test_modeling_reports,
tests.api.test_modeling_reports, reportTable/modeling-data-export Jest и
scripts/modeling_reports/verify.py --check (real HTTP -> compiled SSR).
`pgv-png-overflow-native` дополнен verify.py --native: две формы A4,
полная multiset-проверка всех ячеек/продолжений, page budget negative control,
физическое PNG 300 ppi, сетевых запросов нет. Native без реального Chromium
не запускается и не считается пройденным. Пересборка API/web/renderer обязательна.
POST /visuals: прежний PNG 202; format=data только Modeling, ZIP 200,
тот же owner/selection/CAS контур, без создания job и lazy artifacts.


## Modeling PNG archive boundary (db205d8, 17.12.2026)

svis-modeling: новый tests.unit.test_modeling_page_sets; после renderer build —
tests.api.test_modeling_render_lifecycle (actual worker READY + HTTP download,
production TS assembler, controlled nonvisual PNG, replay и corrupt coverage).
modeling_reports native:12representations×2A4, every-page PNG->production archive
->apps.api.print_page_sets.validate_page_set. Ни layout-only, ни SSR-only не
являются publication/visual acceptance. P01/P02/v1 сохраняют прежние проверки.

## MODELING-VOLUMES — 17.12.2026, база 3abc380

`svis-modeling` расширен collection/1 unittest boundary, real HTTP → production
TS assembler → worker/ready/download/replay и UI PDF/volume preview. Новый TS
assembler test входит также в print Jest selection; точный PGV1314 каталог
обновлён без удаления прежних имён. CI svis_modeling_sources Ubuntu/Windows
вызывает тот же default gate без новой pytest-зависимости.
`pgv-png-overflow-native` дополнен `scripts/modeling_volumes/verify_native.py`:
реальные >20 страниц обеих A4/PNG/PDF, все frozen cell fragments, тома/фолио,
PDF searchable Cyrillic/embedded fonts, затем тот же Python production
validator. Missing Chromium — отказ, skip не PASS. SSR/controlled bytes не
являются native/VM свидетельством.

Вся job сохраняет 8 MiB request / 50 MiB output / 60 s и существующий admission;
collection ceiling — 5×20 страниц, старые page_set/1,/2 максимум20.
Stage: `git add --pathspec-from-file=scripts/modeling_volumes/files.txt`, затем
`python scripts/local_gates.py --only svis-modeling,svis-freeze,svis-print,svis-sheet,pgv-png-overflow,admin-resources,auth00,pgv1314cert --skip-install`.
Полный default gates/CI выполняются перед production по регламенту.

### MODELING-VOLUMES: pypdf7 fixture hotfix (17.12.2026)

В pypdf7 удалён PdfWriter.add_js; прежний negative PDF fixture падал до
validate_collection. Fixture теперь формирует настоящую page /AA /O JavaScript
action через generic PDF objects, проверяет сохранённые /S и /JS и требует
точную ошибку PDF active content. Совместимость проверяется на pypdf6 и7 без
пина/отката библиотеки и без skips. Runtime/CI dependencies и состав GATES
прежние; existing svis-modeling собирает тот же98-test первый шаг.
Hotfix накладывается поверх cisstat-modeling-volumes-pdf-3abc380.zip:
`git add -f --pathspec-from-file=scripts/modeling_volumes/pypdf7_hotfix/files.txt`,
затем `python scripts/local_gates.py --only svis-modeling,auth00 --skip-install`.


### Modeling native verifier import hotfix (17.12.2026)

`pgv-png-overflow` дополнен `tests.unit.test_modeling_volumes_native`: отдельный
изолированный Python-процесс без ambient PYTHONPATH, реальный production
validator и контролируемые bytes PNG21. Проверяет импорт apps, отказ на
повреждённом ZIP, ненулевой exit дочернего процесса и обязательный native
browser guard. Это contract regression, не native rendering certification.

`verify_native.py` сам добавляет ROOT в sys.path, как другие CLI проекта,
и импортирует validator/PdfReader до тяжёлого рендера. Native-команда,
Chromium requirement, check=True, четыре корпуса, поиск кириллицы и проверка
встроенных PDF-шрифтов остаются прежними. Не нужно задавать PYTHONPATH в CI.

После распаковки delta на9246b7189e1af7459935dbc831ef52eab048ce39:

```powershell
git add -f --pathspec-from-file=scripts/modeling_volumes/native_import_hotfix/files.txt
python scripts/local_gates.py --only pgv-png-overflow,auth00 --skip-install
```

Затем полный штатный default прогон и новый commit/push тимлидом. GitHub
pgv_png_overflow.yml повторяет strict native gate на disposable PG16/18.
Без реального browser/DSN не выдавать contract PASS за native PASS.
Hotfix не меняет runtime/Docker inputs и сам не требует VM rebuild/apply.


Modeling PDF bridge (da9a4ea, 18.12.2026): svis-modeling теперь включает
tests.api.test_modeling_pdf_bridge. Реальный protected adapter + Execution
и bounded Python child, общий dispatcher/validators, guarded publication,
HTTP download/replay. Authority SQL заменена явным in-memory test double;
Chromium/PG/VM certification этим не заявляются. Native renderer corpus
прежний; новая проверка закрывает последующую API AUTH13 bridge boundary.


### PA-03 — общий shell и MONO (23.12.2026)

- `jest`: shared shell в двух реальных page wrappers, ADMIN baseline,
  guest/keyboard/hash, authoritative transport/context fence, exact CU,
  countdown без polling, explicit select/uncertain outcome.
- `auth19-postgres`: existing `test_auth19*.py` discovery включает
  `test_auth19_pa03_select.py` (4 собственных native cases, без повторного
  сбора унаследованных fixtures): password/email/OIDC rotation, family,
  absolute/auth_time/epoch/scopes, MFA proof и rollback. PostgreSQL 16/18 CI
  остаётся прежним. SELECT-02/03 PA00 переведены в успешные инварианты явным
  reviewed transition; demo-touch observation не изменён.
- `auth00`, `auth01`, `auth06`, `admin-resources`, `pgv-png-overflow`:
  actual route surface и reviewed fingerprints; новых routes/DTO нет.
- `pgv16` / visual registry coverage: одна точная controls-exclusion бизнес-
  таблицы кабинета; 92 scientific sites сохранены.
- Локально свежая disposable БД: `python scripts/pa03/run_local_postgres.py`
  (требуется dev-only pgserver). Строгий required runner CI остаётся
  `python scripts/auth19/verify_postgres.py` с disposable DSN.
- Реальные обе Next оболочки: `node scripts/pa03/verify_ui.cjs` после builds,
  с `CISSTAT_TEST_CHROMIUM_PATH` (runner сам запускает обе собранные оболочки на loopback). Синтетические
  first-party ответы не являются проверкой production AUTH/VM.


### PA-04 — MULTI и demo projection (24.12.2026)

- `auth19`: additive DemoProjection/PersonalTrialProjection/CampaignDemoProjection
  contracts, strict dates/privacy and finite own analysis budget under unlimited
  plan ceiling. Existing missing-DSN/skip fences remain required.
- `auth19-postgres`: existing `test_auth19*.py` discovery automatically includes
  `test_auth19_pa04_projection.py` (5 own cases, no inherited duplicates):
  OWNER/MEMBER resources, campaign window/retention, own participant isolation,
  real personal trial and superseded trial after a real issued period, no-touch.
  Existing native chain PA00/01/02 stays mandatory. CI PG16/18 workflow unchanged.
- `jest`: both real account pages, MULTI finance/privacy, two demo cards,
  one shared snapshot/focus coalescing, explicit confirmed enter/resume/leave,
  uncertain POST, one-time invite code across resource refresh, exact wallet/
  package micro-CU, canonical string bytes and per-item ceilings.
- `auth01`: reviewed additive optional `demo` on existing overview/1; generated
  OpenAPI/TS checked. No new URL/operation/proxy binding or SQL migration.
- `auth00`/`auth06`, `admin-resources`, `pgv-png-overflow`, `pgv16`: actual routes,
  reviewed source fingerprints, existing route-delta guards/ADMIN wire, visual
  coverage. `scripts/pa04/verify_ui.cjs` runs real built loopback Next shells with
  controlled first-party replies; it does not certify external CI or VM.
- `python scripts/pa04/run_local_postgres.py`: optional fresh-cluster helper
  (dev-only pgserver). Required CI entry remains auth19/verify_postgres.py.


### PA-05 — список и возобновление

`auth19` подхватывает `test_auth19_pa05_runs.py`: bounded metadata/stat source
probe, закрытая availability и реальный DataFrame guard до restore writes.
`auth19-postgres` (existing discovery/CI) включает PA05 scoped paging/member/
no-touch, no-history demo isolation и настоящий raw restore того же run без
нового analysis claim. Отсутствие disposable DSN/skips не являются PASS.

Jest: `pa05-runs.test.tsx`, `personalAccountRuns.test.ts`, existing
`researchOwnership.test.ts`, PA00–04 и scientific registry coverage. Список —
business controls с точечным exclusion; scientific coverage не ослабляется.
Обе web builds обязательны. Chromium `scripts/pa05/verify_ui.cjs` использует
собранные страницы и синтетические first-party ответы (отдельно от SQL authority).
Маршруты: existing runs/restore/progress, `check_routes`, AUTH00 source/INDEX
parity и AUTH01 generated DTO. Новые HTTP paths/операции не требуются.


### PA05 CI fix — light contracts / native raw guard

AUTH19 contracts устанавливает только scripts/auth19/requirements.txt, как
Linux/Windows jobs. Unit test_auth19_contract_imports.py проверяет discovery
в свежем Python-процессе при недоступном научном runtime, даже если локальный
Python уже содержит scipy. Child только собирает тесты, не запускает их
рекурсивно. UTF-8/cwd заданы явно для Windows.

RawRestoreGuardTests перенесён в integration/test_auth19_pa05_runs.py и явно
включён в load_tests. Все assertions раннего 402 до state writes сохранены.
Native AUTH19 по-прежнему требует apps/api/requirements.txt + AUTH19 deps и
реальный disposable PostgreSQL; PA05 helper строго требует 5 tests / 0 skips.
Requirements и workflow matrices не меняются. Точный чистый повтор: создать
fresh venv без system-site-packages, установить только AUTH19 requirements,
затем выполнить тот же unittest discover -s tests/unit -p "test_auth19*.py" -v.


### PA-06 — полная приёмка личного кабинета

Default gate `personal-account` проверяет 33 AC bindings и строгую проверку
partial/missing evidence; те же light unit cases автоматически входят в
existing AUTH19 Linux/Windows discovery (без scientific imports).
`--with-pa06-browser` добавляет gate после Jest/typecheck:all, затем заново
выполняет build:all (typecheck:all удаляет .next) и browser: реальные обе оболочки,
3 widths/2 themes, keyboard/history/roles, explicit resume/restore, строгая
проверка ширины всего document (старый panel-only допуск не используется).
Требуются Node22 как CI и explicit CISSTAT_TEST_CHROMIUM_PATH.

Full default local gates с browser: python scripts/local_gates.py --skip-install
--with-pa06-browser. Источники/карта должны быть reviewed/staged до проверки,
не изменяться во время прогона. PGV1314 default выполняет полный внутренний
CI procedure: renderer/pytest/Jest/typography/typecheck/обе web builds.
Native authority separately: python scripts/pa06/run_native.py создаёт fresh
loopback PostgreSQL для AUTH19/PA00–05, AUTH12, AUTH21, AUTH24, AUTH16; результат
без skips, никаких production DSN. Новый native INTERNAL MONO case автоматически
входит в existing AUTH19 native discovery и имеет отдельный локальный proof.

Финальная проверка после всех запусков: python scripts/pa06/verify.py --check.
Missing native/browser/full-gates/builds либо неизвестные AC proof отклоняются.
Browser APIs синтетические и не заменяют real SQL wallet/claims/resource races.
Matrix/scripts/pa06/acceptance.json и verification.json входят в ZIP вместе с
protocols/source hashes/worklog и coherent VM runbook. Нового workflow нет.

### PA-06 — Windows UTF-8 hotfix

В default personal-account добавлен scripts/pa06/windows_locale_check.py:
весь лёгкий AUTH19 corpus исполняется с cp1251 и cp1252 по умолчанию для
Path text I/O. Явные encoding сохраняются; это переносимая эмуляция файловой
кодировки, не настоящий Windows kernel; контроль работает и при -X utf8
на хосте. Existing AUTH19 Linux/Windows CI
автоматически получает три новых unit regression через test_auth19*.py:
setup/source-only, чтение/запись завершённого evidence, отказ на invalid UTF-8.
Кодировки файлов PA06 заданы явно; PYTHONUTF8 не используется как обход.
Новых workflow, API/Next маршрутов, DTO, DDL, runtime или image изменений нет.
Ревью/staging hotfix: scripts/pa06/encoding-fix-files.txt; протоколы отделены
от исторической полной приёмки PA06 в encoding-fix-protocols/.

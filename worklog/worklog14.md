# CISStat TS Analysis — Worklog

---

## ADMIN-RESOURCES-3 — дистинктивный код неготовности ресурсной схемы (05.12.2026)

База main@8a884660. Оператор сообщил дефект панели /admin/resources на
datasetup.ru: «Управление ресурсами временно недоступно. Подтвердить вход
заново» при полностью валидном личном входе администратора с MFA. Задача
ADMIN-RESOURCES-2 выполнялась коллегой; проект/риски: docs/
admin_resources_schema_gate.md, применение: docs/admin_resources_schema_gate_vm.md.

Исследование: образы сервера работают на ревизии 7649beca, чей
ResourceAdminService при каждом lookup/show/allocate вызывает check_schema
цепочки 0038→0039 (checksum/объекты/triggers, fail-closed). Ресурсные
миграции на VM не применялись: 0038 и 0039 остались на стадии поставки ZIP.
AuthSchemaNotReady перехватывается общим boundary и превращается в безличный
503 auth_authority_unavailable; UI не находит код в карте сообщений и для
статуса вне 401/403/422 показывает фолбэк с безусловно приклеенной ссылкой
повторного входа, которая не может помочь. Код коллеги при применённой схеме
корректен: существующая native suite 19/19 PASS на реальном PostgreSQL 16.2
(disposable pgserver в процессе pytest; первый прогон с отдельного
вспомогательного процесса честно упал — pgserver гасит сервер при выходе,
раннер сохранён в scripts/admin_resources_fix/run_native.sh).

### TDD

RED на реальном HTTP/PG: валидный named ADMIN/MFA сеанс на базе без
0038/0039 получает 503 auth_authority_unavailable (категория
AuthSchemaNotReady в журнале) — точный прод-механизм; UI RED: при
503 auth_authority_unavailable рендерится «Подтвердить вход заново» (точный
симптом), для resource_schema_not_ready нет эксплуатационного текста.
GREEN: lookup/show/allocate проверяют схему через _check_schema, переводящий
AuthSchemaNotReady в 503 resource_schema_not_ready (AuthHTTPException проходит
boundary без изменений); код добавлен в общий каталог _MESSAGES по прецеденту
ADMIN-RESOURCES-2. Новый native сценарий проверяет все три эндпоинта,
затем применение миграций тем же сеансом возвращает 200 без повторного входа
(валидация ранбука). ResourceFailure несёт status/relogin: ссылка повторного
входа только для 401/403 (403 mfa_required сохраняет прежний безопасный
return-to), для 5xx/404/409/422/network — нет; прямые setError сбрасывают
stale relogin-флаг. Native 20/20 PASS (19 прежних без ослабления), unit-гейты
admin-resources 11/11, UI 10/10 (8 прежних без изменений), AUTH-00 unit 63/63.
Граница: полный npm run test:ci в песочнице не запускался — затронутая
UI-поверхность ограничена suite'ом AdminResources (единственный импортёр
lib/adminResources.ts).

### Роуты не затронуты

Фактическая ASGI-сверка PASS: actual 288 = inventory 288, bindings 292,
entries 680, added=[]/missing=[]; дельта против af3c3d9 — ровно аддитивный
набор ADMIN-RESOURCES (3 API + 2 страницы), existing_route_semantics_preserved.
URL/method/permissions/DDL не менялись; затронут только текст ошибки трёх
существующих эндпоинтов. Новых discovery-surfaces нет; fingerprints обновлены
inventory.py --write, --check PASS — ровно 6 строк хешей изменённых
исходников, counts прежние. scripts/local_gates и карта роутов правки не
требуют: новые тесты лежат в уже включённых в гейты файлах
(test_admin_resources.py, AdminResources.test.tsx), каталог _MESSAGES не
меняет счётчиков. check_routes PASS (protocols/green_check_routes.txt).

### Финал поставки

Сборки: typecheck обеих оболочек и обе Next production builds PASS
(NEXT_TELEMETRY_DISABLED=1; два «Compiled successfully»). Evidence —
scripts/admin_resources_fix/protocols/ (red_evidence.txt, green_native_full,
green_unit_gates, green_jest_admin, green_auth00_units, green_check_routes,
green_index_parity, green_typecheck_builds). Восстановление сервиса на VM —
шаг A (docs/admin_resources_schema_gate_vm.md): apply/check unlimited_migrations
в контейнере cisstat-stack-api-1 БЕЗ пересборки образов (проверка схемы
per-request); фикс кода — шаг B, coherent release трёх образов по
docs/pgv13_release.md после push тимлида; одиночный base-only API up
запрещён из-за потери IPC. Секреты VM не извлекались, commit/push не
выполнялись, INDEX-parity подтверждена временным отдельным index, основной
Git INDEX/HEAD/refs не менялись. Поставка: download/cisstat-admin-resources-schema-gate.zip,
21 файл + delivery.json по manifest scripts/admin_resources_fix/files.txt;
CRC/точный состав/байты поставки проверены pack_zip.py (SHA256 в чате).

### Применение шага A на VM (05.12.2026, по переданным выводам bash-команд)

docker exec -i cisstat-stack-api-1 python -m apps.api.billing.unlimited_migrations
--apply → {"schema": "0039_resource_unlimited", "ready": true, "changed": true}
(цепочка 0038→0039 применена в одной транзакции); повторный --check →
{"schema": "0039_resource_unlimited", "ready": true, "changed": false}
(idempotent; валидны checksum/объекты 0038, три guard'а 0039 и auth39_plan_guard);
curl -fsS https://api.datasetup.ru/health → {"status":"ok"}. Схема готова,
проверка per-request — перезапуск контейнеров не требовался и не выполнялся.
Пользовательская приёмка панели /admin/resources оператором в UI пока не
подтверждена; фикс кода (шаг B, coherent release трёх образов) остаётся на
review/push тимлида — до него панель при новой неготовности схемы покажет
эксплуатационный текст с новым кодом только после обновления образов.

### Приёмка UI: lookup/show OK, apply 503 — диагностика (05.12.2026)

Приёмка оператора: карточка «Мой аккаунт» отрисовалась (lookup/show 200,
can_unlimit=true — заголовок «Все ресурсы без ограничений» рендерится только
при нём), но «Применить ресурсы» (no-op apply: limits null ×3, concurrency
null, credit 0) вернуло безличный текст. По карте сообщений UI 7649beca этот
текст = любой ответ со статусом ∉{401,403,422} и кодом вне карты: 503
auth_authority_unavailable (boundary ловит ЛЮБОЕ неожиданное исключение, в
лог пишет только "Auth operation failed operation=… category=<класс>") либо
503 budget_not_configured (незамапленный код из _chain/родительского цикла).

Локально точный UI-payload воспроизведён нативно (scripts/admin_resources_fix/
test_repro_noop_allocate.py, одноразовый PG): lookup/show → 200; no-op apply на
internal-безлимитном аккаунте ДО и ПОСЛЕ «проживания» (scope-строка, budget-ряды
api/analysis/concurrency с NULL-лимитами, свежая expected_version, expand
true/false) → 200; повтор с устаревшей версией → 409 resource_policy_conflict
(замапленный). 5xx НЕ воспроизводится. apps/api на 7649beca == main@8a884660
кроме моего фикса (_check_schema, +1 сообщение карты) — логика allocate
идентична. Вывод: падение на VM data/environment-зависимо (напр., неожиданное
исключение на реальных данных/блокировках или прокси); discrimинатор — логи
API за окно retry ("Auth operation failed operation=allocate category=…" —
неожиданное исключение; 503 без такой строки — явный budget_not_configured;
отсутствие запроса в логах api — уровень web-прокси) либо JSON-тело ответа
POST в devtools браузера (code + request_id).

Попутно исправлен scripts/admin_resources_fix/run_native.sh: аргументы pytest
не пробрасывались в python3 - (exec python3 - <<'PY' без "$@") — любой вызов
с аргументами молча гонял дефолтный suite. Репродукционный скрипт в поставку
(files.txt) не входит; run_native.sh входит — поставка пересобрана.

### Apply-сбой определён: 403 mfa_required (05.12.2026, по VM-логам и native repro)

Оператор передал access-логи api: POST /v1/admin/resources/lookup 200,
GET /accounts/{ab708e12…} 200, POST /lookup 200, GET /accounts/{c8ec43be…} 200,
POST /accounts/{c8ec43be…}/allocations → 403 ×2, строки "Auth operation failed"
нет → явный auth_error(403), не исключение и не 503. Кандидаты сужены разбором
кода: recency-окно MFA (только mutation=True в _admin) и
resource_unlimited_unavailable (null concurrency без can_unlimit);
resource_forum_managed исключён (проверяется и в lookup/show), CSRF и
admin_role_required — одинаковы для GET/POST.

Native repro (scripts/admin_resources_fix/test_repro_noop_allocate.py,
протокол protocols/diag_403_variants.txt, 3 passed): A — сдвиг service-часов
на +6 минут даёт ТОЧНУЮ сигнатуру VM: show 200 / allocate → 403 mfa_required,
после повторного входа (admin_relogin) → 200; B — null concurrency у обычного
аккаунта → 403 resource_unlimited_unavailable, конечное значение → 200;
C — INSERT NULL-limit concurrency-ряда вне internal-корневого scope нарушает
auth39_concurrency_guard (23514) → состояние «залипшей формы» (deployed
formFor: unlimitedConcurrency = view.concurrency===null без проверки
can_unlimit) на валидной базе 0039 НЕДОСТИЖИМО. Вывод: 403 на VM —
mfa_required, 5-минутное окно свежего MFA для мутаций — намеренное свойство
named ADMIN/MFA boundary; повторные нажатия без повторного входа не помогают.
Разрешение для оператора: «Подтвердить вход заново» (login+MFA) непосредственно
перед выдачей и применить в течение ~5 минут. Ранний эпизод с безличным текстом
(«Управление ресурсами временно недоступно») этой карте не соответствует —
если повторится, брать code+request_id из тела ответа POST в devtools.

Код не менялся (fix-набор прежний). files.txt дополнен диагностикой
(test_repro_noop_allocate.py + protocols/diag_403_variants.txt) — поставка для
review тимлида теперь 23 файла; пересобрана pack_zip.py (новый SHA256 в чате).
UX-наблюдение для тимлида вне scope: 5-минутное окно может истекать при
заполнении основания; UI мог бы предупреждать о близком истечении окна MFA.

---

## PGV1314-LIMIT-CONTROLS — frozen v2 coverage отрицательных controls (06.12.2026)

База main/server9a7bc4f1926028fdf50dad059651a114accc4cbc. Синхронизирован
чистый main, AGENTS/актуальный release protocol изучены. Оператор предъявил
успешные check и candidate-after-recreate, разрешил прерывание двух собственных
rendering documents. Worker registry:completed12/failed4/uncertain2, document
failed4/ready9/rendering2. Web/API остановлены штатно; uncertain/jobs/holds не
сбрасывались. Apply --quiesced выполнен оператором, phase=started:
api f1198cbbbc651f1f53592632dfd911048c1f23afad57bf34d8f0568e0a9b8a03,
web d79ca739d9aa48dd283986ac0761ff912b76ee559db43f8e50fb49df2c6f01ad,
renderer3b3066a416362789e732ff84d3de3092677c84055e4cabe11f48c4088c8912a4.
Bundle /opt/cisstat/releases/pgv13-9a7bc4f-20261206T121018Z.

Первый live отказал в api_png_roundtrip/RendererClientError. Последующий
ограниченный readyz probe через API:200/ready/available, все четыре checks
true. Повторный полный live-repeat PASS (тот же production rendererCID,
socket inode/volume и counters, cancel/deadline/request_cap, три PNG профиля).
Первоначальный FAIL сохранён, причина его transient readyz отказа не доказана.
Public web/API HTTP200. Сертификация по этим данным не объявлялась.

Для полного акта сохранены отдельные cert-inputs-live-repeat с canonical
live.json=успешный live-repeat; исходный failed live.json перенесён ТОЛЬКО
в копии под live-original-failed.json. Оригинальный bundle неизменен;
выбранный live SHA256
54de67e72bfd8aab6fb8c042e438b277073ab35693c837d52844c845f7d029ea.
validate_release копии успешен. Оператор выполнил explicit Tesseract5.3.4
controls3/3 PASS и полный local всех10 стадий PASS для9a7bc4f.

Полный native:11/11 job/download/PNG/per-page/OCR cases automated_passed=true,
failed_cases=[], temporary_cleanup PASS. Далее отказал обязательный отдельный
page-limit control; bindings/task certificate не выданы. Этот подэтап не
выдаётся за окончательный акт, p01_p02_accepted/pgv13_certified остаются false.

Диагностика на VM без Chromium/jobs: original v2 —1 renderer/1 frozen section,
0 violations; page_cap —21/1,22 invalid_payload violations (coverage + spec);
oversized_atom —1/1, входной validator принимает. Первая диагностическая
команда требовала64-символьный container ID, assertion не принял короткий
Docker ID; исправлена на12–64, никаких render/DB изменений не произошло.
Причина бюджетного отказа — stale host harness менял sections без пересборки
frozen snapshot/spec, поэтому валидный runtime отвергал JSON до проверки413.

Процесс/риски: reproduced RED на настоящих product builders и compiled
validator, исправление только host controls, независимые отрицательные guards,
полный local/route/index/build и новый native в новых каталогах. Нельзя
считать422 правильным page-budget refusal, убирать проверки, менять20-page
лимит, downgrade wire или переписывать прежние отчёты для получения PASS.
Тесты пересекают JSON-границу: Python алиасы snapshot/composed record не могут
скрыть рассогласование второй нагрузки oversized_atom.

TDD RED:2 semantic FAIL/3 PASS —22 violations page_cap и несогласованный
oversized frozen record. Дополнительный RED — отсутствует безопасный failure
artifact. GREEN focused:26 cases/45 subtests PASS. Контрольные payload собираются
штатными чистыми build_passport_print_snapshot + build_render_payload pinned
API, сохраняют v2/science_sheet, согласованные metadata/spec/records, уникальные
21 IDs либо1 действительно oversized record. Исходный synthetic source input
побайтно/по JSON не меняется; production данные/наука/jobs не захватываются.

Exact HTTP413/export_too_large|render_content_overflow, body/header
retryable=false и запрет PNG/ZIP вместо refusal сохранены. Независимые
wrong-status/code/retryability/header/output mutants проверяются для обоих
controls. Реальные HTTP413/Chromium новой нагрузки здесь ещё не проверены:
локальный транспорт — явно объявленный double, validator — настоящий compiled.

Добавлен finite CURRENT_CASE и immutable page-budgets-failure.json только
exit code/control/allowlisted exception class: raw stdout/stderr/detail
не пишутся, sentinel controls подтверждают отсутствие утечки. Cleanup finally
сохранён. Новый compiled-regression module включён в полный Node22 local;
pytest catalog182→188, шесть added/ноль removed, новый reviewed source
в AUTH00. Политики/routes/discovery не меняются, map обновляет7 source hashes.
Полный local и строгая временная INDEX parity выполняются; финал — ниже.

API/web/renderer/runtime/SQL/HTTP/UDS/hardening не изменялись. Образы9a7bc4f
пересобирать/повторно apply не требуется при успешном image-equivalence guard.
После ZIP→review/gates→push тимлида→pull VM нужны свежие local-limit-fix и
native-limit-fix, затем human per-page review и issue. Первые успешные document
artifacts и failure оставляем неизменными. Новые пути/порядок:
docs/pgv1314_limit_controls_fix.md. Commit/push и получение секретов запрещены
и не выполнялись.

Финал PGV1314-LIMIT-CONTROLS: полный Node22.23.5 local PASS всех10 стадий,
188 pytest/0 skipped,428 print Jest/0 pending,18 typography/0 skipped,
CP1252 parity, actual check_routes, inventory, typecheck обеих оболочек
и обе production builds PASS. AUTH00:63 tests + strict временная INDEX
parity608 discovery surfaces PASS75,9s. Политики/entries/counts неизменны;
reviewed_sources добавляет только новый test module (порядок списка
канонизирован, другие поля побайтно/по JSON не изменены).
Source fence и все hashes local повторно проверены штатным validate_local.
git diff --check PASS; основной HEAD/INDEX не изменялись, commit/push нет.
Поставка:13 файлов по scripts/pgv1314cert/limits_fix/files.txt; полный raw
proof — scripts/pgv1314cert/limits_fix/protocols.zip, SHA256 ab67e5b43d5a60fa09f4377560b60b665a3c2e24a5ebd60deaf21a426501e272.
ZIP текущей задачи — cisstat-pgv1314-limit-controls-fix.zip; exact состав,
CRC и байты проверены. Настоящий повтор native/HTTP413/per-page review/issue
на VM ещё впереди; флаги PGV-13/14 не выдавались.

---

## ADMIN-RESOURCES-4 — применение квот с хранилищем из окружения (07.12.2026)

База main bae9c6d400c815bf5016995192c6528de9b01c13, чистый клон по прямому
указанию тимлида. Изучены AGENTS.md, ADMIN-RESOURCES/ADMIN-RESOURCES-2 из
worklog13 и ADMIN-RESOURCES-3 из этого журнала. Новый сценарий: свежая named
ADMIN/MFA сессия → /admin/resources → только галочка «Без ограничения числа
операций» → «Admin ресурсы» → «Применить ресурсы» → безличная недоступность.
Проект/план/риски до изменения runtime: docs/admin_resources_environment_store.md.

Корневая причина воспроизведена на полном apps.api.main и PostgreSQL16.2:
router.service получает store=None, штатный SessionService._tx разрешает
PostgresAccessStore из ENV только локально; self.store остаётся None.
Lookup/show успешны, allocation создаёт разрешённый BudgetPolicy, затем
bind_connection(c, self.store) падает AttributeError при чтении _dsn.
Boundary возвращает точный 503 auth_authority_unavailable; UI показывает
«Управление ресурсами временно недоступно». Такой же код есть в серверной
ревизии 9a7bc4f. Прежние native fixtures всегда инжектировали auth_access_store
и маскировали этот путь. Ранее доказанный 403 mfa_required — отдельный отказ;
он не объясняет этот 503 со свежим MFA и готовыми 0038/0039.

TDD RED на исходном API: три новых ENV-теста FAIL, в log
allocate category=AttributeError. Runtime-фикс одной привязки:
bind_connection(c, policy.store), без изменения общего SessionService.
BudgetPolicy хранит уже разрешённый store; policy/wallet записи остаются
на исходном connection и в одной транзакции с audit/receipt. Guards/MFA/
CAS/idempotency/NULL-concurrency и holds сохраняются.

Окончательный строгий native gate scripts/admin_resources/verify_postgres.py:
23/23 PASS, 45.920s, ноль skips. Три новых кейса без injected service/store:
точный checkbox payload с «Admin ресурсы», fresh HTTP login+MFA, lookup/show,
apply/replay, сохранённая NULL и свежая версия; два настоящих uncertain
holds → NULL/reserved2 → finite25 → новый PNG202 без изменения старых
jobs/reservations/usage; ordinary Account credit с настоящим SQL trigger
отказа mandatory named audit → полный rollback scopes/budgets/wallet/overrides/
receipt → повтор → один credit lot/receipt. Тестовый HTTP использует in-process
TestClient, не datasetup.ru по сети. PostgreSQL16.2 локальный TCP; AF_UNIX
песочницей запрещён, временный сервер остановлен finally. Pydantic2.14.1
согласован с API requirements, Python3.12.16/psycopg3.3.9.

UI 11/11 PASS: отдельная галочка (не кнопка всех квот) и заданное основание,
неизменные прочие лимиты, подтверждение только по receipt+свежему GET.
Unit 11/11 PASS; default admin-resources/rules PASS (13.4/0.6s).
AUTH00 полный gate PASS76.9s: 63 tests, inventory --check, строгие pre/post
INDEX fences608 discovery surfaces на отдельном временном index.
Фактический check_routes PASS: 288API/292bindings/680entries,
added=[]/missing=[]. Независимая JSON-дельта к bae9c6d: entries/policies/counts
неизменны, ровно3 source fingerprints (API и два тестовых файла).
inventory.md/proxy allowlist/URL/method/permissions/DDL не меняются.
scripts/local_gates/CI не требуют правки: existing suites автоматически
собирают новые UI/native кейсы, native остаётся строгим opt-in PG-гейтом.

Node22.23.5: обе typecheck и обе Next production builds PASS, telemetry off.
Промежуточные неуспехи сохранены: audit-оракул уточнён под настоящий SQL
trigger и перевод ProgrammingError в AuthSchemaNotReady; первоначальный
AUTH00 drift во время редактирования снят после финального --write, без
ослабления проверки. Полный общий Jest/PGV1314/native Chromium не запускались:
изменение runtime ограничено этой API-привязкой, PGV-флаги не выдавались.

Поставка: cisstat-admin-resources-env-store.zip, 10 файлов строго по
scripts/admin_resources_env/files.txt, CRC/точный состав/исходные байты
проверяются при упаковке; raw RED/GREEN/route/index/build evidence внутри
protocols.zip. Полный актуальный worklog14 входит в ZIP. Новых миграций нет;
новый API image требуется через coherent API/web/renderer release по
docs/admin_resources_environment_store_vm.md и docs/pgv13_release.md.
Main HEAD/основной INDEX/refs неизменны, commit/push/VM-действия не выполнялись,
секреты VM не получались. Исправление на production требует rollout и
пользовательской приёмки после live.

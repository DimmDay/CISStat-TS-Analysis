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

## PGV1314-LIMIT-CONTROLS — frozen v2 coverage of negative controls (December 6, 2026)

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

---

## ADMIN-RESOURCES-4 — релиз 3980559 на VM и приёмка безлимита (07.12.2026)

Релиз выполнен оператором на VM по одной bash-команде с передачей результатов
в чат. Источники акта — эти выводы и подтверждение UI оператором; агент
не подключался к VM и не получал её секреты. CI зелёный по сообщению тимлида.
Локальный чистый checkout синхронизирован с опубликованной ревизией:

- revision: `3980559b9d4197f3b21d8064c0c908aa8734ab1f`;
- tree: `6af62be7d9ab2a41d6bc83647072f08cfe052a12`;
- bundle: `/opt/cisstat/releases/admin-resources-env-3980559-retry-20261207T104515Z`;
- release/IPC ID: `ee39100a342a`;
- production stack project: `cisstat-stack`, renderer project: `deployment`;
- candidate project: `cisstat-pgv13-ee39100a342a-candidate`.

### Остановка сборки из-за диска и восстановление

Первый build в `admin-resources-env-3980559-20261207T093841Z` завершился
общим отказом вспомогательной команды после создания обоих build-логов.
Три образа уже существовали; отдельное чтение build.json показало верные
revision/tree для всех трёх. Прямой AUTH00 HEAD-parity выявил точную причину:
`[Errno 28] No space left on device`. На `/` оставалось 96MiB, заполнение100%.
Docker показывал 55.69GB образов и 7.029GB освобождаемого build cache.
Оператор очистил только build cache, результат `Total: 7.029GB`; последующий
AUTH00 HEAD-parity PASS, 608 discovery surfaces/full inventory/source parity.

Предложенный затем повторный build в новом каталоге
`admin-resources-env-3980559-retry-20261207T095951Z` снова исчерпал диск уже
во время API/web build: free_GiB=0.0, marker no_space, renderer build не начат.
Это эксплуатационный отказ, не регрессия Admin-Resources. Проверены LVM
ubuntu-vg76.94g/free0 и два полностью занятых диска40G; повторную сборку
после первой очистки предложили преждевременно, без достаточного запаса места.
Оператор увеличил дисковое пространство; итоговый размер в чат не передавался.
После этого штатный build в каталоге104515Z вернул built=true и проверенные
immutable image IDs. Первые failed bundles/логи в ходе процедуры не переписывали;
старые release images/контейнеры/volumes массовой очистке не подвергались.

После перезапуска shell первый capture отказал с Incomplete release manifest.
Явное восстановление PGV13_BUNDLE в путь успешно собранного комплекта104515Z
устранило отказ. Capture вернул captured=true/transport=uds, topology repair
не потребовался; baseline и ordered Compose inputs сохранены штатным CLI.

### Согласованный комплект образов и baseline

| Роль | Новый image ID | Сохранённый baseline image ID |
| --- | --- | --- |
| api | `sha256:35982d1afce3bed332acd1a25c98833fa22cbc0cb716b1d061c16bc6dc2a68f7` | `sha256:f1198cbbbc651f1f53592632dfd911048c1f23afad57bf34d8f0568e0a9b8a03` |
| web | `sha256:66766f589dcb94a8f61369b81a96ef7e194b05c52f3f41289f33a7671bdc1080` | `sha256:d79ca739d9aa48dd283986ac0761ff912b76ee559db43f8e50fb49df2c6f01ad` |
| print-renderer | `sha256:b945cbc555640eaccab9ff35397cf2108294e6231fd9b8376bdf9293dd85dcdd` | `sha256:3b3066a416362789e732ff84d3de3092677c84055e4cabe11f48c4088c8912a4` |

Prepare-ipc PASS: созданы отдельные тома cisstat_renderer_ipc_ee39100a342a
и cisstat_renderer_ipc_ee39100a342a_candidate. A/B нового renderer завершился
CHROOT_RULE_CANDIDATE: builtin/reference — No usable sandbox; namespaces —
отказ sys_chroot; namespaces-chroot — exit0/isolation_ok/smoke passed.
Sandbox не отключали и --no-sandbox не применяли.

### Candidate, recreate и production

Кандидат поднят отдельно с ожиданием Healthy. candidate-first.json PASS:
renderer CID e6c349f9d327e1a99be847a2c2966a3dc7366563d260bdcb944689e454e2940f,
новый API image, UDS readiness/readonly/lifetime_lock/TCP-closed/hardening
подтверждены. Cancel/deadline/request_cap PASS; три PNG-профиля PASS.
Затем только кандидат получил SIGKILL и force-recreate с ожиданием Healthy.
candidate-recreated.json PASS, recreate_verified=true:
CID200770402e8b3b431e12a6e00f59ebc738e765d84c456c6bd924dfce3eb8ceb0,
socket inode5284958 вместо5284962; повторные PNG hashes совпали.

Preflight check PASS для трёх новых immutable images. Перед drain выполнен
read-only SQL-срез: workers delivery/completed4, render/completed8,
render/failed4, render/uncertain2; documents failed4/ready9/rendering2.
Queued/running в worker registry отсутствовали; uncertain не объявляли
доказательством остановки дочерних процессов и резервы не сбрасывали.
Web/API остановлены штатно docker stop, оба имени подтверждены выводом.
Docker сообщил о deprecated --time: для следующих остановок использовать
--timeout. Затем штатный apply --quiesced завершился phase=started с exact
новыми image IDs; readiness_checked=false на этом шаге сохранён честно.

Production live.json PASS (mode=live-api/phase=complete):
renderer CID d981231a810610b7392b8457769dc126bfd320f70e9546297b95a9df3592072b,
volume cisstat_renderer_ipc_ee39100a342a, socket inode5284977 до/после тот же;
renderer UID/GID10001, socket0660/directory0750, TCP закрыт, hardening и
lifetime_lock true. PIDs limit512/peak149, memory2GiB, max/OOM/OOM-kill
events0. API→UDS readiness/readonly и cancel/deadline/request_cap PASS.
Live recreate_verified=false — ожидаемо: принудительное пересоздание проверяли
отдельно на кандидате, не заявляли повтор этой проверки на production.

PNG hashes одинаковы в candidate-first/candidate-recreated/live:

| Профиль | Байты | SHA256 |
| --- | ---: | --- |
| figure-landscape | 244388 | `f465b1e3da9f9eb20131fd413f25d76c0fdf782400f0f0632fc977ce9a99813a` |
| a4-landscape | 320733 | `c74acbcc278e8404c593ff9c732176b5db2948a050df9aa7334508fc34bef841` |
| a4-portrait | 205445 | `680d5e5b5074369b8e8e6c824468c559fd0715f74da21379448f254e14e65bac` |

Для всех PNG подтверждены signature/CRC/dimensions/pHYs300ppi/IDAT/IEND.
Внешняя проверка: https://datasetup.ru/ → web HTTP200,
https://api.datasetup.ru/health → api HTTP200.

### UI-приёмка и итог

Оператор выполнил проверку /admin/resources после релиза и подтвердил:
«UI-проверка: безлимит администратора работает». ADMIN-RESOURCES-4 принят
на VM и в пользовательском интерфейсе; прежний сценарий недоступности
применения безлимита закрыт этой приёмкой. Отдельный raw POST/GET receipt,
SQL-срез лимитов и новое пользовательское PNG-задание в чат не передавались;
такие дополнительные проверки за выполненные не выдаются. Состояния старых
jobs/holds после apply отдельно повторно не измеряли; команды сброса
reservations/postings/jobs в процессе выпуска не выполнялись.

Новых миграций при этом выпуске не требовалось и не применялось. Rollback
не выполнялся; bundle/baseline/ordered overlays/images/IPC volumes сохраняются.
Следующие перезапуски — с сохранёнными ordered inputs и новым stack.json,
не base-only up. Полный PGV13/14 content/visual/OCR/job-download акт этим
техническим rollout не выполнялся: pgv13_certified=false остаётся корректным.

В этой документационной задаче изменён только worklog/worklog14.md;
runtime/routes/policies/DDL/local_gates не меняются. Новых образов и действий
на VM для записи журнала не требуется. Commit/push агентом не выполнялись.

Проверка самой записи: git diff --check и AUTH00 inventory --check PASS
(680 entries, counts прежние); прежнее содержимое журнала сохранено побайтно,
дельта состоит только из добавленной секции. Повторный actual check_routes
в пересозданной среде остановился на импорте отсутствующего statsmodels;
новый успешный ASGI-прогон для этой документационной задачи не заявляется.
Исходники приложения не менялись, повторные сборки для записи не требуются.
Поставка — полный worklog14.md и ZIP только с worklog/worklog14.md;
точный состав, CRC и совпадение байтов с исходником проверены.

---

## DOCUI-FAMILY-COLUMN — бейджи семейств «Документы»: столбец + паттерн меню + читаемая тёмная тема (07.12.2026)

### База 4a43b71b (ADMIN-RESOURCES-4, 07.12.2026), синхронизация по прямому указанию тимлида. Предыдущая секция: ADMIN-RESOURCES-4 релиз/приёмка.

Постановка тимлида: страница https://datasetup.ru/documentation, первая
секция layout — бейджи «Документы», «Паспорта свойств», «Визуализации»
(фильтр семейств PGV-15, data-testid pgv15-family-filter в
DocumentationWorkspace). Сейчас форма бейджей динамическая (чипы py-1/text-xs
размером по контенту, горизонтальный flex-wrap). Задачи: (1) зафиксировать
расположение в столбец а. Документы, б. Паспорта свойств, в. Визуализации;
форма бейджей — по паттерну главного меню «О платформе, Загрузка,
Валидация…»; (2) тёмная тема нечитаема: сделать текст бейджа белым, фон
чёрным. Проверить затронутость роутов; при необходимости обновить
scripts/local_gates и карту роутов. По завершении — ZIP новых/обновлённых
файлов в download/ открытого контейнера сессии.

### Спроектированное решение

Точки изменения (2 файла исходников + 1 новый тест):
1. packages/ui/components/DocumentationWorkspace.tsx — единственный источник
   трёх бейджей (общий для standalone и embedded).
2. packages/ui/globals.css — scoped-ревизия тёмной темы (§6.2, прецедент
   .dark .doclog4-badge.doclog4-badge).
3. packages/ui/pgv15-family-filter-ui.test.tsx — новый гвард-тест
   (паттерн doclog4-badge-dark.test.tsx).

Дизайн:
- Столбец: контейнер flex flex-wrap gap-2 → flex w-fit flex-col gap-2.
  Порядок бейджей не менялся (Object.keys(FAMILY_LABELS): documents,
  passports, visuals = а. Документы, б. Паспорта свойств, в. Визуализации).
- Форма по паттерну меню (ModuleNav BADGE_BASE, Task w/n): pill
  rounded-full, единая высота h-9 (36px), whitespace-nowrap,
  px-3/[13px] ↔ lg:px-4/lg:text-sm, inline-flex items-center
  justify-center, transition-colors, focus-visible ring (доступность).
  Равные ширины по максимальному бейджу («Паспорта свойств»): механика
  flex-col + w-fit даёт каждому бейджу ширину самого широкого — адаптация
  контракта inline-grid+grid-flow-col+auto-cols-fr меню к вертикали.
  Состояния по паттерну меню: активный bg-brand font-medium text-white;
  неактивный bg-neutral-100 text-neutral-700 hover:bg-neutral-200
  hover:text-neutral-900. aria-pressed сохранён. Прежняя динамическая
  чип-форма устранена (py-1/text-xs/bg-brand/20/dark:bg-white/10/
  dark:text-neutral-200 сняты).
- Тёмная тема (п.2 постановки): текст бейджа — белый, фон — чёрный для
  ВСЕХ трёх бейджей. Scoped-правило .dark .pgv15-family-filter
  .pgv15-family-chip: color rgb(var(--c-white-fg)) (#FFFFFF в обеих темах,
  «текст на цветных заливках», DKT-2R) + background-color
  rgb(var(--c-black)) (#000000, в .dark НЕ инвертируется, §6.2),
  специфичность (0,3,0) — строго выше (0,2,0) любой dark:-утилиты
  независимо от порядка источника/чанков (причина FIX-4). Ловушки учтены:
  dark:text-white НЕ подходит — plain-токен white в .dark инвертируется в
  поверхность #16171C, а ревизия .dark .text-white не матчит utility
  dark:text-white; прежняя нечитаемость активного чипа = text-brand
  (brand-bright) на bg-brand/20. Различение активного бейджа в тёмной:
  font-medium (не затронут цветовым правилом) + dark:ring-1 dark:ring-brand
  (#4A4ED9 на чёрном, скомпилирован как .dark\:ring-1:is(.dark *)) —
  состояние читаемо, цвет не единственный носитель (§12.3).
- Светлая тема — байт-инвариант (правило только под .dark); активный/
  неактивный бейджи соответствуют паттерну меню.

Риски и снятие:
- R1 ловушка токена white (инверсия в #16171C) — снята scoped-правилом с
  --c-white-fg; гвард вычисляет специфичности и токены.
- R2 падение существующих тестов — pgv15-оракулы assert aria-pressed/
  testid (классов не касаются); doclog4-badge-dark смотрит другие области;
  ModuleNav не менялся. Прогон всех смежных suites подтверждает.
- R3 смена ширины первой секции layout на desktop (столбец ~150px вместо
  строки) — требуется постановкой; остальные области не менялись.
- R4 каскад — правило после @tailwind utilities в globals.css (бэкстоп
  поверх специфичности); в собранном чанке standalone правило на 43351,
  .dark .text-white на 42681 — порядок источника дополнительно в пользу
  правила.
- R5 инцидент сборки: первый next build упал (webpack) — в тексте
  CSS-комментария последовательность dark:text-*/dark:bg-* содержит */,
  преждевременно закрывающую block-комментарий. Исправлено разрывом
  звёздочки пробелом (dark:text-* / dark:bg-*). Повторная сборка PASS.

Роуты: НЕ затронуты — правки только className/layout существующего
компонента и CSS-ревизия; новых страниц/эндпоинтов нет; файлы не входят в
reviewed-инвентарь AUTH-00 (docs/auth00/inventory.json: 680 entries / 849
fingerprints — совпадений нет; фактический прогон: HEAD-parity ok 608
discovery surfaces, inventory --check ok: api 288/page 43/… — counts
прежние). scripts/local_gates и карта роутов НЕ требуют обновления.
Маршрут /documentation в сборке: 1.14 kB / 622 kB first load, без новых
маршрутов.

### TDD
RED: pgv15-family-filter-ui.test.tsx — 18/28 падений до правки (столбец,
форма меню, маркер, scoped-правило, специфичность, кольцо активного) —
RED подтверждён на реальном прогоне jest. GREEN: 28/28 после правки
компонента и CSS. Смежные suites: DocumentationWorkspace.test.tsx,
DocumentationWorkspace.pgv15.test.tsx, doclog4-badge-dark.test.tsx,
ModuleNav.test.tsx, documentation page.test.tsx, tailwind-preset.test.ts,
documentation-{environment-lost,new-tab-action,recheck-fix}.test.tsx —
все PASS (суммарно 141 тест двух прогонов, 0 fail).

### Сборка и визуальная приёмка
npm run build (standalone, production): EXIT=0 после исправления
CSS-комментария; маршрут /documentation собран. Скомпилированный CSS
содержит .dark .pgv15-family-filter .pgv15-family-chip и все utility
(w-fit/flex-col/h-9/rounded-full/px-3/text-[13px]/lg:px-4/lg:text-sm/
dark:ring-1/dark:ring-brand). Визуальная приёмка на production-сборке
(next start + реальный Chromium): светлая тема — бейджи в столбце
а/б/в, активный «Документы» = сплошной индиго с белым текстом, форма
идентична pill-бейджам главного меню; тёмная тема — все три бейджа чёрные
с белым текстом, кольцо бренда на активном различает состояние; клик
«Паспорта свойств» в тёмной теме — aria-pressed=true, кольцо перешло,
честный no-run печатных семейств показан. Скриншоты обеих тем сняты.

### Поставка
ZIP новых/изменённых файлов задачи — download/ (открытый контейнер
сессии): packages/ui/components/DocumentationWorkspace.tsx (M),
packages/ui/globals.css (M), packages/ui/pgv15-family-filter-ui.test.tsx
(N), worklog/worklog14.md (M, дельта = добавленная секция). Commit/push в
DimmDay/CISStat-TS-Analysis/main не выполнялись (AGENTS.md); INDEX/HEAD/refs
не менялись. Пересборка образа веб-оболочки на VM требуется (фронтенд в
бандле образа) — команды приведены в чате при выпуске.

---

## PGV-SVIS-FINANCE — PNG таблицы типов и графика OHLCV, расследование (08.12.2026)

База `1479ca40e52e9314a56e21446511be87add254d3`, main синхронизирован
по прямому указанию тимлида; commit/push не выполнялись.

График: воспроизведён stale binding. TsAnalysisUpload брал result_ref и
context_id из общей карты, загруженной независимо от показанного ответа
timeseries. RED на исходном компоненте подтверждает vr-old/ctx-old вместо
vr-shown/ctx-shown и активную кнопку после ошибки запроса. Исправление:
атомарная пара data/identity из X-Visual-* заголовков, request key по
dataset/column/date/transformEpoch, блокировка экспорта до готовности
пары, без fallback на latest. Revision 0 не теряется; reset кнопки при
смене источника. VisualExportChartScope передаёт disabled/reason.

GREEN svis-freeze: 38 Python и 19 Jest. В default gate добавлен
upload-panel-chart-refresh.test.tsx, обновлён scripts/local_gates.md.
Новые native finance-тесты проходят на disposable PostgreSQL и реальном
Chromium 143: stale context/revision →409 без jobs; current response →202
→guarded worker→ready→PNG download. Таблица OHLCV также проходит весь
путь page-set/публикации/download и штатного освобождения concurrency.

Первый production-дефект («Остановка исполнителя не подтверждена» у
таблицы) **остаётся открытым**: локальный успешный HTTP-прогон не является
воспроизведением production UDS и не устанавливает причину uncertain.
Запрошена одна read-only команда метаданных последних render jobs на VM,
без секретов/payload/delegation. Holds не сбрасывались. Полная поставка
и завершение задачи ожидают этих данных; PGV certification не заявлялась.

В полном native-прогоне 4 PASS / 2 FAIL: два прежних overflow oracle
ожидают отказ по screen SVG height=3000, но shared presenter уже
перестраивает график в фиксированный печатный viewport и выдаёт ready.
Старые проверки не ослаблены, полный native gate зелёным не объявлен.
Подробный план, риски и результаты — docs/pgv_svis_finance_export.md.

Роуты не затронуты: check_routes PASS, 288 API / 680 entries,
added=[]/missing=[], entries побайтно по значениям равны HEAD; только
source fingerprints AUTH-00 обновлены. Node22 renderer build и обе
production web-сборки PASS. Для выкладки frontend потребуется новый web
image после review/commit/push тимлида; до диагностики первого дефекта
команду rollout не выдаём.

Уточнение VM-диагностики: получены 5 последних render jobs за
08.12.2026 09:39–09:58 UTC; все uncertain/worker_uncertain, phase=0,
fence=3, без stop_proof в строке БД. По коду uncertain() не записывает
proof в БД: evidence может остаться в signed spool. NULL в БД не является
доказательством crash/таймаута или отсутствия подтверждения в spool.
Следующий шаг — read-only allowlist полей spool, привязанный к worker_id.

Получен spool: все 5 child остановлены, exit_code=0, outcome=completed,
remote_unknown=true; wall 0.87–1.08 s, RSS 390–393 MB. Локальный join
подтверждён; remote completion не подтверждён. Нельзя трактовать это как
зависший локальный процесс или автоматически освободить hold. Для точной
причины запрошен ограниченный allowlist кодов из operational worker log.

Журнал VM: 5/5 сообщений содержат ConnectionRefusedError и
renderer_unavailable. Следующий проверяемый участок — выбранный transport
и доступность endpoint из API и чистого child. Причина layout/payload
этими данными не подтверждается; автоматического fallback транспорта нет.

### PGV-SVIS-FINANCE — итог, восстановление VM и поставка (08.12.2026)

Первый дефект устранён на VM и принят тимлидом: новый PNG таблицы
«Типы данных» demo_finance_ohlcv.csv готов и скачивается. Причина:
plain Compose recreate API/web без PGV13 release overlay. У обоих
Compose labels указывали только базовый docker-compose.yml; API не имел
IPC mount/env, использовал default localhost:8907, где renderer отсутствует.
Renderer оставался network:none/UDS с volume ee39100a342a. Пять отказов
ConnectionRefusedError не были дефектом layout или ресурсной квоты.

Оператор создал `/opt/cisstat/releases/pgv-svis-transport-repair-1479ca4/stack.json`
с текущими pinned API/web images и существующим IPC volume. Перед
изменением active=[] / uncertain8. Остановлены и пересозданы API/web,
renderer не трогали. Восстановлены endpoint, GID10001, RO+nocopy mount API.
Parent/child readiness: uds, expected_socket=true, ready=true;
child_stop_confirmed=true. Секреты и сырые логи не получались. Восемь
uncertain не сбрасывались, не requeue и не settle по предположению.
Точные сохранённые image IDs и акт — docs/pgv_svis_finance_vm.md.

Второй дефект исправлен в коде поставки: timeseries points, identity и
request key сохраняются атомарно из показанного HTTP-ответа. График не
берёт identity из upload-wide latest map. При смене dataset/column/date/
transformEpoch, ошибке или неполных заголовках экспорт заблокирован;
новый результат сбрасывает старое queued/error состояние кнопки. Данные
revision0 сохраняются. Старые реальные context/revision по-прежнему409.
Этот frontend ещё предстоит установить на VM новым релизом.

Регрессионная защита backend: register_render для нового print job после
проверки аккаунта, до AUTH13 admit требует явный IPC/URL. При потере
конфигурации — 503 renderer_transport_unconfigured, без document/worker
jobs, reservations и usage postings. UI объясняет причину в визуализациях
и паспортах без endpoint/секретов. Готовая rendition/replay не блокируется;
Python D01–D12 и explicit legacy TCP совместимы. Network readiness в
пользовательский запрос не добавлялся. Реальная потеря remote после
admit сохраняет прежний unknown hold. Защита входит в ZIP, не в уже
работающие образы после конфигурационного repair.

TDD: исходный компонент отправлял vr-old/ctx-old вместо показанного
ответа — RED; отсутствие transport давало202/admit вместо503 — native
и unit RED; новые UI тексты давали generic — RED. Конечные проверки:

- svis-freeze: Python38 + Jest19 PASS;
- svis-upload-source: Python18 + Jest289 PASS;
- pgv-png: pytest16 + unittest15 + Jest21 PASS;
- pgv-png-overflow: unittest9 + Jest8 + check_routes PASS;
- auth13: unittest30 PASS;
- оба native-корпуса PostgreSQL — по6 PASS, без skips;
- реальный host Chromium143 geometry oracle — 6+3 случаев PASS;
- renderer, embedded, standalone production builds Node22 PASS;
- AUTH00 INDEX-parity PASS на отдельном временном индексе.

Ранние падения старых fixture исправлены без ослабления проверок:
immediate preview больше не вставляет context-changing подтверждение
даты между показом и экспортом; дата передаётся как в UI, отдельный
отрицательный запрос без date_column сохранён. Protocol double отдаёт
bound page-set/manifest/metadata, проверяется production validator; ready
replay без transport не создаёт новый job. Два overflow-теста получили
настоящую oversized-строку из CSV вместо экранной высоты SVG, которую
shared presenter уже не использует. Реальные413/remote completion,
освобождение slot и успешный следующий график того же run, audit rollback
и exactly-once signed-spool recovery проверяются по-прежнему.

Default/local/CI gates дополнены transport unit и графическим UI regression;
native PGV PNG workflow согласован с объявленными test dependencies.
API288/page43 и HTTP/page entries остались прежними, новых путей/методов
нет; существующие print endpoints получили специфический503 до admit.
AUTH00 map: прежний IPC deadline worker anchor495→505, fingerprints,
три новых reviewed test sources; всего680 entries, actual routes added=[]/
missing=[]. Основной INDEX/HEAD/refs не менялись, commit/push запрещены
и не выполнялись. Пакет task-only, полный список путей в VM-документе.

Host browser не является финальным Docker/UDS/OCR актом. PGV13/14 certified
не заявлены. После ZIP→review/gates→commit/push тимлида нужен coherent
PGV13 rollout всех трёх образов и UI-приёмка графика. Не пересоздавать API
из одного base Compose; текущий repair file сохранить для capture/rollback.


---

## REGULAR-RELEASE-08 — обновляемый регламент на VM (08.12.2026)

По запросу тимлида создан regular_release_on_december_08/2026.md:
последовательность нового штатного релиза от точного committed SHA и
сборки трёх образов до capture, IPC, A/B, candidate/recreate, preflight,
drain, apply, live UDS, HTTP, UI-приёмки и отката. Команды сверены с
release.py/probe.py/verify_vm.py ревизии f6cca74; сохранение ordered
Compose overlays и image pins обязательно. Описано возобновление сессии
из несекретного operator-context.env выбранного bundle, а также отличие
перезапуска установленного web от выпуска новой версии.

В исходных данных регламента зафиксирован фактически установленный
f6cca74, bundle pgv-svis-finance-f6cca74-20261208T115908Z, успешные
candidate/recreate/live и HTTP200. UI-приёмка таблица/open/close нового
релиза ещё ожидает подтверждения; PGV13/14 certification не заявлена.
Отдельно отмечен известный CI-дефект job.services в job-level env.

При rollback новый verifier/A/B/fingerprint не выдаются за evidence старого
образа: сначала сверка baseline images, UDS readiness старого API/child,
HTTP и UI; расширенный native baseline требует согласованных старых
source/verifier/A/B. Holds/данные/ключи не сбрасываются.

Изменений runtime, API/page routes, policy, образов или VM этот документ
не выполняет. Повторные функциональные сборки/гейты для текста не нужны;
командные блоки проверяются bash -n, встроенный Python — синтаксически,
CLI flags и имена pins — по указанным исходникам. Поставка: Markdown и
ZIP с сохранённой папкой и этой копией worklog14.md. Commit/push не
выполнялись; копия worklog основана на committed f6cca74.

---

## CI-SERVICES-ENV-FIX — реализация: перенос DSN в step-level env, TDD (09.12.2026)

База main@811d089429dd3f34eea95921f60a20537ae27ddd. По запросу тимлида
дефект реализован по TDD. Сначала авторитетная инвентаризация собственным
line-сканером по всем 67 YAML репозитория (без фильтров gitignore —
предварительный grep по корню оказался неполным): ровно 30 файлов с
нарушением — 29 в .github/workflows (admin_resources, auth02–auth25 кроме
01/07, personal_demo, pgv_png_fix, pgv_png_overflow, pgv_png_ssr, warmup)
плюс копия app/eda/auth14.yml; в каждом ровно один ключ
CISSTAT_AUTH_TEST_DSN с ${{ job.services.postgres.ports[5432] }}.

TDD. RED: новый stdlib-only тест tests/unit/
test_auth00_ci_workflows.py (встроен в auth00-семейство: pattern
test_auth00*.py гоняется и в CI auth00.yml, и в локальном auth00-гейте —
scripts/local_gates правки не требует) фиксирует таблицу contexts
availability: job-level env запрещены job/runner/steps/env; services env —
плюс secrets; discovery 51 workflow + workflow-подобные копии, fail-loud
на неизвестных структурах. RED-прогон: ровно 30 нарушений
(protocols/red.txt). GREEN: собственный трансформационный скрипт перенёс
DSN в step-level env КАЖДОГО run-шага соответствующего job'а (70 шагов;
семантика прежнего job-level env сохранена точно — checkout/setup-python
DSN не потребляют), индекс порта нормализован к документированной
ports['5432']; step-выражения ${{ runner.temp }} и
({ job.services.postgres.id }) внутри run не тронуты (там job доступен).
Повторный прогон: 3/3 OK (protocols/green.txt), повторный скан: 0
нарушений (protocols/scan-zero.txt), PyYAML-сверка: 51/51 workflow
парсятся, job-контекстов в job-level env нет (protocols/
yaml-structure.txt). Полный дифф — protocols/diff-workflows.txt.

Гейт AUTH-00 (check_routes). Роуты не затронуты: приложение/страницы не
менялись, actual counts прежние — api 288, page 43, entries 680,
added=[]/missing=[]. Карта потребовала только fingerprints: 11 дефектных
workflow входят в reviewed_sources policy_review.json — inventory.py
--write обновил ровно 11 хеш-строк docs/auth00/inventory.json,
inventory.md не изменился. Полный auth00-гейт на отдельном временном
индексе (GIT_INDEX_FILE, основной INDEX/HEAD/refs не тронуты):
check_committed --target index дважды PASS, unittest discover
test_auth00* 66/66 (63 прежних + 3 новых), inventory --check ok
(protocols/auth00_gate.txt). Сборка приложений/образов не затронута:
runtime-код не менялся; для CI-артефактов эквивалент сборки — структурная
валидация всех 51 workflow (yaml-structure.txt).

Поставка: ZIP с новыми/изменёнными файлами только этой задачи
(cisstat-ci-services-env-811d0894.zip, CRC и точные байты сверены),
files.txt = git diff + untracked, delivery.json со сводкой. Пересборка
образов на VM не требуется: образы не содержат .github/workflows и не
затрагиваются. После commit/push тимлида CI впервые реально запустит
Postgres-гейты 30 workflow (on: push) — первый прогон может вскрыть
отдельные несвязанные проблемы шагов; сам класс «failure без jobs»
устранён. Commit/push не выполнялись (AGENTS.md).

---

## CI-GATES-FOLLOWUP — разбор первых реальных прогонов Postgres-гейтов: auth02/auth03/warmup/pgv_png_ssr (09.12.2026)

База main@0a07e445 (CI-SERVICES-ENV-FIX implementation). Прогноз прошлого
поставки («первый прогон может вскрыть отдельные несвязанные проблемы
шагов») подтвердился: локальные гейты зелёные, CI — красный. Полная
инвентаризация по GitHub API (head_sha=0a07e445, все 50 запусков, протокол
scripts/ci_gates_followup/protocols/ci_commit_0a07e445.txt): упали ровно 4
workflow (10 job'ов) — auth02 #134, auth03 #133, warmup #87, pgv_png_ssr
#42; остальные 46 зелёные. Все четыре на предыдущих коммитах падали на
валидации, т.е. каждая причина ниже — латентный дефект, впервые
исполненный, а не регрессия переноса DSN. Повторный скан job-level
job.services по всем 51 YAML: 0 нарушений (scan_zero_and_yaml.txt) — фикс
CI-SERVICES-ENV цел.

AUTH-03 contracts (ubuntu+windows, errors=3 на 41 тест). Корень один:
scripts/auth03/requirements.txt без argon2-cffi; unit-контракты импортируют
context.py -> demo.py -> credentials.py, а тот хеширует argon2'ом на уровне
модуля: первый тест падает чистым ModuleNotFoundError, два других — тем же
исключением, завёрнутым в 503 auth_authority_unavailable (except Exception
в resolve_request_context). Воспроизведено в CI-паритетном venv (только
scripts/auth03/requirements.txt): те же 3 ошибки на тех же тестах. Фикс:
argon2-cffi==25.1.0 в requirements (пин как auth04 и apps/api;
windows-совместимость доказана auth04 contracts, зелёным на этом же
коммите). После фикса в том же venv: 41/41 OK (protocols/auth03_argon2.txt).

AUTH-02 postgres (16+18). Обе матрицы: рестарт сервиса success (~1s),
«Verify durability after restart» ровно ~10s и failure «test database not
ready after restart» (тайминги шагов из API jobs). Причина: restart_probe.py
ждал готовность фиксированным бюджетом 50x0.2s (~10-15s); docker restart
возвращает управление при старте контейнерного процесса, а готовность
PostgreSQL на загруженных раннерах приходит позже. Фикс: deadline-ожидание
120s в verify-ветке (каждая попытка дешёвая: connect_timeout=3; текст
ошибки сохранён). Сквозной smoke seed->verify на реальном PG (pgserver):
OK за 0.4s; полный рестарт-путь исполняется только в CI — контрольный
ручной workflow_dispatch auth02 после push. В scripts/local_gates
(auth02-postgres гейт) добавлено явное примечание, что restart-probe —
CI-only, локально не исполняется (protocols/auth02_restart_probe.txt).

PGV-PNG-SSR postgres. verify_postgres.py: FAILED (failures=1) —
tests/integration/test_pgv_png_ssr.py:36 assertNotIn('warnings',
snapshot) написан 27.11.2026 под старый контракт, SVIS-09 (0e69158d,
02.12.2026) закрепил полный состав frozen снапшота: 'warnings' — frozen
факт (пустой список не фабрикуется), render-слой — passthrough
(dict(snapshot_payload)). Воспроизведена полная цепочка локально (pgserver
как disposable DSN — fixture PersonalDemoHTTPTests патчит H.pg на
CISSTAT_AUTH_TEST_DSN, паритет CI; npm ci + build print-renderer): ровно
AssertionError на 'warnings': []. Фикс: ассерт на контракт SVIS-09 —
assertEqual(snapshot.get('warnings'), []) с комментарием об истории; замысел
«рендер не фабрикует warnings» сохранён. После фикса: полный интеграционный
прогон OK (upload -> freeze -> 3 job'а -> payload -> node verify_ssr.js,
3 строки) и fixture-путь 3/3 SSR ok (protocols/pgv_png_ssr_warnings.txt).

WARMUP — впервые исполненный workflow упал всеми 4 job'ами по двум
независимым причинам (protocols/warmup_two_causes.txt). (A) postgres 16+18:
pip install падает за ~6s — пин pgserver>=0.6 не существует на PyPI
(максимум 0.1.4; воспроизведено dry-run'ом в свежем venv); комментарий
«паритет auth25» ложен — цепочка auth25 без pgserver. Фикс:
psycopg[binary]>=3.1 + bare pgserver по прецеденту scripts/authcert
(зелёного на этом коммите); dry-run после фикса exit 0. (B) contracts
ubuntu+windows: test_13 (пин порядка старта, D3) импортирует apps.api.main,
а contracts-job не имел ни одного pip-шага; в CI первый отсутствующий пакет
цепочки даёт ModuleNotFoundError за ~1s (воспроизведено). Фикс: шаг
pip install -r apps/api/requirements.txt в contracts-job — прецедент
admin_resources.yml contracts (та же матрица, тот же install, зелёный на
0a07e445). После фикса: все 15 unit-тестов OK со стеком; интеграционные
оракулы warmup на pgserver 4/4 OK.

Роуты: не затронуты — app/, страницы, access_registry, policy_review,
inventory не менялись; карта роутов обновления не требует. scripts/
local_gates: структурных правок нет (гейты ссылаются на те же скрипты и
requirements, которые стали зелёными); единственная правка — примечание о
CI-only рестарт-пробе в описании auth02-postgres. Образы VM: пересборка не
требуется — изменения только в .github/workflows, scripts/*/requirements,
CI-скрипте restart_probe, интеграционном тесте и описании локального гейта;
ни один из этих путей не входит в runtime-образы, release.py/capture/A-B/
live не зависят от GitHub CI. Команды bash для VM не нужны.

Поставка: ZIP с новыми/изменёнными файлами этой задачи
(cisstat-ci-gates-followup-0a07e445.zip в download/), files.txt + delivery
в scripts/ci_gates_followup/. Итоговый контроль: py_compile изменённых
скриптов OK, PyYAML-парсинг изменённых workflow OK, scan-zero 0 нарушений.
Контроль после push тимлида: ручной workflow_dispatch auth02 (рестарт-проба
под docker) и автоматический прогон push — ожидаемое зелёное состояние
4/4 workflow. Commit/push не выполнялись (AGENTS.md).

### CI-GATES-FOLLOWUP-AUTH00MAP — дрейф reviewed-инвентаря после поставки followup: один корень на четыре красных гейта (09.12.2026)

Симптом: после применения поставки CI-GATES-FOLLOWUP локальный прогон
scripts/local_gates.py упал на четырёх шагах — auth00 (WORKTREE не
соответствует reviewed inventory), pgv-png-overflow, admin-resources,
pgv1314cert. Причина общая для всех четырёх, и это мой недосмотр поставки:
followup изменил два источника, входящих в reviewed_sources карты
docs/auth00/policy_review.json — scripts/local_gates.py (примечание о
CI-only рестарт-пробе в описании auth02-postgres) и
tests/integration/test_pgv_png_ssr.py (ассерт по контракту SVIS-09), — но
не обновил замороженную карту docs/auth00/inventory.json, отпечатки SHA-256
которой перестали совпадать (Inventory drift). Через эту общую точку
ломались: сам auth00 (check_committed.py), auth06/check_routes.py — первый
шаг гейтов pgv-png-overflow и admin-resources, — и оба соответствующих
check'а (routes, inventory) внутри run_local гейта pgv1314cert. Утверждение
в delivery.json «inventory.json не менялись» было ошибочным; исправлено.

Легитимность обновления карты: сообщение гейта прямо требует не
перегенерировать инвентарь ради PASS, а сверить названные источники с
картой поставки. check_committed.py назвал ровно два дрейфовавших файла и
ни одного постороннего; их diffs перечитаны — только два намеренных
изменения (строка описания гейта; assertEqual с комментарием SVIS-09).
Карта обновлена документированной процедурой scripts/auth00/inventory.py
--write («Обновление после review»), а не ручной правкой. Контроль объёма:
в inventory.json изменились ровно 2 строки отпечатков, inventory.md
байт-идентичен, counts/entries не тронуты (680 записей, api 288) — то есть
семантика роутов/страниц не менялась, и сравнения pgv-png-overflow/admin-
resources с историческими пинами (98e80182, af3c3d93) по-прежнему осмыслены.

Валидация после обновления: scripts/auth00/inventory.py --check OK;
scripts/auth06/check_routes.py OK (288 api / 292 bindings, added/missing
пусто); scripts/pgv_png_overflow/check_routes.py OK;
scripts/admin_resources/check_routes.py OK. После явного git add всех
файлов поставки (у auth00-гейта нет автоматического staging, default
target=index): check_committed.py --target index — INDEX-parity ok (608
discovery surfaces; полный reviewed inventory/source parity); unittest
discover test_auth00* — 66 OK. Для pgv1314cert дрейфозависимые проверки
routes/inventory теперь зелёные; полная Node22-сборка этим фиксом не
затрагивается и требует прежнего окружения (Node22, npm workspace).

Поставка: обновлённый ZIP (cisstat-ci-gates-followup-0a07e445-r2.zip в
download/) поверх первого — добавлен docs/auth00/inventory.json, в
scripts/ci_gates_followup/ обновлены delivery.json (секции routes,
local_gates, новая auth00_map_refresh) и files.txt. Порядок применения для
локальных гейтов: распаковать ZIP в корень чекаута, затем явный git add
всех файлов из scripts/ci_gates_followup/files.txt, затем
python scripts/local_gates.py --only auth00,pgv-png-overflow,admin-resources,pgv1314cert --skip-install
(полный прогон — без --only). Commit/push не выполнялись (AGENTS.md).

---

## CI-REDFIX — два реальных падения Postgres-гейтов на 7deeaaf8: mandatory-audit 503 в auth13 и рестарт-проба auth02 (09.12.2026)

База main@7deeaaf8 (CI-GATES-FOLLOWUP). Прогноз прошлой поставки снова
подтвердился: локальные гейты зелёные, CI — красный. По GitHub API
(неаутентифицированные чтения; логи job'ов по-прежнему 403 admin rights) на
head 7deeaaf8 упали ровно 2 workflow — auth02 #135 и auth13 #112
(протокол scripts/ci_redfix/protocols/ci_runs_auth02_auth13_7deeaaf8.txt с
таймингами шагов). Остальные 48 workflow зелёные: фиксы
CI-GATES-FOLLOWUP (auth03 argon2, warmup pip, pgv_png_ssr warnings)
подтверждены реальными прогонами.

### Failure 1 — AUTH-13: test_actual_sync_render_ready_and_settled_once, 503 != 200

Симптом: POST /v1/documentation/revisions/{rev}/renditions (format md) —
202/ready, затем GET /v1/documentation/renditions/{rid}/content — 503
(строка 590, Ran 34 tests). Воспроизведено локально 1-в-1 на disposable
pgserver-DSN: тот же единственный failure на той же строке; падает даже в
изоляции; тело 503 — mandatory_audit_unavailable.

Цепочка: content-endpoint обязан вести fail-closed mandatory-аудит тройку
(§14.1/AC11); record_mandatory -> get_audit_sink(); харнесс auth09
(наследуется auth13) патчит DATABASE_URL на per-test схему
(options=-csearch_path=auth09_<hex>) с CISSTAT_STORAGE_MODE=required;
_probe durable-приёмника проверял жёстко to_regclass('public.security_
audit_records')_, таблица же резолвится путём записи через search_path
подключения — probe всегда False -> RuntimeError внутри get_audit_sink()
-> MandatoryAuditFailure -> 503. Латентный дефект самого приложения
(диспропорция probe↔INSERT — производственный дефект per-schema
конфигураций), впервые исполненный в CI: job'ы auth13 до 0a07e445 вообще
не исполнялись (#111 на 0a07e445 тоже красный).

TDD. RED: unit-контракт SecurityAuditProbeSearchPathParityTests в
tests/unit/test_warmup_fcert_h1.py (паттерн test_warmup* — warmup.yml и
локальный warmup-гейт; psycopg замокан) — probe обязан резолвить таблицу
неквалифицированным именем, ровно как INSERT; воспроизведённый
34-тестовый suite. GREEN (2 фикса, оба обязательны — доказано
экспериментом): (A) apps/api/security_audit.py: readiness_probe
проверяет to_regclass('security_audit_records') через тот же DSN —
паритет с путём записи; для public-DSN поведение прежнее. (B) харнесс
tests/integration/test_auth09_objects.py: per-test сброс
security_audit.reset_audit_for_testing() + прогрев
get_audit_sink()._connect().close() ДО обслуживания — паритет
authcert_harness и порядок F-CERT-H1 («миграция до первого запроса»).
Без (B), только с (A), suite по-прежнему красный (протокол
probe_fix_only_suite.txt): синглтон биндится к схеме первого
audit-пользователя, cleanup её дропает, следующая mandatory-запись
падает — stale-schema дрейф. Итог: auth13 34/34 OK, auth09 20/20 OK,
auth12 35/35 OK (смоук потребителей харнесса), warmup units 17/17 OK.

### Failure 2 — AUTH-02: рестарт-проба «test database not ready after restart»

Тайминги run #135: «Restart PostgreSQL service» success ~0-1s, «Verify
durability after restart» — ровно ~120-121s failure в ОБЕИХ матрицах (16
и 18). Бюджет 120s исчерпан при нуле успешных попыток readiness (~480
попыток); до deadline-фикса та же стена падала на ~10s. То есть после
docker restart сервисного контейнера published endpoint
127.0.0.1:<port> не восстанавливается ВОВСЕ (не «позже») — дефект
самого механизма рестарта, а не бюджета; на runner'ах GitHub
разрешение портов после ручного docker restart сервисного контейнера
не является контрактом.

Фикс: механизм заменён на честный и runner-независимый. scripts/auth02/
restart_probe.py получил действие roundtrip: одноразовый РЕАЛЬНЫЙ сервер
PostgreSQL через pgserver (прецедент scripts/authcert/requirements.txt;
зелёный pgv_png_ssr на CI) -> seed записей -> фактический рестарт
процесса СУБД (fast shutdown postmaster'а -> start -> WAL recovery) ->
readiness-deadline 120s (последний readiness-payload теперь входит в
текст отказа — «молчаливая стена» без диагностики сама по себе была
дефектом наблюдаемости) -> durability-verify (те же ассерты) -> cleanup.
pgserver везёт PostgreSQL 16.2; версия сервера печатается в лог шага
(честное заявление покрытия; матрица 16/18 продолжает обслуживать
verify_postgres + mutation_rehearsal на сервисном контейнере).
.github/workflows/auth02.yml: тройка seed/docker restart/verify заменена
ОДНИМ шагом «Restart durability probe (self-managed disposable server)»;
сервисный контейнер больше не рестартует вовсе. scripts/auth02/
requirements.txt: + pgserver. seed/verify сохранены для ручной
диагностики; messages прежние.

TDD. RED: tests/unit/test_auth00_ci_workflows.py — новый класс
Auth02RestartDurabilityContractTests (встроен в auth00-семейство):
запрет docker restart по всему workflow; ровно один шаг restart_probe.py
roundtrip с --state; pgserver в requirements; скан исполнимых строк
(полн line-комментарии выброшены — поясняющий комментарий шага не
запускает контейнеры). RED-прогон: 3/3 failures. GREEN: 6/6 OK. Локально
roundtrip воспроизведён и встроен в auth02-postgres гейт local_gates
(путь рестарта больше не CI-only — закрыт разрыв паритета, отмеченный в
CI-GATES-FOLLOWUP): auth02 + auth02-postgres PASS, roundtrip 3.0s.

Роуты: не затронуты — app/страницы не менялись (security_audit.py —
только probe-семантика; endpoint'ы, map, policy_review не тронуты).
Карта: refresh документированной процедурой scripts/auth00/inventory.py
--write — ровно 2 строки отпечатков (apps/api/security_audit.py,
scripts/local_gates.py — оба легитимно в reviewed_sources); counts/
entries прежние (680, api 288); inventory.md байт-идентичен. auth06/
check_routes.py OK: 288 api / 292 bindings, added/missing пусто.
INDEX-parity: явный git add файлов поставки, check_committed.py --target
index — ok (608 discovery surfaces); unittest discover test_auth00* —
69/69 (63 прежних + 3 новых). Сборка: py_compile изменённых скриптов OK;
auth02.yml парсится (PyYAML) и проходит оба contexts-сканера; apps.api.
security_audit импортируется чисто; образы VM пересборка не требуется
для CI (security_audit.py — runtime-код, попадёт в API-образ только со
следующим coherent-релизом; release.py/capture/A-B/live не зависят от CI).

Поставка: ZIP с новыми/изменёнными файлами только этой задачи
(download/cisstat-ci-redfix-7deeaaf8.zip), files.txt + delivery.json +
протоколы RED/GREEN в scripts/ci_redfix/. Пересборка образов на VM не
нужна, команды bash не требуются. Ожидаемое после push тимлида: auth02
#136 и auth13 #113 зелёные; auth13 postgres — fixed suite 34/34; auth02
postgres — verify_postgres + mutation_rehearsal на сервисном контейнере
(без изменений) + self-managed roundtrip (без docker restart).
Commit/push не выполнялись (AGENTS.md).

---

## PGV-SVIS-PASSPORT-SOURCES — паспорт «Загрузки» → источник P01 без EDA-handoff (09.12.2026)

База main@79c9e95994b6510921133601b4d6a45614c3b42a. Рабочий сценарий
тимлида: карточка демо → остановки «Загрузка» → «Рассчитать паспорт на
загрузке» → Документы/Паспорта свойств показывают отсутствие источников.
AGENTS.md изучен; проект и риски до runtime-изменений —
docs/pgv_passport_sources.md, выпуск/приёмка — docs/pgv_passport_sources_vm.md.

Причина доказана кодом и реальным HTTP/PostgreSQL16.2: capture сохраняет
session snapshot и durable artifact kind=passport, но PassportHistoryReader
перечисляет отдельные ReportSnapshot с idempotency_key=pgv-passport:<id>.
Такие адресуемые записи прежде создавались только при EDA modeling_entry/
panel_entry, а не при start/validation/exit. Поэтому start-паспорт существовал,
но пикер возвращал snapshots=[]/checkpoints=[]. Отсутствие готовой P01 до
явной команды сборки — штатно; отсутствие источника рассчитанного паспорта —
дефект. Дополнительно UI всегда выбирал set и требовал checkpoint даже
при наличии единственного start-снимка: кнопка создания оставалась disabled.

TDD RED: пользовательский demo multipart (серверно проверенные id/version/
filename/hash) → target/date → реальные GET остановок → start200 → sources
пустой, 0!=1. Отдельный UI RED: start-only ответ → disabled вместо доступной
сборки. Протоколы исходных отказов сохранены, fixtures не засеивают passports
или rs вручную и не проходят modeling_entry ради получения start-источника.

Решение: notify_passport_captured после успешного promotion каждого физического
паспортного снимка вызывает общий ensure_passport_artifact_record. Он читает
проверенные по content-key/SHA256 исходные artifact bytes, сверяет kind/run/
producer_key/snapshot_id/stage/fingerprint/время и вызывает существующий
ensure_passport_snapshot_record с context/revision именно исходного artifact.
Текущая сессия не подставляет metadata. Прежний ключ идемпотентности и immutable
history сохранены; существующий handoff использует ту же физическую rs-запись.
Capture сохраняет прежний best-effort контракт promotion с failure receipt.

Старые уже рассчитанные паспорта: явная кнопка «Найти сохранённые паспорта»
и POST /v1/documentation/runs/{run_id}/passport-sources/recover. Write object
ACL проверяется до чтения артефактов; named request проходит обычный CSRF.
Команда создаёт только недостающие rs-факты, без SessionStore/DataFrame/
capture/science/EDA-confirmation/render jobs и нового расхода ресурсов.
GET passport-sources остаётся read-only. Отсутствующие/битые bytes дают
skipped с безопасным reason без путей/сырого исключения; storage failure —
явный503, повтор безопасен. Существующие записи/исторические artifacts,
готовые документы и holds/uncertain не переписываются и не сбрасываются.

UI автоматически выбирает Single, когда снимки есть без EDA-checkpoint;
при checkpoint сохраняет прежний default комплекта. Профиль A4 и точный
выбранный rs передаются обычному P01 pipeline. Восстановление только по
кнопке, с loading/error/retry/result; оно само не создаёт печатную работу.

Проверки:
- Новый required-mode HTTP/PG корпус 8/8 PASS, без skips: start доступен
  до моделирования; read-only GET; recovery без research-cookie/SessionStore/
  науки; прежний паспорт по содержимому/времени; идемпотентность и две
  конкурирующие команды → одна rs-запись; foreign/missing uniform404 до
  artifact-list; CSRF403; corrupt не заменяется сессией; storage503/retry.
- Объединённый реальный PostgreSQL/Chromium корпус 21/21 PASS (80.16s,
  без skips): прежние PNG/overflow/audit/hold/spool проверки и новый demo →
  start → P01 → AUTH13 bounded child → настоящий Chromium143 → публикация
  → защищённый download. Получен ZIP трёх PNG A4/300ppi; API production
  page-set validator принимает комплект, CRC/download проверены; источники
  равны capture. Research-cookie удалена до печати, calculate_ts_passport
  tripwire запрещает науку при экспорте. Reopen/replay возвращает тот же
  ready job, concurrency освобождена. Пример включён в binary proof.
- UI/клиент/смежные паспорта/Документы/proxy: 6 suites, 74/74 PASS;
  две новые client/picker suites — 31/31 (пересекающийся набор).
- Паспортная API регрессия PGV04/05/13/15: 100/100 PASS. Более широкий
  DOCLOG-recheck прогон: 117 PASS/1 прежний FAIL; отказ TestCancelRaceGate.
  test_complete_render_finishes_running_job — устаревший double spec без
  format. На отдельном чистом git archive HEAD@79c9e95 тот же один тест
  падает тем же AttributeError document_jobs.py:2610; это не дельта задачи.
  Сам document_jobs.py и смысл этого оракула не менялись.
- Node22.23.5 renderer build и typecheck обеих оболочек PASS.
- pgv-png, auth01, auth06, pgv-png-overflow, admin-resources PASS. Первый
  временный INDEX случайно включал generated pytest temp symlinks и был
  корректно отклонён AUTH00; временный индекс исправлен ограничением
  task-paths, временные файлы вынесены из checkout, guard не ослаблялся.
  Полный AUTH00 затем PASS77.4s: 69 tests + inventory --check + strict
  временные pre/post INDEX fences609 discovery surfaces; основной INDEX
  побайтно неизменен.

Роуты затронуты ровно одной добавкой recovery POST: api288→289,
registry bindings292→293, inventory680→681, discovery608→609; страницы43
прежние. AUTH00 policy_review/inventory, AUTH01 registry/generated OpenAPI/TS
и обеим оболочкам compiled proxy allowlist обновлены. Исторические route-delta
validators admin_resources/pgv_png_overflow допускают ровно эту просмотренную
добавку; все сравнения прежних route semantics сохранены. Фактический ASGI
check_routes PASS, added/missing=[] относительно новой карты.

Гейты/CI: pgv-png дополнен picker/client suites, pgv-png-postgres strict runner
собирает новый HTTP/PG модуль; существующий pgv_png_fix.yml автоматически
гоняет его на PG16/18. Новый настоящий P01/Chromium case входит в прежний
pgv-png-overflow-native. scripts/local_gates.md и API-спецификация дополнены.
Новых DDL/миграций/секретов/env-переменных нет. Для VM требуются новые API и
web (включая proxy allowlist), поставляемые только полным coherent bundle
API/web/renderer по regular_release/08_december_2026.md. Base-only up не
использовать. Команды и пользовательская приёмка находятся в VM-документе.

Границы: host Chromium launcher не является final-image/UDS/AppArmor/OCR
сертификатом; production rollout и UI-приёмка datasetup.ru выполняются
оператором после review/gates/commit/push. Сохраняются прежние честные
legacy-предупреждения печати о неизвестной версии паспортной схемы — версии
задним числом не фабрикуются. Полная SVIS-16/PGV13/14 certification не
заявляется. Commit/push/VM-действия и получение VM secrets не выполнялись.
Поставка task-only: scripts/pgv_passport_sources/files.txt, delivery.json,
pack_zip.py, binary protocols.zip, полный worklog14.md и docs. ZIP проверяет
точный состав, CRC и побайтное соответствие исходникам.

Финальный source-bound PGV1314 local CI: PASS всех10 стадий — dependency
parity, renderer build, exact188 pytest/0 skip, exact428 print-Jest/0 pending,
18 typography/0 skip, CP1252 filesystem parity, actual ASGI routes/inventory,
обе typecheck и обе Next production builds на Node22.23.5; evidence_validation
и повторная проверка всех source fingerprints PASS. Сертификационные флаги
PGV-13/14 остались false по контракту. Полный общий Jest/все default гейты
в этой задаче не запускались: выше указан фактически выполненный scoped набор.

Контроль поставки: чистый git archive HEAD@79c9e95 + фактический task ZIP →
inventory --check, actual ASGI check_routes и AUTH01 generated parity PASS
(289 API/293 bindings/681 entries, added/missing=[]). runtime-файлы этой
проверенной распаковки побайтно совпадают с окончательным пакетом; последняя
дельта поставки — только запись проверки и binary evidence/метаданные.

---

## ADMIN-BANNER-RESOURCES — четвёртый баннер лендинга /admin: «Ресурсы в продакшн» (10.12.2026)

База main@3a60a74 (PGV-SVIS-PASSPORT-SOURCES). Постановка тимлида: на
странице https://datasetup.ru/admin три тематических баннера с переходом на
свои страницы; разместить четвёртый баннер в сетке 2x2 — второй ряд, второе
место; дизайн — по шаблону страницы; заголовок «Ресурсы в продакшн»;
поясняющий текст — по функционалу панели; ссылка — /admin/resources.

### Спроектированное решение

Единственная точка изменения — packages/ui/components/AdminHome.tsx:
массив SECTIONS (три баннера: Демо-кампании, Прогресс запусков, Журналы и
поддержка) рендерится списком <li> в сетке `grid gap-3 md:grid-cols-2`.
CSS grid auto-placement при двух колонках даёт 4-й элемент потока в ячейке
(второй ряд, второе место) — постановка достигается ДОБАВЛЕНИЕМ четвёртой
записи в конец массива, без правок layout/CSS. Новый баннер:

- href: /admin/resources (обычный <a> по шаблону — не next/link);
- title: «Ресурсы в продакшн» (дословно по постановке);
- description: «Квоты аккаунтов — строки, API-вызовы, исследования,
  параллельность, promotional CU; безлимитный INTERNAL-аккаунт;
  применение с основанием и подтверждением receipt.» — стабильные факты
  функционала панели (ADMIN-RESOURCES/-2/-4: лимиты
  max_dataset_rows/max_api_calls_per_month/max_analyses_total/concurrency,
  promotional CU, NULL-concurrency INTERNAL, применение с основанием и
  подтверждением receipt + свежей версией Account).

Дизайн по шаблону: новые записи не вводят ни одного нового класса —
баннер получает точный набор существующих token-классов (block h-full
rounded-lg border border-neutral-200 bg-white p-4 transition-colors
hover:border-brand; text-sm font-semibold text-neutral-900; mt-1 block
text-xs text-neutral-600). Тёмная тема — .dark-ревизия токенов
globals.css §6.1 (bg-white → поверхность #16171C, neutral-* зеркальная
рампа), применяемая к четырём баннерам одинаково по построению: новых
CSS-правил не требуется, активный/неактивный стили — по шаблону (hover
border-brand). Embedded-оболочка получает тот же баннер автоматически
(общий компонент; apps/embedded/app/admin/page.tsx рендерит тот же
AdminHome). Риски сняты: R1 — нарушение порядка/первые три баннера
закреплены оракулами (href+заголовки); R2 — pgv1314 print-Jest каталог
не затрагивается (печёт только packages/ui/print + print-renderer —
packages/ui/components вне скоупа, дрейфа evidence_validation нет);
R3 — AdminHome.tsx и новый тест не входят в reviewed-инвентарь AUTH-00
(аналог DOCUI-FAMILY-COLUMN) — карта fingerprints не дрейфует.

### TDD

Новый гвард packages/ui/components/AdminHome.test.tsx (6 тестов): класс
сетки md:grid-cols-2; четыре ссылки в порядке сетки (4-я — /admin/resources,
последний <li> — второй ряд/второе место, jsdom не исполняет layout —
оракул порядок+класс, причина зафиксирована в комментарии); первые три
баннера без изменений (href+заголовки); заголовок 4-го «Ресурсы в
продакшн» (первый span, не aria-label) и обычный <a>; поясняющий текст
содержит «Квоты аккаунтов»/«INTERNAL»/«receipt»/«основанием»; все четыре
баннера в одном классе-шаблоне (bg-white/border/hover:border-brand).
RED на исходном компоненте: 4 failed / 2 passed (оракулы сетки и
неизменности первых трёх зелёны до дельты — protocols/red_evidence.txt).
GREEN после правки: 6/6 (protocols/green.txt). Смежные: admin-семья
AdminGate/AdminResources/AdminProgressDashboard/adminLogs-dashboard/
adminLogs-audit-reasons — 36/36; полный каталог
packages/ui/components — 204 сюиты / 2167 тестов, все PASS.

### Роуты не затронуты

Файлы задачи не входят в reviewed-инвентарь AUTH-00 (source_fingerprints
854: AdminHome отсутствует; совпадений нет), новые страницы/эндпоинты не
добавляются. Фактическая ASGI-сверка PASS: actual 289 = inventory 289,
registry bindings 293, entries 681, added=[]/missing=[] (счётчики
прошлой записи PGV-SVIS-PASSPORT-SOURCES); inventory --check ok (page 43,
counts прежние). scripts/local_gates и карта роутов обновления не требуют.

### Сборка и гейт AUTH-00

Node22.23.5: typecheck обеих оболочек PASS; обе Next production builds
PASS (NEXT_TELEMETRY_DISABLED=1, два «Compiled successfully»);
renderer build PASS (общий пакет ui в воркспейсе — контрольная сборка).
AUTH-00 гейт: явный git add файлов задачи → check_committed (INDEX)
PASS, unittest discover test_auth00* PASS, inventory --check ok,
повторный check_committed PASS; основной HEAD/refs не менялись,
commit/push не выполнялись (AGENTS.md).

### Поставка и граница

ZIP новых/изменённых файлов задачи — download/ (открытый контейнер
сессии): packages/ui/components/AdminHome.tsx (M),
packages/ui/components/AdminHome.test.tsx (N), worklog/worklog14.md
(M, дельта = добавленная секция), scripts/admin_banner_resources/
(протоколы RED/GREEN/гейтов + files.txt/delivery.json). Локальные
data/artifacts/objects в поставку не включаются (их задача не создаёт).
Пересборка образов на VM требуется: фронтенд в бандле web-образа; из-за
нескольких ожидающих выката ревизий (passport-sources API+web,
CI-REDFIX security_audit.py в API) выпуск — только полным coherent
bundle API/web/renderer по regular_release/08_december_2026.md от
согласованного committed SHA; base-only up запрещён (потеря IPC).
Визуальная приёмка сетки 2x2 на production (тёмная/светлая тема) — за
оператором после релиза: страница /admin за AdminGate (named ADMIN+MFA),
локальный production-рендер баннеров без валидной сессии недоступен;
локальная доказательная база — структурные оракулы jsdom + обе
production-сборки. PGV-флаги и certification этим UI-действом не
затрагиваются; secrets VM не получались.

---

## AUTH-RESOURCE-PERSONAL-PLAN — исследование неактивного доступа и план индивидуального профиля (10.12.2026)

База d4de4ceca2d8d5488cca706b67bee2b8a8a074bb. Постановка: администратор
находит verified-email пользователя в /admin/resources, но не может назначить
ему индивидуальные квоты; пользователь при входе видит account_access_denied.
Код по прямому указанию тимлида пока не реализуется. Изучены AGENTS.md,
ADMIN-RESOURCES/2/4, resource_admin/resource_contract, общая AdminResources UI,
Account entitlements/lifecycle, password/email account selection, personal trial,
AUTH12 budget hierarchy/migrations и существующие приёмочные тесты.

Тимлид уточнил показанный в карточке текст: «Аккаунт или ресурсный доступ
неактивен. Выдача ресурсов не продлевает срок доступа». Это подтверждает
can_allocate=false, по которому UI отключает fieldset «Лимиты и начисления».
Причина вычисляется сервером: неактивный/истёкший Account либо неактивный,
не начавшийся или истёкший уровень ресурсной цепочки. Точный Account.status,
plan_expires_at и конкретный scope для пользователя не переданы и не считаны
с VM: истечение 14-дневного личного trial остаётся гипотезой, не установленным
фактом. При успешном lookup readonly таблица бюджетов тоже не редактируется
по контракту: данные меняются отдельной формой над таблицей.

Отдельно установлен путь общего сообщения при входе: available_accounts
отбрасывает истёкшие/неактивные Account, email consume при пустом выборе
возвращает account_access_denied. Поэтому этот текст не доказывает ручную
блокировку пользователя. В других путях уже есть account_expired. MFA-свежесть
администратора проверяется на mutation и даёт отдельный403; показанная причина
блокировки формы не является этим случаем.

Текущая панель ограничена числовыми rows/API/analyses/concurrency и promotional
CU. Изменять plan/status/срок Account/membership/возможности она намеренно не
умеет; это граница прежнего ADMIN-RESOURCES. Lifecycle существует как trusted
operator CLI, его прямое монтирование в HTTP запрещено контрактом модуля.
Таким образом, блокировка соответствует реализованной защите, а необходимый
административный workflow восстановления/индивидуального допуска отсутствует.

Существенный риск будущей реализации: сроки и parent binding уже созданного
scope защищены auth12_scope_guard (UPDATE допускает только status/version),
на Account допускается один grant. Личный trial сохраняет одновременно срок
Account, finite grant, promotional lot и immutable trial receipt; повторный
email login не продлевает и не пополняет их. Продления одной даты Account
недостаточно. Требуется отдельный проект versioned административного допуска
с сохранением старых bindings/receipts/postings/holds и явным источником
ресурсов, без скрытого продления общего sponsor для всех участников.

Подготовлен docs/admin_personal_access_plan_2026-12-10.md: комментарий текущих
настроек, подтверждённое/неизвестное для кейса, таблица возможностей, целевая
модель «Доступ / Возможности / Ресурсы», девять этапов ARP-00…ARP-08 с
зависимостями и критериями. Первая рекомендуемая реализация — явный допуск/
срок + индивидуальные числовые квоты; более тонкие feature/stage overrides —
отдельный срез после определения нужного функционального профиля. Приёмки:
expired trial→новый вход→реальная операция, Account active/grant expired,
родительские ограничения, сохранение CU/usage/uncertain, MFA/CSRF/CAS/replay/
audit rollback, MONO/MULTI, единая политика API/worker и честная диагностика.

Приложение/тесты/SQL/API routes/настройки VM не менялись; миграции, сборки и
новые тесты для документационной задачи не выполнялись. Изменены только план
и этот журнал. Проверки: diff --check; read-only AUTH00 inventory/actual ASGI
route parity — результаты в итоговой поставке. Commit/push и получение
секретов VM не выполнялись. Поставка — ZIP только docs-плана и полного
worklog/worklog14.md; source-код в поставку не включается.

Итог read-only проверки документационной поставки: AUTH00 inventory --check
PASS (289 API/681 entries); фактический ASGI check_routes PASS (289 API/
293 bindings/681 entries, added=[]/missing=[]); diff --check PASS. Изменены
только docs/admin_personal_access_plan_2026-12-10.md и этот журнал; карта
роутов и scripts/local_gates не требуют изменений. Образы VM для плана
пересобирать не требуется.

---

## ARP-00 — read-only разбор Account (10.12.2026)

По прямому указанию тимлида выполнена синхронизация до
fa06b784ebc55ef3e37a1e6cd7a7401473676a70 в отдельном detached worktree;
предыдущие рабочие изменения сохранены. Изучены AGENTS.md и
spec_admin_personal_access_plan.md. Реализован только ARP-00:
операторский reader scripts/arp00/inspect_account.py. ARP-01…08,
редактирование доступа, новые HTTP/UI и административные writes не входят.

Проект: отдельная PostgreSQL connection, READ ONLY REPEATABLE READ, UTC,
connect/statement/lock timeouts; существующая schema checksum/trigger chain
до0039. Ровно allowlist полей Account, Identity/membership, immutable trial
receipt, bounded root→leaf scopes с starts_at/ends_at, budgets lifetime и
текущего UTC-месяца, wallet aggregates по source/expiry, counts открытых
reservations/workers включая uncertain. DSN берётся только внутри процесса
из штатного ENV; параметра DSN/сырого вывода environment/credentials нет.
Error boundary не печатает driver/validation inputs/traceback; ошибочные
аргументы не отражаются в ответе. Свободный текст audit/locked_reason,
external subjects/issuer, email_hash, session/MFA tokens и scientific payload
не выбираются. Отдельно показывается только boolean auth entry lockdown.

Email lookup читает также suspended/unverified/revoked/expired факты;
не объединяет разные subject. Несколько Account требуют явного UUID,
неоднозначный email не разрешается выбором первого. Можно исследовать
известный Account напрямую по UUID. Отсутствие результата не создаёт строк.
Показаны точные причины/уровни lifetime и target: Account отдельно от scope,
email lookup отдельно от Account selection, wallet/budget наблюдения отдельно
от runtime admission. Account active/grant expired не объявляется ошибкой
login. Истёкшие несвипнутые CU не входят в available; новый trial не выдаётся,
старые lots/receipts/holds/uncertain не меняются. Отчёт не доказывает успешный
login или доступность произвольной операции: admission=not_evaluated.

TDD: сохранён RED CLI с 8 поведенческими отказами scaffold. Первый native
RED также сохранён; кроме отсутствующего reader он обнаружил ошибки
фикстур исторического wallet clock, owner membership и account counters.
Фикстуры исправлены с соблюдением доменных инвариантов (реальный enroll
с тестовым clock, второй owner перед revoke, grant budget через policy).
GREEN: 10 новых native сценариев; полное сравнение всех строк всех auth
таблиц до/после двух снимков; реальный PG запрет UPDATE в reader;
конкурентное изменение из другой connection не меняет текущий snapshot;
stdin и file invocation на отдельной public disposable DB, checksum refusal
с безопасным кодом. Unit: полуоткрытая граница UTC, безопасные CLI-отказы,
неполная/skipped native suite не маскируется старыми тестами.

Гейты расширены без ослабления: default admin-resources включает unit ARP-00;
строгий admin-resources-postgres выполняет старую и новую native suites и
требует обе непустыми, DSN, отсутствие skip. Существующий CI admin_resources.yml
подхватывает изменения без нового workflow/dependency. Обновлены
scripts/local_gates.py/.md, spec и docs/arp00_account_diagnostics.md.

HTTP/page/proxy/API registry не изменены. В policy_review AUTH00 добавлена
одна read-only operator internal_operation:arp00.account_diagnosis
(отдельная policy account.diagnostics, T05/T14), обновлены inventory.json/.md
и fingerprints. Фактический check_routes PASS: API289, bindings293,
inventory682, added=[], missing=[]; internal_operation43→44.
AUTH01 generated OpenAPI/TS parity PASS. Local gates admin-resources PASS
(18 Python tests +11 Jest) и auth00 PASS (69 tests, inventory и INDEX parity).
Строгий native PG gate PASS:33 tests,0 skips (23 прежних +10 ARP-00).
CLI build check: py_compile и --help PASS; executable stdin/file smoke PASS.
Полные runtime/Docker/frontend builds не выполнялись: приложение и Dockerfile
не меняются. git diff --check PASS; commit/push не выполнялись.

Для VM не нужны rebuild/restart, DDL, drain или новый release bundle.
После доставки тимлидом и pull reviewed файл передаётся по stdin существующему
API-контейнеру (команда в docs и чате); DSN остаётся внутри контейнера.
Конкретные production-данные email обращения не получены: точная причина
будет установлена по результату этой команды. Реализация reader не является
утверждением о восстановлении доступа пользователя. Поставка — ZIP только
новых/изменённых файлов этой задачи с полным worklog14 и протоколами.

---

## ARP-01 — контракт профиля и перехода после trial (10.12.2026)

Постановка: спроектировать и реализовать ARP-01 с учётом VM-результата.
Известная база fa06b784ebc55ef3e37a1e6cd7a7401473676a70 + поставка ARP-00
ad5fdd2c86152e139295e3eeca4e84f097b3b6c987bf9079efa8df384e7746af.
Новая синхронизация не запрашивалась/не выполнялась. Сохранены предыдущие
рабочие изменения; ZIP ARP-01 формируется по сравнению с начальным состоянием
этой задачи, без повторного включения неизменённых ARP-00 файлов. AGENTS.md
изучен; commit/push запрещены и не выполнялись.

Принят docs/arp01/adr_individual_access.md: разделены edit_policy (только
prepared revision), issue_access (явный новый период по сохранённой revision)
и runtime consumption. Выбран immutable administrative period, новый scope
kind=access_period с отдельным approved root sponsor и один versioned active
head на прежнем Account. Account/tenant/Identity/история сохраняются.
Старые unique account/grant, immutable trial scope/receipt/lot/postings не
удаляются и не переписываются. Новый funding path отделён от stable global
Account counters analysis/API/concurrency; legacy CU budgets не считаются
новым wallet funding. Никакого period→legacy fallback после активации.

Профиль: starter/professional/enterprise, полный nullable numeric replacement,
null=тарифное наследование, отсутствие поля=ошибка,0 отдельно от NULL;
finite concurrency1…32. Total analyses через все периоды без reset, API по
календарному UTC-месяцу. MONO/MULTI отдельно; для MULTI нужен account-bound
ack. Нет role/feature/internal/demo/paid/resume/expand-parent overrides.
Время aware→UTC, start только server-now, [start,end), максимум366 дней.
Финансирование — отдельный одобренный sponsor и finite available всех
нужных budget rows/UTC-месяцев, с scope/budget CAS и shared-funding ack.
Старый пилотный pool не одобряется автоматически и не продлевается.

Новые CU — только явный promotional credit0…1e12 micro-CU, expiry=new period
end, без lot при0. Старые expired100 не оживают, purchased/refund/dispute
история сохраняется. Wallet spendable + new credit должен покрыть envelope.
В санитаризованном примере total20 при spent10 даёт ещё10; новый credit100
при spendable0 даёт100, а не200. Prepared profile/approved source в fixture
являются гипотетическими будущими фактами, не созданными на VM.

Выявлен риск реальных readers: start/extend/worker publication перечитывают
текущий Account chain. Контракт v1 требует quiescent target без открытых
reservations/workers/reserved; иначе access_transition_busy, без cancel/
release/сброса uncertain. Edit prepared policy не меняет runtime. Общие
резервы других пользователей сохраняются и уменьшают parent availability.
После первой активации нужен contract-aware coherent release и совместимая
rollback цель: старые образы на обычном Account без legacy grant могут
обойти period ceiling. ADR требует readiness/release/rollback fence до
первого issue; ни один такой binding пока не активируется.

Реализация: apps/api/accounts/personal_access_contract.py — strict frozen
Pydantic commands/internal snapshots, safe JSON parser (duplicate keys,
nonfinite/type/extra fields rejected), canonical SHA256 digest, pure
build_transition_plan с version/target/lifecycle/funding/time/usage guards.
Plan.runtime_effect=none. Typed snapshots не являются browser DTO/authority.
Функция не аутентифицирует, не пишет и не заменяет будущую UoW под named
ADMIN/fresh MFA/Origin/CSRF/CAS/idempotency/mandatory audit. Serializer warnings
с invalid model_construct payload подавлены перед безопасной revalidation.
Нет подключения модуля к runtime, HTTP/UI/permissions/DDL/выдачи доступа.

JSON schemas и examples генерируются scripts/arp01/check_contract.py
--write и проверяются --check; version arp.personal_access/1. Пять схем:
commands, prepared profile, account snapshot, funding snapshot, transition
plan. Три примера; одна sanitized VM fixture, без PII/реального Account UUID.
Spec обновлён по результату ARP-00 и контракту ARP-01. Gates admin-resources
и admin-resources-postgres расширены; native runner требует три непустые
suite, отсутствие DSN/skip/пустая обязательная suite не PASS. Unit guards
ARP-00 адаптированы к третьей suite, отдельный тест ловит пропажу ARP-01.
Существующий CI admin_resources.yml подхватывает проверки без нового
workflow/dependency и без ослабления прежних тестов.

Схема проверена по исходникам и настоящему PostgreSQL до0039. Плановый
номер0040_admin_personal_access закреплён в ADR, с обязательной повторной
сверкой перед ARP-04; файла0040.sql/мигратора нет. Native proof: действуют
unique account/grant и scope guard; попытки продлить/reparent старый scope,
создать второй legacy grant, продлить trial receipt/lot атомарно отклоняются,
все строки после отказов совпадают. Предложенная миграция не применяется.

TDD: RED сохранён до реализации, scaffold не принимал контракт и не
выполнял планирование; GREEN19 новых unit cases с отрицательными subtests.
Проверены VM arithmetic, integer/null/zero, UTC/digest, period/month boundary,
MULTI/identity/membership/finance locks, все CAS, finite funding/coverage,
expired CU exclusion и отсутствие serializer payload warnings.
Итоговые проверки PASS: admin-resources37 Python +11 Jest; AUTH0069 tests,
inventory и INDEX-parity; native35 tests0 skips (23 прежних+10 ARP-00+2 новых);
AUTH01 generated OpenAPI/TS parity; schema/examples parity; py_compile;
git diff --check. Фактический check_routes API289/bindings293/inventory682,
added=[]/missing=[]. Новых HTTP/internal-operation entries нет: контракт
пассивен; обновлены AUTH00 source fingerprints и reviewed sources.

VM команды/rebuild/restart/DDL/release bundle этому этапу не требуются.
Runtime/Docker/frontend builds не выполнялись: изменены пассивный Python
контракт/документация/dev-gates, не пути исполнения приложения. Сборочная
проверка — компиляция Python и детерминированная генерация/проверка схем и
примеров. Нового допуска на VM нет; запись/финансирование/consumer resolver
остаются ARP-03/04/05, UX — ARP-02, HTTP/native/rollout — ARP-07/08.
Поставка — только ARP-01 delta + полный worklog14, файлы и протоколы по
scripts/arp01/files.txt. Секреты VM не читались, commit/push не выполнялись.

---

## ARP-02 — администраторская диагностика и UX (10.12.2026)

По прямому указанию тимлида выполнена синхронизация до
6f12b514482cbd3eadff3b6e1885cc9bcd3f4f74 в отдельном detached worktree.
Предыдущие ARP-00/01 изменения сохранены в прежнем worktree. AGENTS.md и
актуальные spec/ADR/исходники изучены; CI базы принят по сообщению тимлида.
Новые commit/push не выполнялись. Production VM и секреты не читались.

Спроектирован и реализован один новый read-only маршрут
POST /v1/admin/resources/diagnostics: named auth_session ADMIN/MFA,
platform.resources.manage, Origin/CSRF. Запрос self XOR normalized email,
опционально явный Account UUID с проверкой принадлежности subject membership.
Поиск не скрывает inactive/suspended/unverified Identity, revoked membership,
expired/suspended/closed Account; разные subjects одного email409, не merge.
Multiple Account выбирается явно; список100+truncated, чужой UUID404.
Unknown email не создаёт identity/account/trial/письмо.

Результат arp.diagnostics/1 разделяет account_eligible/account_issues,
allocation_eligible/resource_issues и wallet/budget/email observations.
Показаны точные kind/UUID/status/start/end и derived scope state, safe trial
issued/expires, validated nullable configured/policy limits и wallet
spendable/reserved/expired-available micro-CU strings. Admission не запускается
и не объявляется успешным; пароль/MFA пользователя и прошлый login не
диагностируются этим снимком. DSN/env/SID/credentials/email_hash/external
subject/issuer/raw reason/audit/scientific payload не выбираются для вывода.

PostgresAccessStore.read_snapshot открывает независимую READ ONLY REPEATABLE
READ connection с прежними timeouts/UTC, без writable bind_connection reuse.
Для повторной проверки admin внутри snapshot добавлен закрытый lock=False
режим SessionService._identity/_load и DemoService._admin. Defaults=True
сохраняют прежние writer locks, session/revoke/MFA/Origin/account checks.
Touch session без lock и admin mutation без lock явно запрещены. Нет lazy
root/provision/enroll/wallet sweep/issue/lifecycle/admission/writes в reader.
Schema0039 проверяется без применения DDL; safe boundary не печатает driver
exceptions. Отдельно проверены actual PostgreSQL запрет UPDATE и целостный
snapshot при конкурентном изменении target из другой connection.

Общий AdminResources UI обеих оболочек сначала получает diagnosis, затем
при прежнем допустимом resource target читает существующий GET resource view.
Lookup/show/allocations и их write guards не изменены. Диагностический report
и старая форма являются двумя чтениями; при записи server CAS/clock/month/
fresh MFA и последующий receipt/reread остаются authoritative.

Новый AccountDiagnostics показывает причины по уровням и действия без
фиктивных renewal кнопок. Для expired Account/grant объяснён новый период,
выдача которого ещё не подключена. Closed Account не предлагается оживить
ресурсами; suspend/revoke/finance locks не снимаются. Active Account/expired
grant и wallet/budget ограничения не выдаются за неправильный пароль.
Переход к действующей numeric форме фокусирует её; forum-managed ведёт в
существующие demo-campaigns. MULTI явно общий для всех участников.

NULL показан как наследование плана,0 как явное значение, базовый NULL как
безлимит. Отсутствующие бюджеты не равны нулю; zero/exhausted/reserved
наблюдения различимы по фактам таблицы. Время — фиксированные МСК+UTC,
не browser timezone. Поле datetime-local нового начисления отдельно подписано как местное время
браузера, перед отправкой преобразуется в UTC по прежнему контракту.
Пробные100 expired CU показаны отдельно от spendable0
и не становятся доступными. Locked wallet выключает CU inputs, а не все
numeric edits активного Account. Inactive selected Account сохраняется и
обновляется даже без resource view/формы. Monotonic generation не позволяет
запоздавшему StrictMode/self/email response подменить выбранный Account;
resource view UUID проверяется. Domain403 не ведёт на бесполезный admin
relogin; настоящие MFA/credential ошибки сохраняют login return link.

TDD RED UI/native/proxy сохранён до соответствующих реализаций. Native
VM-case создан с expired trial и10 историческими immutable reservations/
claims/postings через настоящие trigger projections, не UPDATE spent.
Проверены wallet100 expired/spendable0, grant10/spent10/available0, отсутствие
изменения Accounts/memberships/scopes/budgets/lots/trials/commands/reservations/
jobs после чтения. Дополнительно: Active Account/expired grant; inactive
Identity/revoked membership; foreign UUID/multiple selection; unknown/
ambiguous/unverified email; named MFA/Origin/CSRF/owner/API-key refusal;
locked wallet/quota0/parent paused; PG RO/concurrent snapshot; revoked MFA;
safe503 без private driver marker. Writer locking defaults и запреты
mutation/touch без lock проверены unit; native sessions и email/OIDC
регрессии прогнаны дополнительно к ресурсу.

Маршруты затронуты: только новый POST diagnostics. AUTH00 entry/policy
admin.resources.diagnostics (T01/T05/T14, read), inventory/evidence/
fingerprints обновлены. AUTH01 binding на existing external operation
account.resources.admin, programmatic_api=false; typed DTO в contract OpenAPI
и generated TS. Proxy method/path allowlist генерируется AUTH06; отдельный
тест подтверждает новый POST в обеих оболочках и405 GET без forwarding.
Старые routes/pages/permissions/science semantics не меняются.
Actual check_routes PASS: API290, bindings294, inventory683, added/missing[];
относительно базы6f добавлен ровно1 API route, новых pages/internal ops нет.

Default admin-resources дополнен unit/двумя UI component и proxy regression
suites; strict native runner требует4 непустые обязательные suites и0 skips.
Прежние ARP-00/01/quota/wallet/uncertain тесты не удалены/не ослаблены;
unit coverage fixtures адаптированы к4 suites, новый тест ловит пустой ARP-02.
Существующий CI admin_resources.yml подхватывает проверки без новых deps.
Документация: docs/arp02_admin_diagnostics.md и
arp02_admin_diagnostics_vm.md; spec и scripts/local_gates.md обновлены.

Локальные результаты PASS: admin-resources43 Python +20 Jest, AUTH04 unit20,
AUTH01 registry/DTO/windows-locale checks, AUTH0069 unit + inventory и INDEX
parity. Strict native resource gate44 tests0 skips (прежние35+9 ARP-02).
Отдельные прогоны: ARP-02+auth04 sessions52 tests; auth19 email/OIDC52 tests
(не суммировать повторяющиеся imported regression cases как новые).
Обе production Next.js сборки embedded/standalone PASS. После уточнения
нулевого quota текста повторены UI/proxy и финальные map/DTO/INDEX проверки.
Python compile, diff --check PASS. Это локальные проверки, не VM UI приёмка
и не final-image PGV certification.

На VM нужен штатный coherent image release после доставки/commit/push/CI
тимлида и pull нового SHA: build3 images, capture, IPC, A/B, candidate/recreate,
preflight/drain/apply/readiness/live UDS/HTTP/UI и stop candidate. Base-only
compose recreate не предлагается. Новых DDL/0040/ENV/secrets/security/transport
изменений нет, ARP-01 periods не активируются. Реальный доступ пользователя
не продлён; следующий этап ARP-03. Полный порядок и read-only UI приёмка в
VM-документе, первая build-команда после установленного release context —
в чате. Standard ZIP содержит только текущие новые/изменённые файлы,
полный worklog14 и протоколы; manifest scripts/arp02/files.txt.

---

## ARP-02 CI repair — PGV route delta и классификация таблицы (10.12.2026)

По прямому указанию тимлида создан отдельный checkout на
a6595f7b9ba6eab999456947f075bdda46164da9. Другие рабочие копии не изменялись,
commit/push не выполнялись. Оба сообщённых сбоя воспроизведены на Linux:
это пропуск интеграционных классификаций в предыдущей поставке ARP-02,
а не следствие перехода тимлида на другой Windows-компьютер.

Причина первого сбоя: scripts/pgv_png_overflow/check_routes.py сравнивает
API/pages с исторической базой 98e8018. Фактическая AUTH00 карта была
корректна, но точный список допустимых добавлений не содержал уже
reviewed POST /v1/admin/resources/diagnostics. Добавлен только этот маршрут,
сохранены исходная база, запрет удалений и все восемь проверок семантики
прежних маршрутов. Сравнение выделено в validate_changes; отрицательные
тесты проверяют unknown/missing additions, удаление и каждое изменение
защищённых полей. Assertion теперь сообщает лишние/недостающие additions.

Причина Jest: generic html-table scanner обнаружил новую таблицу
AccountDiagnostics.tsx. Для административной диагностики добавлено точное
имя файла в существующее ops_admin exclusion с причиной ARP-02. JSON-твин
перегенерирован штатным scripts/pgv00/export_registry.ts. Научные 92 sites,
12 групп исключений, family/unknown-site guards и denominator сохранены;
неизвестные научные таблицы по-прежнему блокируют CERT. Отдельный тест
фиксирует точную классификацию и отсутствие wildcard.

Проект решения: исправить две точки интеграции, воспроизвести RED до
исправления, проверить GREEN и усилить ранние профильные гейты. Риски:
не разрешить произвольный route drift и не скрыть научные таблицы широким
исключением. Новые негативные тесты и точные allowlist/targets ограничивают
эти риски. Runtime, права, квоты, финансы и ограничения аккаунтов не меняются.

В pgv-png-overflow добавлены route-delta unit и coverage oracle; в
admin-resources также добавлен coverage oracle. Это закрывает пропуск при
узком запуске административных тестов. CI workflows используют те же
гейты; новых dependencies и настроек окружения нет. scripts/local_gates.md
обновлён. Карта роутов в этой корректирующей поставке не меняет ни одного
entry: обновлены только AUTH00 source fingerprints и reviewed test sources.
Actual check_routes PASS: API 290, bindings 294, inventory 683, added/missing [].
Относительно исторической базы PGV допустимы ровно recovery + diagnostics;
прежние route semantics сохранены.

TDD evidence сохранено в scripts/arp02_ci_fix/protocols: реальный RED
check_routes, RED coverage (две исходные ошибки и новая regression),
RED отсутствующего validate_changes, затем GREEN: 3 route-delta unit и
17 coverage tests. Полные результаты профильных гейтов и сборки ниже.

Финальный локальный прогон PASS: pgv-png-overflow — 12 Python + 25 Jest;
admin-resources — 43 Python + 37 Jest; AUTH00 — 69 unit, inventory и INDEX
parity; полный Jest — 318 passed suites, 1 прежняя skipped suite,
3651 passed tests, 2 прежних skips, 0 failures. Coverage cases повторяются
между targeted/full прогонами и не считаются отдельными новыми тестами.
В составе jest gate успешно выполнены production build print-renderer и
typecheck embedded/standalone. Python compile и git diff --check PASS.
Это локальная проверка; новый GitHub CI тимлид запускает после применения
пакета и собственного commit/push. Windows в этой сессии не запускался.

ZIP содержит только файлы текущего исправления, полный worklog14, точный
manifest scripts/arp02_ci_fix/files.txt и RED/GREEN протоколы. Перед
AUTH00 локально требуется явный git add по этому manifest: gate проверяет
INDEX. Переустановка окружения не требуется для указанных двух ошибок.
Для этого CI repair отдельная пересборка/команда на VM не нужна; при
доставке ещё не развёрнутого ARP-02 исправление войдёт в его штатный
coherent release нового SHA. DDL/ENV/secrets не менялись.

---

## ARP-03 — безопасный named lifecycle (11.12.2026)

По прямому указанию тимлида выполнена синхронизация до
cd792e19e6bb75df7d176d91270624625300da87 в отдельный чистый worktree.
Изучены AGENTS.md, spec_admin_personal_access_plan.md, ADR ARP-01,
AccountLifecycle, named resources/MFA boundary, схема0039, HTTP/proxy,
диагностика, resource/worker/wallet guards и существующие native тесты.
Предыдущие рабочие копии не перезаписывались, commit/push не выполнялись.
В полный журнал перенесена ранее выданная запись релиза ARP-02 на VM.

Проект: узкая named ADMIN оркестрация, AccountLifecycle transaction seam,
строгий контракт вместо публичного AccountChange, shared transaction для
Account/invalidation/receipt/audit. Риски: stale/revoked actor, подмена target,
отзыв последнего OWNER, MULTI последствия, resurrection SID/финансового
состояния, unfunded renewal, частичный commit и повтор после потери ответа.
Дизайн и границы: docs/arp03_lifecycle.md. Trusted change/membership CLI
не монтируются в HTTP; их прежний operator audit и поведение сохранены.

Новый POST /v1/admin/resources/lifecycle. Действующие операции:
suspend_account (active→suspended) и restore_account (suspended→active),
с Account и выбранным subject binding, Account/Identity CAS, свежей MFA≤5min,
Origin/CSRF, reason и отдельным MULTI ack. Actor только из текущей person
ADMIN session; OWNER, API/service keys не получают полномочий. На текущем
Account администратора команда запрещена. Closed/отозванная membership/
suspended или service Identity, forum/internal/demo план не восстанавливаются.
Restore отвергает locked wallet; suspend не снимает finance lock.

Restore не продлевает expiry и не создаёт ресурсов. Обе статусные команды
терминально отзывают SID/challenges только target Account; соседний Account
и его SID того же subject сохраняются. Роли, tenant, seats, memberships,
пробные grants/receipts/lots, purchased/refund/dispute и старые holds не пишутся.
IssueAccess из ARP-01 принимается строго, но 409 access_resources_not_ready
явно блокирует новый период до ARP-04 writer/readers. Это обязательный барьер
ADR, а не успешная выдача. Account-only renewal нарушил бы контракт: после
входа вычисления продолжили бы попадать в истёкший legacy grant. Периоды,
profile/head, funding и новые CU в этом срезе не активируются. Сквозной
expired-trial кейс ещё требует ARP-04/05, затем ARP-06…08.

Account locks сортированы, затем Identity locks; actor/MFA повторно проверяются
в UoW, membership удерживается до commit. Версии и clock берутся после locks.
Deadlock/serialization abort дают безопасный409. Receipt в существующей
immutable0038 auth_resource_commands; digest namespace включает operation,
actor/account binding — в unique key. Совпадающий replay возвращает receipt
до CAS, но после текущей authority/visibility; другой body —409. Raw key не
сохраняется. Mandatory auth_account_changed audit содержит текущий named
subject, auth_session, reason, command UUID и before/after versions.
Сбой audit/receipt/DB откатывает статус, invalidation и все эффекты команды.

UI обеих оболочек: отдельный блок состояния у выбранного email Account,
reason/explicit confirmation/MULTI ack, disabled во время команды,
перечитывание authoritative snapshot после receipt, key retention при потере
ответа, отбрасывание late response после ухода с target. Старые numeric формы
и active-expiry объяснения сохранены. Диагностика дополнена subject_version.
UI не отправляет unsafe JavaScript integer CAS-версии; bigint округление не
может превратить stale snapshot в допустимую команду. Новый период подписан
как недоступный до ARP-04. Domain refusals не чинятся повторным MFA.

OpenAPI: FastAPI нормализует Schema.maximum в float и округляет int8 MAX.
Сравнение учитывает только известную int8 MAX форму, затем устанавливает
точный integer Pydantic schema; остальные collision guards сохранены.
Regression проверяет MAX принимается, MAX+1 отвергается, опубликованный
maximum остаётся точным int. Новые schemas/TS DTO, AUTH01 external binding
account.resources.admin/programmatic_api=false и proxy allowlist обновлены.
Маршруты затронуты: ровно один новый POST lifecycle; API291/bindings295/
inventory684, actual added/missing[]. Старые entry semantics/pages не менялись.
PGV и admin historical exact allowlists расширены ровно новым reviewed route;
negative unknown/missing/removal/reclassification tests сохранены.

TDD: unit и UI RED до новых модулей, дополнительно настоящий HTTP RED404
на неизменённой базе cd792e1, затем GREEN. Native тестовый сервер использовал
только loopback TCP: текущая локальная среда запрещает Unix socket creation.
Это не изменение production UDS, sandbox или VM. Отдельный helper не печатает
DSN; CI использует explicit disposable service DSN.

Подтверждён общий native прогон80 tests,0 skips: прежние ARP-00…02 и resources,
новые12 HTTP lifecycle и прежние24 AUTH-08. Проверены реальный uncertain render
с reservation/postings и неизменностью holds/budgets/lots/claims; CAS/replay,
две разные named MFA ADMIN транзакции; current/revoked SID, sibling Account;
expiry/locked wallet/closed/revoked/Identity; Origin/CSRF/owner refusals,
duplicate/oversized HTTP body и безопасный audit rollback. У второго admin
только test provisioning initial enrollment_allowed; proof/login/MFA по
настоящему HTTP, не подмена authority. Итоги прочих гейтов и сборок ниже.


Финальный локальный прогон PASS: pgv-png-overflow12 Python +25 Jest;
admin-resources49 Python +42 Jest; auth0810 unit; AUTH01 generation/registry/
Windows-locale parity; AUTH0069 unit + inventory/INDEX parity. Полный Jest:
319 passed suites,1 прежняя skipped suite;3656 passed tests,2 прежних skips,
0 failures. Test cases между targeted/full прогонами не суммировать.
Production Next.js builds embedded и standalone PASS; renderer build и
обе typecheck PASS. Standalone Google Fonts первый запрос дал socket hang up,
штатный retry прошёл; mocks/fonts/env/source ради сборки не подменялись.
Native80 выполнены отдельно; предупреждение default auth08 gate «live PG
не проверен» относится к самому default runner, а не к отдельному native акту.
Python compile, diff --check и финальная actual route/INDEX parity PASS.

В строгом native runner теперь5 обязательных непустых suites; прежние
ARP-00/01/02 missing/skip regression fixtures расширены до5 без ослабления
отрицательных assertions. Предварительные отказы из-за старых4-item mocks
и test provisioning исправлены, финальный общий прогон зелёный. CI workloads
admin_resources.yml/pgv_png_overflow.yml потребляют обновлённые local_gates,
новых dependencies/workflows не добавлено. Новая Windows/CI/VM приёмка
тимлидом ещё не выполнялась и локальными результатами не объявляется.

На VM нужен штатный coherent release3 образов после доставки/commit/push/CI
тимлида, pull нового SHA и установки нового release context. Миграции,
0040, новые ENV/secrets/security/transport changes не нужны. Следовать
regular_release/08_december_2026.md и docs/arp03_lifecycle_vm.md; build,
capture/IPC/A-B/candidate/recreate/preflight/drain/apply/live/HTTP/UI/stop
candidate. Uncertain/holds не сбрасываются. В этой задаче VM не изменялась,
реальный доступ пользователя не продлевался. Rollback старых images пока
допустим по штатному baseline, новых period heads нет. После ARP-04 это
условие нужно пересмотреть до первой активации.

Пакет только текущей задачи: scripts/arp03/files.txt, RED/GREEN протоколы,
дизайн/VM-документ, обновлённые source/contracts/maps/gates и полный журнал.
ZIP CRC/пофайловое соответствие исходникам проверены, commit/push отсутствуют.

---

## ARP-04: согласование периода с ресурсами (база241087c) 11.12.2026

Синхронизация по явному поручению тимлида до
241087c2111663d05cbcb093437afc2d45ab9262; отдельный detached worktree.
AGENTS.md изучен и соблюдён. Коммитов/push нет, VM не изменялась. Предыдущий
полный журнал дополнен уже принятой UI/VM записью release241087c выше.

Проектирование: docs/arp04_resources.md + ADR ARP-01. ARP-00 VM факты учтены:
активные Identity/membership, истёкшие Account/trial grant, analysis10/10,
100 expired promotional CU, spendable0. Решение — новый immutable access_period,
не продление старых trial/grant/lot. Сохраняются Account/tenant/история, root
analysis/API/concurrency counters и spent/reserved. Funding path — отдельный
finite period + explicitly approved root sponsor + spendable wallet/new credit;
старый Account CU ceiling не ограничивает новую денежную ветвь. Общие parent
сроки/бюджеты не расширяются. При недостатке funding — отказ до применения.

Цепочка миграций сверена: свободный номер0040. Новая explicit additive миграция
создаёт immutable prepared policy revisions, period/event/receipt, CAS heads,
empty-by-default source approval/runtime certificate и SQL consistency guards.
SQL0019…0039/checksum не менялись. Legacy unique grant/auth12 guards сохранены.
Никакого request DDL, auto-approval, auto-trial, auto-credit, releases/reset holds.

Named ADMIN fresh MFA/Origin/CSRF orchestration ARP-03 расширен: edit_policy
только готовит revision; preview проверяет authoritative state без эффектов;
issue_access в одной UoW создаёт конечное окно и бюджеты/explicit expiring promo
credit, новую binding, зеркала Account/limits, invalidation, audit и receipt.
Replay однократен; Account/Identity/profile/access/source CAS; MULTI bound ack.
Closed/revoked/finance/busy не снимаются. Только quiescent target. Uncertain
задания/удержания сохраняются. Новые API-key/session/worker consumers, diagnostics
и ARP-00 CLI используют общий reader, без fallback с повреждённого нового head.
Prepared policy не меняет active capabilities до нового периода. Старый numeric
allocation endpoint отказывает period-managed Accounts. Полная форма профиля
остаётся ARP-05; этот срез даёт контракт/API, а не объявляет готовой форму UI.

Дополнение к bounds ARP-01: 366d могут пересечь14 UTC-месяцев, funding snapshot
16→17 budget entries (3lifetime+14API). Само окно/денежные пределы не расширены.

Роуты затронуты: +POST /v1/admin/resources/access-preview (READ preview),
существующий lifecycle получил edit/issue. AUTH00 явно reviewed изменения его
resource/admission. OpenAPI/TS, registry, proxy allowlist и inventory обновлены.
Task-specific exact delta guard не разрешает посторонние изменения маршрутов;
исторические admin/PGV allowlists расширены только точным новым путём.
Trusted provisioning/migration/runtime activation также явно классифицированы
как local OPERATOR surface, не HTTP. local_gates/CI admin native требует6 suites
без skip/empty; тесты runner обновлены с сохранением строгости.

TDD: unit RED до reader; native RED без0040 и HTTP422 на edit до writer.
GREEN: expired trial→prepare→preview→issue/replay→fresh login→реальный upload,
spent10→11 без изменения старых scopes/trial/postings/lots в issue; wallet credit
только explicit, новый lot истекает с периодом. Реальный positive CU admission
использует source+period и игнорирует legacy Account CU=0; PNG unpriced, проверен
отдельно через real queued→claimed→uncertain и отказ перехода без снятия holds.
Отрицательные native проверки: source capacity/NULL/approval, audit rollback,
active-vs-prepared policy, renewalCAS/no-rewind, concurrent same-key once,
stale issue, runtime readiness barrier и exact expiry boundary.

Release design: contract marker в API image; apply/rollback preflight делает
read-only one-shot DB heads probe через captured ordered Compose inputs даже
после stop API. При heads>0 unaware API запрещён, probe error fail-closed.
Runtime activation допускается только после подготовки current+captured rollback
contract-aware images. Сначала coherent3images + explicit0040, затем compatible
successor baseline, activation и отдельное согласованное funding approval.
Порядок/безопасные команды: docs/arp04_resources_vm.md; штатный регламент дополнен.
Новые секреты не нужны. Старые release bundles/images и8 uncertain на VM сохранять.

Результаты финальных проверок и состав пакета приведены ниже после завершения
проверок. Docker final-image/VM rollout и UI выдачи нового периода в production
этой локальной поставкой не заявляются.

Финальная проверка ARP-04:

- Native контур admin/ARP00…04:66 PASS без skips. Дополнительный native
  Accounts/AUTH12 ledger/AUTH13 workers/AUTH21 wallet/ARP04:114 PASS без skips
  (наборы частично пересекаются). Одноразовый локальный TCP PostgreSQL,
  production DB/секреты не использовались. Native CI16/18 ещё выполняет тимлид.
- Full Jest:319 suites PASS,3657 tests PASS,1 suite/2 tests штатно skipped.
  Renderer TypeScript build и typecheck обеих оболочек PASS. Production
  build embedded+standalone PASS. Дефект PGV unknown scientific site не вернулся.
- Финальные local_gates: pgv-png-overflow, admin-resources, auth08, auth01,
  auth00 PASS. AUTH00 unit69 PASS, INDEX/worktree/source parity PASS;
  actual API292=inventory292, registry296; inventory684→686, +1 API preview
  и +1 trusted OPERATOR surface. Existing route delta только lifecycle
  resource/admission, удалённых API/page нет. Proxy allowlist292 PASS.
- AUTH03 compatibility41 PASS, AUTH08 unit10 PASS; отдельные ledger/worker/
  wallet unit53 PASS. Новые ARP04 unit9 PASS; release+ARP04 controls25 PASS.
- Промежуточный AUTH08 RED выявил неточный shared FakeAuthority: schema-version
  query получал to_regclass-shaped row. Исправлен только fixture, отдельно
  закреплён fail-closed частичной схемы. Production guard не ослаблялся.
- Финальный review добавил повторный head/compatibility probe после stop
  publishers, до recreate. Тест гонки last-moment issue/old rollback PASS.
  Старый offline release switch-test теперь учитывает явный read-only probe
  и по-прежнему проверяет частичный operation journal при отказе renderer.
- Промежуточный AUTH00 честно отказал при изменении reviewed helper/test после
  snapshot. После завершения review карта обновлена, весь manifest явно stage,
  финальный AUTH00 прошёл. В пакете сохранены RED/промежуточные протоколы и
  окончательные GREEN, они не выдаются за одну непрерывную зелёную попытку.
- История worklog14 сохранена полностью. Поставка — только текущие новые/
  изменённые файлы по scripts/arp04/files.txt; ZIP CRC и bytes каждого member
  сверяются с worktree. git diff --check без замечаний; HEAD остаётся241087c,
  commit/push не выполнялись.

VM: coherent release трёх новых images + explicit0040, без новых секретов.
Перед первой выдачей подготовить contract-aware captured rollback baseline,
включить runtime и отдельно согласовать/одобрить finite funding source.
Форма персонального профиля — ARP-05. Состояние production и8 uncertain эта
поставка не меняла. Инструкция — docs/arp04_resources_vm.md, регламент
regular_release/08_december_2026.md дополнен фактическими изменениями CLI.

---

## ARP-04 HOTFIX01: локальные Windows gates и AUTH07 fixture (11.12.2026)

После распаковки основной поставки тимлид выполнил полный local_gates на
Windows C:\Users\User\CISStat-TS-Analysis: все гейты PASS, кроме admin-resources
(first unittest step) и auth07 (pytest test_auth07_admin_sessions.py). Сводка
не содержала traceback. На сохранённом составе ZIP причины исследованы и
воспроизведены без изменения окружения пользователя/VM.

План: воспроизвести оба отказа, добавить переносимые пути/Windows locale оракул,
исправить только тестовую authority и route-gate чтение, проверить настоящий
preflight refusal/ADMIN/MFA/OWNER, обновить fingerprints и выдать overlay.
AGENTS.md перечитан. Риск: нельзя обходить строгую schema check или rollback
совместимость ради зелёного теста. Production reader/authority/DDL не менялись.

RED AUTH07:7 failed/4 passed, named ADMIN и отрицательные роли получали503.
Причина — локальный FakeStore всегда возвращал to_regclass-shaped непустой dict,
даже для auth_schema_versions. Исправлен fixture: present=None для metadata,
None (нет строки) для версии, AssertionError на неподдержанный запрос.

RED admin-resources portability: Windows-style argv содержал
C:\review\release\baseline-stack.json, а тест ожидал /release/baseline-stack.json.
Ожидание теперь строится из того же bundle; проверяется полный аргумент и отказ
реального preflight на contract-unaware API. В suite входят native temp path и
PureWindowsPath. Дополнительно выявлено и воспроизведено UnicodeDecodeError на
cp1251/cp1252: ARP04 route checker читал UTF-8 inventory без encoding. Исправлен
явный UTF-8, добавлен regression полного неизменного JSON на обеих code pages.
Новые тесты имитируют конкретные различия путей/locale на Linux, не заявляют
полноценный Windows runner. Native CI остаётся следующим шагом тимлида.

Первые GREEN: admin unit59 PASS, AUTH07 HTTP11 PASS, включая ADMIN без MFA,
analyst/OWNER отказ, аноним, surrogate и прежний API-key путь. Gate topology
не меняется: новые regressions уже входят в штатный admin-resources корпус.
Подробности применения — docs/arp04_hotfix01.md. Hotfix не меняет роуты,
авторизационную политику, исходники runtime, Docker inputs или SQL0040; AUTH00 карта обновлена
только для точных source fingerprints/review fixture. Дополнительного VM release
из-за этой поправки нет; основной порядок ARP-04 (3images+0040) сохранён.
Финальные результаты гейтов и целостности overlay записываются ниже.


HOTFIX01 — финальная проверка:

- local_gates --only admin-resources,auth07,auth00 --skip-install: все3 PASS.
  admin unit59 PASS, UI43 PASS; AUTH07 HTTP11 PASS и ещё11 PASS в штатном
  windows_parity (блокировка resource). AUTH00 unit69 PASS, actual parity и
  INDEX/source fingerprints PASS. Новый locale test входит в обычный gate.
- Обе production сборки embedded/standalone повторены и PASS. Runtime/UI/SQL
  исходники и Docker inputs побайтово совпадают с основной поставкой ARP-04;
  новая runtime native DB сертификация для этой тестовой поправки не заявляется.
- Дополнительная cp1251/cp1252 ошибка воспроизведена при прямом запуске checker
  без UTF-8 mode. local_gates уже задаёт PYTHONUTF8=1, поэтому её не приписываем
  исходному unittest FAIL из пользовательской сводки. Явный UTF-8 устраняет
  зависимость standalone helper от локальных настроек.
- Все entries inventory совпадают с основной поставкой; новых/удалённых роутов
  и изменений их policy/admission/effects в HOTFIX01 нет. Перегенерированы
  только source fingerprints после review изменённых tests/helper и добавления
  fixture в reviewed_sources. Прежний exact-delta guard сохранён.
- Overlay ZIP содержит только изменения к основному ZIP и полный worklog14;
  объединённый scripts/arp04/files.txt сохранён, отдельный hotfix manifest —
  scripts/arp04/hotfix01/files.txt. Тестовые временные файлы не входят в пакет.
  CRC/byte parity и наложение поверх основной поставки проверяются перед выдачей.
  Коммитов/push/действий на VM нет. Полный local_gates и Windows CI перед push
  повторяет тимлид; остальные гейты его исходного полного прогона были PASS.

## ARP-04 + HOTFIX01: штатный релиз на VM,0040 и совместимый baseline (11.12.2026)

Основание записи — возвращённые оператором результаты Bash-команд в этой
сессии. Тимлид сообщил: полный local_gates и CI зелёные, pull на VM завершён.
Контекст VM: /opt/cisstat/CISStat-TS-Analysis, чистый checkout/HEAD=origin/main.
Полная ревизия: f9c8f0e5470a0c324d6c863119a25d1c3eabe952.
Source tree: acbf9b1cdedb3ec04de9fbcedd39e0557c241465.
Stack project cisstat-stack; production renderer project deployment.
Секреты, env/config dump и DSN не выводились. Команды выдавались по одной.

### Применённый релиз

Bundle: /opt/cisstat/releases/regular-f9c8f0e5-20261211T121201Z.
Все три образа built=true, revision/tree совпадают с контекстом:

| Роль | Действующий image ID |
|---|---|
| api | sha256:fd5223ee6e2f72c1cef369982ec3d1680c318e7db1c6fa00f469d7e2b0dff864 |
| web | sha256:801e40ddf59e38bdef6edfda637bf701e39caeb36eb4e56bbfee61cebadf5003 |
| print-renderer | sha256:8725a310ec1b6cc4363b01ea07c6ff58279581d7ef90e9f5ad29347097fc9bf9 |

Перед сборкой: Python3.12.3, Docker Compose v5.7.0; свободно164GiB на root.
Созданы отдельные IPC volumes cisstat_renderer_ipc_4aa36e8b1530 и
cisstat_renderer_ipc_4aa36e8b1530_candidate. Pins загружены, non-secret
operator-context.env сохранён с mode0600.

Capture исходного baseline: captured=true, transport=uds. Сохранены прежние
images релиза241087c:
api sha256:18c3e52ebe04ab89aee0f37a2470055892e59e6f5f298e76cb69001fa0ccbfd9;
web sha256:e0284c688397d6cab54fa88d915e7abe3b0d596e797ac4c991a71ae5799662c5;
renderer sha256:dbe3c8ff67013fc1c551240137ddca586f5d0e0b950c3dc8df59875ca0091fa7.
Ordered Compose inputs/baseline files сохранены, вручную не редактировались.

A/B нового renderer: CHROOT_RULE_CANDIDATE. Namespaces-chroot PASS;
builtin/reference — контролируемый no usable sandbox, namespaces — chroot
refusal. Все isolation_ok=true; sandbox не ослаблялся.

Candidate project cisstat-pgv13-4aa36e8b1530-candidate. Первый native:
passed=true, mode=candidate-api-image; верные API/renderer images, общий
candidate volume и UDS. Candidate SIGKILL выполнен один раз; force-recreate
с --wait дал Healthy. Второй native passed=true, recreate_verified=true.
Container ID изменился с
b5862a9754bc124d0c8a5ea9e14148e77f8f97c21c12e7871cf5a5fb7934aee6
на b170a61832fb4574cf128dc5347d463e9575e76d3d6e3e442b8bf1444dd99071;
volume/image сохранены. Общий preflight passed=true, rollback=false,
совпадают три новых image IDs.

Drain: active=[], blocked=false, uncertain_retained=8; восемь связанных
документов rendering/worker_state=uncertain. Массовых reset/requeue/release/
refund не выполнялось. Оба publishers cisstat-stack-web-1 и
cisstat-stack-api-1 остановлены.

После stop и ДО apply выполнен scripts/arp04/migrate_vm.py --publishers-stopped
через candidate API image и captured ordered Compose inputs.
Результат: schema=0040_admin_personal_access, ready=true, changed=true.
История trial/grant/lot/postings этой миграцией не продлевалась.

Штатный apply --quiesced: action=apply, mutation_started=true, phase=started,
ожидаемые три images. Readiness_checked=false у этого промежуточного ответа
вручную не редактировался. Затем live API→UDS→renderer:
passed=true, phase=complete, mode=live-api,
production volume cisstat_renderer_ipc_4aa36e8b1530,
renderer container
3558436e4396cf505cbf799a5473d0fea557e70d522be1dd50d0a08f058a9a5d.
Parent hardening/TCP closed/readonly/lifetime_lock/readiness=true.
UID/GID10001, socket0660, directory0750, PID512, memory2GiB;
PID max и memory OOM events=0. Cancel/deadline/request_cap negative checks PASS.
Все signature/CRC/dimensions/300ppi/IDAT/IEND checks прошли для трёх PNG
smoke profiles. Recreate_verified=false у live ожидаем: recreate доказан
отдельным candidate report. Внешние web HTTP200 и api HTTP200.

### UI-приёмка и граница функционала

Оператор подтвердил: поиск и диагностика работают, новый PNG скачивается.
Отдельно проверена старая форма «Лимиты и начисления»: попытка увеличения
ресурсов дала resource_parent_budget_limited — штатный отказ при недостатке
свободного parent budget без разрешения его расширять. Команда отклоняется
целиком транзакционно. Общие sponsor/campaign бюджеты для приёмки не увеличивали.

Эта форма использует прежний allocations endpoint. ARP-04 не подменяет её
новой формой персонального профиля: полная форма остаётся ARP-05. Существование
новых серверных edit/preview/issue команд не означает автоматическое продление
trial или выдачу CU. Отказ старой формы не принимался за успешное увеличение квот.

После подтверждения UI candidate остановлен:
cisstat-pgv13-4aa36e8b1530-candidate-print-renderer-1 — Stopped.
Контейнер/volume сохранены. Production этим stop не останавливался.

### Подготовка совместимого отката и активация

Ссылка на применённый первый bundle сохранена в ARP04_ROLLOUT_BUNDLE и его
operator-context.env. Затем из ТОГО ЖЕ approved SHA/tree создан отдельный
successor bundle:
/opt/cisstat/releases/regular-f9c8f0e5-20261211T132224Z.

Второй build завершён, его новые image IDs:

| Роль | Образ второго bundle — собран, не применён |
|---|---|
| api | sha256:08702c1fa265e3d67365d0dcf147101a2f7aea6f4faa82ea8eb4df40ce7c1bb5 |
| web | sha256:9af2f08cb762b4bb6901155c1762cc354e213fa0fa85c52fda3a59e73ba88a8d |
| print-renderer | sha256:b52f28f5ac8b00e363656b9e5e716600972d6e4f924c8058c631a3a09c308370 |

Pins/context второго bundle сохранены отдельно, включая ARP04_ROLLOUT_BUNDLE.
Затем capture во ВТОРОЙ bundle сохранил реально работающие совместимые images
ПЕРВОГО ARP-04 rollout (api fd5223…, web801e40…, renderer8725a3…), transport=uds.
Второй bundle служит сохранённым reference с aware baseline, повторный apply
второго набора образов не выполнялся. Действующие production image IDs остаются
в первой таблице, а не в таблице второго build.

scripts/arp04/enable_runtime.py --bundle <второй bundle> проверил contract markers
текущего и captured rollback API и зафиксировал readiness/audit:
contract=arp.personal_access/1, enabled=true, changed=true.
Фактическое rollback-переключение не запускалось: подготовлен и проверен
совместимый baseline по регламенту. Первый baseline241087c не понимает новые
periods; после первого нового head откат на unaware API запрещается preflight.
Старые/new bundles, ordered inputs, .env, pinned images и volumes сохранять.
Будущие переключения выполнять текущим release.py по регламенту, без base-only up.
Откат images не откатывает DB/периоды/ledger/удержания.

Финальная read-only проверка из работающего API:
schema_ready=true; runtime_enabled=true; accounts_with_new_period=0;
approved_funding_sources=0; uncertain_retained=8.

Итог: технический rollout ARP-04 принят,0040 применена, механизм активирован,
aware rollback reference сохранён, восьмёрка uncertain удержана.
На VM пока не создавались новые административные периоды/одобренные funding
sources. Сквозная VM-приёмка issue_access для конкретного Account с finite
funding/credit этой записью не заявляется. Следующая выдача требует явно
согласованных ёмкостей/UTC окна источника и выбранного профиля; произвольные
production лимиты из тестовых fixtures не переносить. UI профиля — ARP-05.

Новые секреты не потребовались. pgv13_certified=false остаётся ожидаемым:
release smoke/UI-приёмка не заменяют полный PNG/content/visual/OCR акт.

Для этой записи считан полный worklog14 с точной GitHub-ревизии f9c8f0e,
исходная история сохранена. Изменён только журнал; код и route inventory
не изменялись. ZIP содержит worklog/worklog14.md с полной историей.
Проверены исходный Git blob SHA, CRC ZIP и bytes каждого member.
Коммитов/push из сессии нет; дополнительные VM-команды для записи не нужны.

---

## ARP-05 — индивидуальный профиль, квоты и явная выдача периода (11.12.2026)

База main@62f0569b909ec93c79733cd9f0c273aca1b74b14, чистый клон по прямому
поручению тимлида. AGENTS.md и полный worklog14 изучены. Предыдущая история
журнала сохранена побайтно. Проект/риски составлены до runtime изменений:
docs/arp05/individual_profile.md. Commit/push и обращения к VM не выполнялись,
секреты/DSN production не получались.

Реализован общий PersonalProfileEditor в /admin/resources обеих оболочек:
email→явный Account→prepared policy→source/UTC/envelope/explicit CU→preview→
confirmation→existing atomic issue→receipt/authoritative reread. Политика
starter/professional/enterprise, полный nullable numeric replacement,0 отдельно
от наследования, total analyses без reset, finite concurrency. Возможности —
прежние тарифные capabilities; новых role/feature/internal/stage overrides нет.
Подготовленная revision отдельно от active policy и не меняет runtime сама.
Форма доступна для подготовки и при expired trial; suspend/closed/revoked/finance/
busy/uncertain guards не снимаются. Для period-managed Account старая numeric
форма скрыта; отчётные бюджеты/история и отдельный lifecycle остаются. Диагностика
при подключённой форме больше не утверждает «выдача пока не подключена».

Новый POST /v1/admin/resources/access-context: named person ADMIN session/MFA,
Origin/CSRF, явный Account/subject membership binding до чтения источников,
независимый READ ONLY REPEATABLE READ snapshot. DTO — только account/identity
версии/статусы, prepared/active policy и access head, runtime readiness, первые100
active approved root sponsor (truncated) либо точный UUID, максимум128 бюджетов
выбранного источника. Money/spent/reserved/availability — точные десятичные
строки. Нет approval/provision/sweep/lifecycle/admission/DDL или raw actor/reason/
email_hash/env/scientific payload. Остатки источника показываются после spent/
reserved; неполный бюджетный список не выдаётся за полные CAS preconditions.

Форма не назначает production значения по fixture. Исследования/API envelope
вводятся явно; новые CU — отдельное десятичное значение до6 знаков, BigInt→micro,
expiry=конец периода. UTC ввод не зависит от browser timezone, полуоткрытое окно
с точным набором API месяцев. Серверный preview показывает remaining analyses,
current-month API, concurrency, wallet after explicit credit и конец. Shared
funding ack и account-bound MULTI ack раздельны. Изменение inputs/source/context
сбрасывает preview/confirmation; availability повторно проверяется writer.
Старые trial/grant/lot/postings, spent/reserved и8 uncertain не переписываются.

Команды записи и authoritative consumers ARP-04 не менялись. CAS берётся из
нового серверного snapshot, unsafe JavaScript versions/preview counts блокируются;
проверены также следующие Account/access/profile versions до записи. Receipt
проверяется на target/operation/version/period/credit/end; после него обязателен
reread. При network/5xx/неверном receipt outcome неизвестен: inputs заморожены,
retry повторяет **тот же полный body/key**, без новой выдачи/нового preview.
Явные4xx позволяют исправить входные данные. Уход с target отбрасывает late UI
responses. При отзыве выбранного source ошибочное чтение сбрасывает выбор, чтобы
можно было заново прочитать профиль и выбрать другой одобренный источник.

TDD: до реализации actual native HTTP404 и proxy405 на context; UI scaffold
9 FAIL/1 PASS, RED missing native suite. После реализации добавлены отдельные
негативные review cases: неизвестный/unsafe preview, нулевая/nullable политика,
MULTI, точный CU и UTC boundary, pending retry, source revoke recovery, рост
CAS за JS safe bound, подключение диагностики. Первые native fixtures ошибочно
проверяли две одинаково названные SQL колонки и логинили expired owner — исправлены
только fixtures. Native промежуточный проход выявил отсутствующую локальную
переменную при сохранении прежней concurrency; исправлено явное чтение budget.
Поздний boundary case >128 budget rows выявил отсутствие нового отказа в общем
_MESSAGES: KeyError→generic503; добавлен funding_context_too_large, native требует
точный409 и код. Guard не заменён общим503 и список не обрезается молча.

AUTH01 isolation: первоначальный импорт DTO из runtime service втягивал argon2,
которого нет в contract-only requirements. В чистом минимальном venv сохранён
RED ModuleNotFoundError; DTO вынесены в profile_context_contract.py. Затем
26 AUTH01 unit, generate/check и CP1251/CP1252 Windows locale проверки PASS,
без расширения requirements и scientific/runtime зависимостей этого гейта.

Роуты затронуты ровно одной добавкой read context: API292→293, registry296→297,
inventory686→687; pages43 и прежние semantics сохранены. AUTH00 entry/policy/
reviewed sources/fingerprints, AUTH01 registry/OpenAPI/TS и compiled proxy allowlist
обновлены. Exact ARP05 delta guard запрещает unknown/missing/removal/reclassification;
исторические admin/PGV/ARP04 allowlists расширены только этим reviewed путём.
Новых transport/storage/operator surfaces нет. Новый HTML table не вводится;
scientific coverage denominator и unknown-site guards не менялись.

Default admin-resources включает новые UI/client/unit и exact route regressions;
strict native runner требует7 непустых suites/0 skips, старые missing/skip mocks
расширены с сохранением отрицательных assertions. Существующий CI admin_resources.yml
гоняет тот же runner на PG16/18; новых workflow/dependencies нет.
Обновлены scripts/local_gates.py/.md, spec, дизайн и docs/arp05/vm.md.

Новые DDL/ENV/secrets/автофинансирование не нужны. Нужен **coherent release3 images**
по regular_release/08_december_2026.md после review/gates/commit/push/CI тимлида.
Сохранить UDS и aware ARP04 rollback reference; новую0040/activation повторно
автоматически не запускать. На VM по последнему акту пока sources0/periods0;
это не повторный live-срез этой сессии. Сквозная production issue приёмка требует
явно согласованных source capacities/UTC окна/target policy/credit. Самостоятельно
эти значения не назначались. PGV13/14 certification/VM UI приёмка не заявляются.
Финальные результаты гейтов и целостности поставки дописываются ниже.

ARP-05 — финальная локальная проверка и поставка:

- Строгий scripts/admin_resources/verify_postgres.py:72 tests PASS,0 skips
  (66 прежних +6 ARP05). Реальный PostgreSQL16.2, loopback TCP; production DB
  не использовалась. No-write/RO/RR/concurrent snapshot, exact membership404,
  named admin/owner/Origin/CSRF, expired trial→prepare→preview→issue→fresh login→
  real upload,100-source truncation+exact UUID и129+ budgets→exact409 проверены.
- Итоговые local_gates: pgv-png-overflow, admin-resources, auth01, auth06, rules
  PASS. Admin-resources61 Python +62 Jest; старые suites/guards сохранены.
- AUTH00 полный gate PASS92.4s:69 unit, inventory --check и pre/post INDEX
  parity613 discovery surfaces. Использован отдельный GIT_INDEX_FILE; основной
  Git index/HEAD/refs не менялись. Actual ASGI293 = inventory293, bindings297,
  entries687, added/missing=[] относительно новой карты. Независимое сравнение
  всех прежних inventory entries с базой: значения побайтно/по JSON неизменны,
  единственная новая entry — access-context READ.
- Полный итоговый Jest:321 passed suites,1 прежняя skipped suite;3676 passed
  tests,2 прежних skipped,0 failures. Scoped прогоны пересекаются и не суммируются.
- Node22.23.5: renderer build, обе typecheck и обе Next production builds PASS.
  Последние обе web-сборки выполнены после окончательной UI-интеграции.
- AUTH01 минимальное окружение:26 unit, generate/check и Windows CP1251/CP1252
  locale controls PASS. Нативный Windows/CI16/18 прогон выполняет тимлид после
  commit/push; локальный Linux не выдаётся за этот результат.
- git diff --check, Python parse и bash -n всех блоков VM-инструкции PASS.
  Code/source fence, точный manifest, ZIP members/CRC/byte parity проверяются
  упаковщиком scripts/arp05/pack_zip.py. Промежуточные RED/неуспехи сохранены
  отдельно; финальные native/gates/auth00/builds-delivery/jest-delivery — GREEN.

Пакет: download/cisstat-arp05-62f0569.zip, task-only paths по
scripts/arp05/files.txt, полный журнал без потери истории. Применение локально:
распаковать в корень, явный git add --pathspec-from-file=scripts/arp05/files.txt,
проверить gates, затем review/commit/push/CI тимлида. Коммитов/push из сессии нет.
На VM ещё требуется штатный coherent rollout и согласованная UI-приёмка;
инструкция docs/arp05/vm.md с командами build/apply/live и ссылкой на полный
порядок capture/IPC/A-B/candidate/recreate/preflight/drain/stop. Старые release
bundles/aware baseline/volumes/8 uncertain сохраняются. Операторские capacities
и реальные административные периоды этой поставкой не создавались.

Контроль применения: чистый git archive базы62f0569 + фактический ZIP →
AUTH00 inventory --check, actual ASGI check_routes и минимальный AUTH01 generated
parity PASS (293API/297bindings/687entries). Все code/source fence bytes совпали
с поставкой. Последующая дельта финального пакета — только эта запись, metadata
и packaging evidence; runtime-код и карта неизменны.

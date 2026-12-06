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

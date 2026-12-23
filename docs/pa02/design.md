# PA-02 — API и маршруты, 23.12.2026

База f3ef8169d5f9947166967cca8c9a841f78f84a39 (PA-01 уже в базе), spec_personal_account.md
§12–§14 строка PA-02. Зависимости PA-00/PA-01 выполнены (f3ef816).

## 1. Границы поставки

Реализуется HTTP-слой пользовательского чтения: два новых GET-маршрута
`/v1/personal-account/overview` и `/v1/personal-account/runs`, first-party
proxy-регистрация, карты AUTH-00/AUTH-01 и generated TS. Маршруты —
«пользовательские service READ-операции с явной policy» (§12.1), отдельный
namespace не конфликтует с `/v1/accounts/{account_id}`; `account_id` берётся
только из серверной сессии.

**Не делается** (проверяемо): UI (PA-03+), ADMIN-маршруты, DDL/миграции,
изменения существующих endpoints и их DTO, coordinator-запись, публичный
programmatic API по ключу (§12.1: маршруты не расходуют месячную API-квоту),
новые login/select/restore/grant/billing endpoints (§12.4). Поведенческих
изменений существующих поверхностей нет: дельта — ровно два новых GET.

## 2. Точки изменения

| Участок | Действие |
| --- | --- |
| `apps/api/routers/personal_account.py` | NEW: router `SafeAuthRoute`, 2 GET, response_model из PA-01 wire-моделей; service-доступ по образцу accounts/billing (app.state override → конструктор) |
| `apps/api/main.py` | ADD include_router с prefix `/v1/personal-account` **в самый конец модуля** (после последней функции): ни одна evidence-строка существующих entries не сдвигается (`line_shifts=[]`) |
| `apps/api/access_registry.v1.json` | ADD operation `account.personal.read` (service/platform, authority external — семейство `account.team`) и 2 bindings, `programmatic_api=false` |
| `docs/auth00/policy_review.json` | ADD policy `account.personal.read` + 2 reviewed bindings + reviewed_sources новых/изменённых файлов |
| `docs/auth00/inventory.json/.md` | Регенерация `inventory.py --write`: api 293→295, entries 687→689, discovery surfaces 613→615 |
| `packages/ui/server/proxy-routes.generated.json` | Регенерация `generate_proxy_routes.py --write`: allowlist 293→295 |
| `apps/api/access_registry.py` | ADD PA-01 wire-модели (`PersonalAccountOverview`, `PersonalAccountRuns`) в `contract_openapi()` — DTO parity AUTH-01 (§13 «routes/operations/DTO») |
| `docs/auth01/openapi.json`, `packages/ui/lib/access-contract.generated.ts` | Регенерация `generate.py --write` (DTO-типы PA + OperationId) |
| `tests/unit/test_auth19_pa02_http.py` | NEW: HTTP-контракты без БД (поверхность, wiring, uniform 404/401/403, cookie-указатель без provisioning) |
| `tests/integration/test_pa02_http.py` | NEW: native PostgreSQL + TestClient: сквозные сценарии §12.3 |
| `scripts/pa02/verify_postgres.py`, `run_local_postgres.py`, `files.txt`, `protocols/` | NEW: strict runner по паттерну PA-01 |
| `scripts/auth19/verify_postgres.py` | ADD вызов PA-02 runner после PA-01 |
| `tests/unit/test_auth19_pa00_baseline.py` | Оркестрация расширяется до PA-00+PA-01+PA-02 required suites |
| `scripts/local_gates.py/.md` | Описания auth19/auth19-postgres + раздел PA-02 |
| `docs/pa02/delivery.md`, `route-review.json`, `PA-02-MANIFEST.json` | Поставка, фактическая дельта роутов, манифест |

## 3. Контракт маршрутов

### 3.1. GET `/v1/personal-account/overview`

Тело — `personal_account.overview/1` (PA-01 `contracts.py`), `response_model`
переиспользует ту же wire-модель: единственная истина DTO, без HTTP-дублей.
Параметров нет. Источник токена — только `__Host-cisstat_auth` (`auth_cookie`),
origin — `trusted_origin` через общий `_entry/_session/_origin`-паттерн
(семейство accounts).

### 3.2. GET `/v1/personal-account/runs`

Query-параметры `status`, `cursor`, `limit` — **без FastAPI-ограничений**:
валидация целиком в сервисе PA-01 (`page_limit` 1..50/default 20,
`RUN_STATUSES`, `decode_cursor` ≤512), отказ — uniform `404 invalid_request`
через `AuthHTTPException`; конверт ошибки единый `SafeAuthRoute`
(`{detail:{code,message,request_id}}`). Это сохраняет контракты PA-01
(«limit=51 → 404») и исключает расщепление 422/404. Пагинация keyset
на стороне хранилища (`list_runs_scoped`, limit+1 probe) — список не
неограничен ни при каком `limit`.

`current_session_id` — сырое чтение cookie `cisstat_session_id` **без**
`session_pointer`/`get_or_create` (провижининг сессии на GET запрещён §12.3);
отсутствие cookie — честный `notice` («history_not_included»,
«session_pointer_unknown»), не ошибка. Cookie-строка используется только как
фильтр внутри account/tenant-scoped запроса — чужое значение данных не
расширяет.

### 3.3. Service-wiring и no-store

`service(request)`: override `app.state.personal_account_read_service` →
`PersonalAccountReadService(app.state.auth_access_store, run_store=
get_research_run_store())` (паттерн billing/accounts). `get_research_run_store()`
— тот же singleton, что прогревается в lifespan; factory не переинициализирует.
`SafeAuthRoute` ставит `cache-control: private, no-store`, `pragma: no-cache`,
`x-content-type-options: nosniff` на каждый ответ маршрута (no-store §12.3 —
свойство всего семейства, проверяется тестом). CSRF на GET не требуется;
API-ключ/authorization отвергаются `_entry` (no API-key bypass), сессия
обязательна (`_session` → `auth_session`), origin/fetch-site политика как у
всех user-read маршрутов семейства.

## 4. AUTH-00/AUTH-01 карты

Регистрация ровно reviewed: 2 bindings в policy_review (policy
`account.personal.read`, effects `["read"]`), 2 bindings в
access_registry.v1.json (`account.personal.read`, programmatic_api=false —
§12.1 «не публичный programmatic API»). Точная дельта подтверждается actual
route check (§13: «окончательную дельту подтвердить actual route check, а не
правкой счётчика»), фиксируется в `docs/pa02/route-review.json`:
добавлены ровно 2 id, `line_shifts=[]` (include добавлен в самый конец модуля main.py),
операции/guards существующих entries семантически не изменены. AUTH-01:
`validate_inventory` требует паритет bindings; generated TS регенерируется.
Арбитраж счётчиков: api 295, bindings 299 (295 api + 4 task_alias), entries 689.

## 5. Риски и защита

| Риск | Защита |
| --- | --- |
| Сдвиг evidence.line существующих entries при правке main.py | include_router только в самый конец модуля; route-review.json фиксирует `line_shifts=[]`; AUTH-00 --check |
| Расщепление отказов 422 (FastAPI) vs 404 (PA-01) | query-параметры без FastAPI-ограничений, валидация только в сервисе; тесты на 404 для limit=0/51/"abc", status=..., курсора |
| Провижининг научной сессии при GET | сырое чтение cookie; тест-отрицание: фабрика session store не вызывается, `research_sessions` не пишется |
| Утечка при ответе | response_model = PA-01 wire (extra=forbid, safe labels); тесты «нет cookie/token/family secret», MEMBER-privacy паритет PA-01 |
| API-ключ bypass | `_entry`-отрицание `x-api-key`/`authorization` → 401; тест |
| Denial после конструирования стора (hotfix 23.12.2026) | `entry(request)` вычисляется до `service(request)` на обоих GET: 401/403 entry-отказ отрабатывает до любых конструкторов/lookup; regression-lock unit-тест (patch `PostgresAccessStore.from_env` → AssertionError, ожидается 401) — на хосте без `DATABASE_URL` store-first порядок давал бы 503 вместо 401 |
| Неограниченный список | серверный cap 1..50, keyset limit+1; тесты 20/50/51 |
| Ослабление AUTH-00/06 | дельта ровно +2 GET; inventory/proxy/auth01 --check в гейтах; ARP08 wire (только admin paths) неизменен |
| Дубли DTO/расхождение контрактов | единственный источник — PA-01 contracts; HTTP не объявляет новых pydantic-моделей; AUTH-01 generate --check |
| Сломать PA-00/01 корпуса | оркестрационный контракт расширяется; полная цепочка auth19-postgres обязательна (AUTH19/ARP06 + PA-00 + PA-01 + PA-02) |

## 6. TDD

RED: unit-контракты на отсутствующем модуле роутера → `scripts/pa02/protocols/`.
GREEN: реализация; интеграция на disposable PostgreSQL (pgserver loopback):
200-сценарии overview/runs через TestClient, uniform отказы, no-touch
(строка auth_sessions байт-в-байт), отсутствие side effects/DDL, cookie-указатель
current-session-only, MEMBER privacy по HTTP, no-store заголовки. Strict
runner `scripts/pa02/verify_postgres.py` (missing DSN/skips/drift — не PASS)
в обязательной цепочке auth19-postgres.

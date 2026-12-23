# PA-02 — поставка и VM, 23.12.2026

База ZIP: f3ef8169d5f9947166967cca8c9a841f78f84a39.
Состав: два GET-маршрута `/v1/personal-account/{overview,runs}` (HTTP-слой
PA-01 сервисного слоя), first-party proxy allowlist, карты AUTH-00/AUTH-01,
generated TS, unit/native тесты, strict runner, docs, worklog. Дельта роутов —
ровно два новых GET (см. `docs/pa02/route-review.json`: фактический actual
route check до/после, `line_shifts=[]`); существующие endpoints, ADMIN-маршруты
и их DTO поведенчески не менялись. Новых DDL/ENV нет.

## Локальная машина

Распаковать в чистую копию указанной базы и проверить task manifest
`scripts/pa02/files.txt`. После review явно проиндексировать всю дельту:

```powershell
git add --pathspec-from-file=scripts/pa02/files.txt
python scripts/local_gates.py --skip-install
```

Существующий `auth19` (Linux/Windows) подхватывает
`test_auth19_pa02_http.py` (unit-контракты HTTP-поверхности/карт) и обновлённую
оркестрацию `test_auth19_pa00_baseline.py` (теперь PA-00+PA-01+PA-02 required
suites). Гейты `auth00`/`auth01`/`auth06` проверяют паритет inventory/registry/
generated TS/proxy allowlist (295 api / 299 bindings / 689 entries). Существующий
`auth19-postgres` и CI PostgreSQL16/18 прогоняют прежний корпус AUTH19/ARP06
(62 PASS), затем strict PA-00 (14 PASS), PA-01 (16 PASS) и PA-02; skips/failures/
collection drift — FAIL. Workflow/dependency pins не изменены.

С disposable DSN:

```powershell
python scripts/local_gates.py --only auth19-postgres --skip-install
```

Либо безопасный локальный loopback cluster (development pgserver):

```powershell
python scripts/pa02/run_local_postgres.py --suite pa02
python scripts/pa02/run_local_postgres.py --suite auth19   # полная цепочка
```

Отдельный PA-02 JSON: `python scripts/pa02/run_local_postgres.py --suite pa02
--out pa02-native.json` (**новый**, ещё не существующий файл). Fresh cluster
после тестов останавливается и удаляется. Production DSN wrapper не принимает;
данные/ключи VM ему не передаются. Никаких test-выдач на production.

## Состав и смысл

- `apps/api/routers/personal_account.py`: NEW router `SafeAuthRoute` —
  GET `/overview` (response_model `PersonalAccountOverview`) и GET `/runs`
  (status/cursor/limit **без** FastAPI-ограничений: uniform 404
  `invalid_request` из сервиса PA-01, никогда 422-расщепление). service() —
  паттерн accounts/billing: override `app.state.personal_account_read_service` →
  `PersonalAccountReadService(auth_access_store, run_store=get_research_run_store())`.
  Указатель научной сессии — сырое чтение cookie `cisstat_session_id`
  (`SESSION_COOKIE_NAME`), без `session_pointer`/`get_or_create` (GET не
  провиженит сессию; отсутствие cookie — честный `notice` PA-01).
- `apps/api/main.py`: include_router prefix `/v1/personal-account` добавлен
  **в самый конец модуля** — ни одна evidence-строка существующих entries
  AUTH-00 не сдвинулась.
- `apps/api/access_registry.v1.json`: operation `account.personal.read`
  (service/platform, authority external — семейство `account.team`) + ровно
  2 bindings `programmatic_api=false` (§12.1 «не публичный programmatic API»).
- `apps/api/access_registry.py`: PA-01 wire-модели
  (`PersonalAccountOverview`, `PersonalAccountRuns`) добавлены в
  `contract_openapi()` — DTO parity AUTH-01 (§13 «routes/operations/DTO»).
- `docs/auth01/openapi.json`, `packages/ui/lib/access-contract.generated.ts`:
  регенерированы `scripts/auth01/generate.py --write` (DTO-типы PA,
  OperationId, ACCESS_REGISTRY).
- `docs/auth00/policy_review.json`: policy `account.personal.read`
  (observed/target/follow_up AUTH-CERT/threats T01,T02,T06,T11), 2 reviewed
  bindings (effects `["read"]`), reviewed_sources новой дельты.
- `docs/auth00/inventory.json/.md`: регенерированы `inventory.py --write`
  (api 295, entries 689, discovery surfaces 615).
- `packages/ui/server/proxy-routes.generated.json`: регенерирован
  `generate_proxy_routes.py --write` (allowlist 295) — first-party proxy
  регистрация §12.3 без правок самого прокси.
- `tests/unit/test_auth19_pa02_http.py`: unit-контракты без БД — поверхность
  (ровно 2 GET, response_model = PA-01 wire, SafeAuthRoute, отсутствие
  FastAPI-ограничений), wiring (override/дефолт, run-store factory), no
  API-key bypass до любого lookup, отрицание session_pointer/get_or_create в
  исходнике, карты AUTH-00/01/proxy/TS, runner-контракты strict runner'а.
- `tests/integration/test_pa02_http.py`: native PostgreSQL + TestClient —
  HTTP-паритет wire с сервисом, uniform 401/403/404, ограниченная пагинация
  20/50/51, account/tenant scoping (чужой run невидим), MEMBER-privacy по HTTP,
  cookie-указатель current-session-only (demo) и availability (paid), отсутствие
  side effects/no-touch (снимки auth_sessions и pg_class до/после), no-store
  на каждом ответе, дефолтный wiring через run-store factory.
- `scripts/pa02/verify_postgres.py`: strict обязательный runner (классы
  Pa02HttpTests/Pa02DemoHttpTests, missing DSN/skips/drift — не PASS);
  `scripts/pa02/run_local_postgres.py`: fresh-cluster helper;
  `scripts/auth19/verify_postgres.py`: PA-02 в прежней обязательной цепочке.
- `scripts/local_gates.py/.md`, `tests/unit/test_auth19_pa00_baseline.py`
  (оркестрация PA-00+PA-01+PA-02), `docs/pa02/design.md`,
  `docs/pa02/route-review.json`, `worklog/worklog16.md`.

## Hotfix — красные гейты на VM (23.12.2026)

Прогон `scripts/local_gates.py` на VM выявил три красных гейта: `pgv-png-overflow`,
`admin-resources`, `auth19`. Root causes и исправления:

1. **Route-гейты.** `pgv_png_overflow/check_routes.py` и
   `admin_resources/check_routes.py` пиннят разрешённые добавки к AUTH-00
   inventory относительно старых баз; 2 маршрута PA-02 в списки внесены явно
   (свойство гейтов сохранено: любая иная незапланированная добавка красит гейт).
2. **Порядок denial.** В обработчиках GET `service(request)` вычислялся до
   `entry(request)`; на хосте без `DATABASE_URL` конструктор
   `PostgresAccessStore.from_env()` бросал `AuthStoreUnavailable` →
   SafeAuthRoute отвечал 503 `auth_authority_unavailable` на запрос с
   API-ключом вместо 401 `invalid_credential`. Порядок изменён на entry-first
   на обоих GET (denial до конструирования любых сторов); regression-lock
   unit-тест: patch `from_env` → AssertionError, ожидается 401. В песочнице
   дефект маскировался заданным `DATABASE_URL` — тесты стали герметичными
   к этому окружению.

Инкрементальная дельта AUTH-00: 1 entry — `evidence[0].line` `/runs` 49→54
(сдвиг тела роутера, декораторы сохранены); set entries/counts канонически
неизменны (api 295, entries 689); ARP-08 `inventory_entries_sha256` обновлён
документированным review (`verify --check` PASS). Отпечатки обновлены ровно
для 4 отредактированных источников (router, 2 гейта, unit-тест).

Подтверждение (протокол `scripts/pa02/protocols/hotfix-evidence.txt`):
auth19 unit 81 PASS в обоих окружениях (без `DATABASE_URL` — VM-подобный
чистый venv, и с ним); нативная цепочка `--suite auth19` exit 0
(AUTH19/ARP06 62 + PA-00 14 + PA-01 16 + PA-02 11, без skips); оба
route-гейта, auth00/auth01/auth06/arp08 `--check` — PASS.

Состав поставки расширен на 3 файла: `scripts/pgv_png_overflow/check_routes.py`,
`scripts/admin_resources/check_routes.py`,
`scripts/pa02/protocols/hotfix-evidence.txt` (см. `scripts/pa02/files.txt`).
ZIP hotfix: `cisstat-pa02-hf1-f3ef816.zip` — полный overlay поверх той же базы
f3ef816, применяется вместо первичного `cisstat-pa02-f3ef816.zip`.

Commit/push выполняет тимлид после review и полного local_gates. Дождаться
всех обязательных CI нового SHA. PA-02 не делает PA-03/04/05: UI shell,
MULTI/demo projection, список и возобновление — следующие поставки.

## Hotfix 2 — повторный красный прогон: неверные шаги верификации (23.12.2026)

Повторный прогон `local_gates.py` на VM после hotfix 1: красные
`pgv-png-overflow` (4.6 c) и `admin-resources` (25.9 c), но уже на ДРУГИХ
шагах. Причина процесса: `run_gate` останавливает гейт на первом упавшем
шаге и в сводке печатает только его команду — в hotfix 1 верифицировались
краевые скрипты `check_routes.py`, а реально красными были: шаг 1
(unittest) гейта `pgv-png-overflow` и шаг 5 (`scripts/arp04/check_routes.py`)
гейта `admin-resources`; шаг 6 (`scripts/arp05/check_routes.py`) на VM не
выполнялся ни в одном прогоне. Урок: верифицировать каждый шаг гейта
отдельно, а не только скрипт из сообщения падения.

Root causes и исправления (reviewed-множество маршрутов не расширялось —
те же 2 GET PA-02 из route review):

1. **arp04/arp05.** Оба скрипта пиннят полную дельту AUTH-00 inventory от
   своих старых баз (241087c / 62f0569) и знали только про ARP-добавки;
   2 маршрута PA-02 внесены в их reviewed-множества явно
   (`PA02_READ`). Semantic-пины не тронуты: arp04 по-прежнему требует
   ровно lifecycle resource/admission, arp05 — отсутствие любой
   реклассификации.
2. **Синтетические fixture-тесты.** `test_pgv_overflow_route_delta.py`
   (fixture `documents()`, 5→7 добавок) и `test_arp05_profile.py`
   (ExactRouteDelta, expected `added = sorted([ADDED, *PA02_READ])`)
   синхронизированы с reviewed-множеством; негативные ветки
   (unknown/missing/removed/changed) сохранены и по-прежнему красят.

Инвентарь: entries канонически не менялись (api 295, entries 689) —
ARP-08 пин не трогаем (`inventory_entries_sha256` считается по entries);
`inventory.py --write` обновил отпечатки ровно 4 отредактированных
источников, `--check` PASS.

Подтверждение (протокол `scripts/pa02/protocols/hotfix02-evidence.txt`),
каждый шаг гейтов отдельно: pgv-png-overflow — unittest 16 PASS,
check_routes PASS (7 reviewed); admin-resources — unittest 11 модулей
71 PASS, admin_resources/check_routes PASS (12), arp01 --check PASS,
arp04 PASS (4), arp05 PASS (3), arp08 verify --check PASS (689,
vm_accepted=false); auth19 unit 81 PASS. Jest-шаги обоих гейтов в
песочнице не воспроизводимы (нет npm ci runtime); на VM они проходили в
обоих прогонах (гейт падал на другом шаге), изменений UI/generated TS
hotfix 2 не содержит.

Состав поставки расширен на 5 файлов (итого 38, `scripts/pa02/files.txt`):
`scripts/arp04/check_routes.py`, `scripts/arp05/check_routes.py`,
`tests/unit/test_pgv_overflow_route_delta.py`,
`tests/unit/test_arp05_profile.py`,
`scripts/pa02/protocols/hotfix02-evidence.txt`. ZIP hotfix 2:
`cisstat-pa02-hf2-f3ef816.zip` — полный overlay поверх той же базы
f3ef816, применяется вместо `cisstat-pa02-hf1-f3ef816.zip`.

## VM

Runtime-модули API изменены (новый router-модуль), поэтому после зелёного CI
применяется штатный coherent-релиз API/web/renderer по
`regular_release/08_december_2026.md` с сохранением baseline, IPC и holds
(web-слоя поставка не касается; образ renderer не меняется — coherent-релиз
выполняется по регламенту из одного clean committed tree).

Синхронизация checkout VM до утверждённого SHA (после commit тимлидом;
подставить полный согласованный **новый** SHA, placeholder не проходит
проверку; секреты не читаются):

```bash
cd /opt/cisstat/CISStat-TS-Analysis &&
export PA02_APPROVED_SHA='REPLACE_WITH_APPROVED_FULL_40_CHAR_SHA' &&
[[ "$PA02_APPROVED_SHA" =~ ^[0-9a-f]{40}$ ]] &&
test -z "$(git status --porcelain --untracked-files=normal)" &&
git pull --ff-only &&
test "$(git rev-parse HEAD)" = "$PA02_APPROVED_SHA" &&
python3 scripts/auth00/check_committed.py --target head
```

При dirty tree, другом SHA или неуспешном AUTH00 остановиться. Не выполнять
reset/clean для скрытия расхождения. Тестовые PostgreSQL/fixtures/claim на VM
не запускать; ресурсы, grants, uncertain/holds и документы не изменять.

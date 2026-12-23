# PA-01 — контракты пользовательского чтения, 23.12.2026

База 89006f60c3ec0f7cd5c0c4ae29673b180e70cf89, spec_personal_account.md §12–§14
строка PA-01. Зависимость PA-00 выполнена (baseline 89006f60).

## 1. Границы поставки

Реализуется сервисный слой «контракты пользовательского чтения»: DTO
`personal_account.overview/1` и `personal_account.runs/1`, семантика чисел,
каталог причин, privacy OWNER/MEMBER, no-touch readers и ограниченный
account-scoped store query.

**Не делается** (проверяемо): HTTP routes (PA-02), UI (PA-03+), DDL/миграции,
изменения существующих endpoints, touch сессии, coordinator-запись counters,
новый ledger/provisioning. Карта маршрутов не меняется: PA-01 не добавляет ни
одного `@router` — счётчики AUTH-00 обязаны остаться 293 API / 687 entries.

## 2. Точки изменения

| Участок | Действие |
| --- | --- |
| `apps/api/personal_account/contracts.py` | NEW: версии схем, MetricValue/state, reason catalog, точность micro-CU (десятичные строки), privacy-проекции, cursor-кодирование |
| `apps/api/personal_account/readers.py` | NEW: `PersonalAccountReadService.overview/runs`; авторизация `verify(touch=False)` → `store.read_snapshot()` (READ ONLY REPEATABLE READ) |
| `apps/api/research_runs.py` | ADD `list_runs_scoped()` в контракт + Memory + Postgres: фильтр owner_account_id/tenant_id и keyset `(last_active_at DESC, run_id DESC)` на стороне хранилища, LIMIT ≤ 51 (страница+1) |
| `tests/unit/test_auth19_pa01_contracts.py` | NEW: unit-контракты без БД (имя под существующий гейт `test_auth19*.py`) |
| `tests/integration/test_pa01_readers.py` | NEW: native PostgreSQL RED→GREEN на disposable DSN |
| `scripts/pa01/verify_postgres.py` | NEW: strict обязательный runner (отсутствие DSN/skips — не PASS) |
| `scripts/auth19/verify_postgres.py` | ADD вызов PA-01 runner после PA-00 (прежний паттерн) |
| `scripts/local_gates.py/.md` | описания гейтов auth19/auth19-postgres + раздел PA-01 |
| `docs/auth00/policy_review.json`, `inventory.json/md` | reviewed fingerprints новых/изменённых sources; **entries/policies/routes прежние** |

## 3. Контракт overview (`personal_account.overview/1`)

Разделы: `context`, `access_origin`, `state`, `session`, `capabilities`,
`resources`, `diagnostics`. Числа — `MetricValue{state,value,reason}`;
state ∈ {finite, unlimited, not_applicable, not_configured, unavailable} (§6.3).
CU — целые micro-CU, в DTO всегда десятичные строки (JS safe integer не
гарантирован); арифметика на int, never float.

Источники чисел — только существующие read-примитивы: `auth_wallet_lots`
(сумма lots, та же математика, что wallet_view), `auth_resource_budgets`
(metric/period, spent/reserved), `auth_demo_http_usage`, `caps` из
`account_capabilities` + demo-ceiling `restrict_capabilities` (тот же вызов,
что RequestContext), `auth_memberships`/`auth_accounts.seats` для мест.
Чего нет в источниках — honest `not_configured`/`unknown`/`unavailable` с
reason; ничего не вычисляется по аналогии (AC-13, §16 «фиктивный безлимит»).

## 4. Контракт runs (`personal_account.runs/1`)

- Фильтр `owner_account_id = сессии account AND tenant_id = сессии tenant`
  внутри SQL (Memory — внутри store), запрещён общий `list_runs()` (§11.1).
- Пагинация keyset, страница 20, максимум 50 (§11.1), порядок
  `(last_active_at DESC, run_id DESC)`; курсор — opaque base64 JSON с
  account/tenant/фильтром; подмена/несовпадение → 404 `invalid_request`
  (чужих подтверждений существования нет, AC-23).
- `history_mode`: `saved_history`/`current_session_only` из effective
  `can_save_history` (demo-ceiling), не из UI.
- Availability действий `{action,state: allowed|blocked|unknown,reasons[]}`:
  derivable факты (completed→restore blocked, demo→межсессионный restore
  blocked) — вычисляются; сессия-указатель/файловый исходник — honest
  `unknown` (PA-05), фиктивного сертификата запуска нет (§11.3, §12.3).
- В строке нет owner email, исходных файлов, payload, events.

## 5. No-touch и read isolation (AC-19, PERSON-02)

Порядок §12.3: сначала авторизация `self._load(c, digest, touch=False,
lock=False)` + origin check (все identity/credential/epoch/membership/account/
demo-grant/MFA проверки сохранены; строка сессии не меняется), затем весь
проекционный read в одном `store.read_snapshot()` (READ ONLY REPEATABLE READ,
серверное время). Никаких FOR UPDATE/UPDATE/INSERT: counters не создаются
(чтение отсутствующей строки бюджета = честное состояние, не вызов
coordinator). Миграции reader не выполняет: store прогрет вызывающей стороной,
в тестах прогрев явным get_run до snapshot-фазы.

## 6. Privacy OWNER/MEMBER (AC-09, §6.3)

MEMBER: totals без per-source buckets, без lot/order/sponsor IDs, без цен;
bottleneck общего уровня — единственная причина `limited_by_shared_resource`
с безопасной подписью. OWNER: добавляются per-source labels закрытого набора
SAFE_SOURCE_LABELS. Оба видят общую историю Account (§11.1), privacy касается
только ресурсов/финансов.

## 7. Риски и защита

| Риск | Защита |
| --- | --- |
| Скрытый touch/keep-alive | тест «строка auth_sessions байт-в-байт прежняя» + PERSON-02 паритет на idle deadline |
| Утечка чужих runs | SQL-фильтр + тест «аккаунт B невидим», подменённый cursor → 404 |
| Потеря точности CU | только int/decimal-string; тест 9.5e15 micro-CU (>2^53) и 0.000001 CU |
| Дублирование coordinator-математики | считывание существующих таблиц, формулы только проекционные; side-effect тест (строки/схема прежние) |
| Ослабление AUTH-00 | ноль новых роутов; inventory --check; route delta empty в протоколе |
| Сломать PA-00 baseline | исследование не трогает demo/passwordless policy; полный PA-00 native корпус обязателен в runner |

## 8. TDD

RED: unit-контракты на отсутствующем модуле → протокол red-contracts.txt.
GREEN: реализация. Интеграция (disposable PostgreSQL, pgserver loopback):
свои/чужие аккаунты, точность, no-touch, пагинация 20/50, privacy, отсутствие
side effects. Всё наблюдение — в scripts/pa01/protocols/.

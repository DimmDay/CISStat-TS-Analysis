# PA-01 — поставка и VM, 23.12.2026

База ZIP: 89006f60c3ec0f7cd5c0c4ae29673b180e70cf89.
Состав: сервисный слой контрактов пользовательского чтения, additive store
query, тесты RED→GREEN, strict runner, docs, worklog. Новых HTTP routes нет;
карта routes/policies/entries AUTH-00 равна базе — обновлены только reviewed
fingerprints новых/изменённых sources. Существующие endpoints поведенчески не
менялись.

## Локальная машина

Распаковать в чистую копию указанной базы и проверить task manifest
`scripts/pa01/files.txt`. После review явно проиндексировать всю дельту:

```powershell
git add --pathspec-from-file=scripts/pa01/files.txt
python scripts/local_gates.py --skip-install
```

Существующий `auth19` (Linux/Windows) подхватывает
`test_auth19_pa01_contracts.py` и обновлённый оркестрационный контракт PA-00
(`test_auth19_pa00_baseline.py`, теперь PA-00+PA-01 required suites).
Существующий `auth19-postgres` и CI PostgreSQL16/18 прогоняют прежний корпус
AUTH19/ARP06 (62 PASS), затем strict PA-00 (14 PASS) и strict PA-01 (16 PASS);
skips/failures/collection drift — FAIL. Workflow/dependency pins не изменены.

С disposable DSN:

```powershell
python scripts/local_gates.py --only auth19-postgres --skip-install
```

Либо безопасный локальный loopback cluster (development pgserver):

```powershell
python scripts/pa01/run_local_postgres.py --suite pa01
python scripts/pa01/run_local_postgres.py --suite auth19   # полная цепочка
```

Отдельный PA-01 JSON: `python scripts/pa01/run_local_postgres.py --suite pa01
--out pa01-native.json` (**новый**, ещё не существующий файл). Fresh cluster
после тестов останавливается и удаляется. Production DSN wrapper не принимает;
данные/ключи VM ему не передаются. Никаких test-выдач на production.

## Состав и смысл

- `apps/api/personal_account/contracts.py`: версии `personal_account.overview/1`
  и `personal_account.runs/1`; закрытый каталог причин (20 кодов); состояния
  чисел finite/unlimited/not_applicable/not_configured/unavailable; micro-CU
  только целыми int, в DTO десятичные строки (`decimal_string`/`cu_display`,
  1 CU = 1 000 000 micro-CU, 6 знаков без округления остатка в ноль); safe
  source labels (allowlist §6.3 + план из ACCOUNT_PLANS); privacy-проекции;
  keyset-cursor `pa01.cursor/1`, связанный с Account/tenant/фильтром; wire-модели
  extra=forbid.
- `apps/api/personal_account/readers.py`: `PersonalAccountReadService` —
  авторизация `_load(touch=False, lock=False)` + origin check (все проверки
  identity/credential/epoch/membership/account/demo-grant/MFA сохранены),
  затем один `store.read_snapshot()` (READ ONLY REPEATABLE READ, серверное
  время). overview: контекст, access_origin (campaign_demo / access_period /
  personal_trial / standard), state/can_operate, session clocks (timing_kind
  personal/demo, без token/family/cookie), capabilities (тот же вызов
  restrict_capabilities, что RequestContext), ресурсы (CU wallet+scopes
  минимум, analyses counter/chain, concurrency, dataset rows, file bytes
  4 MiB client_channel / demo server, API month, demo requests, seats),
  diagnostics-allowlist. runs: history_mode из can_save_history, honest
  availability (allowed/blocked/unknown + причины), bounded paging 20/50.
- `apps/api/research_runs.py`: ADD `list_runs_scoped` в контракт + Memory +
  Postgres — фильтр owner_account_id/tenant_id внутри запроса, keyset
  (last_active_at DESC, run_id DESC), limit+1 probe, чтение без DDL/записи.
  Общий `list_runs()` кабинетом не используется.
- `tests/unit/test_auth19_pa01_contracts.py`: 35 unit-контрактов (wire,
  точность за 2^53, каталог причин, privacy, курсор/подмена, page 20/50,
  runner-контракты, unit-guard «без HTTP-поверхности»).
- `tests/integration/test_pa01_readers.py`: 16 native случаев на настоящих
  AUTH-фикстурах (свои/чужие Accounts, MEMBER privacy, no-touch до idle
  deadline, точность 9.5e15 micro-CU, keyset 20/50, подмена курсора 404,
  current-session-only для demo, отсутствие side effects/DDL).
- `scripts/pa01/verify_postgres.py`: strict обязательный runner;
  `scripts/pa01/run_local_postgres.py`: optional fresh-cluster helper;
  `scripts/auth19/verify_postgres.py`: PA-01 в прежней обязательной цепочке.
- `scripts/local_gates.py/.md`, docs/auth00 reviewed fingerprints,
  `worklog/worklog16.md`, `docs/pa01/design.md`.
- `tests/unit/test_auth19_pa00_baseline.py`: оркестрационный контракт
  расширен до PA-00+PA-01 required suites (рецензируемое изменение PA-01).

Commit/push выполняет тимлид после review и полного local_gates. Дождаться
всех обязательных CI нового SHA. PA-01 не делает PA-02/03: HTTP routes,
first-party proxy, generated TS, UI shell — следующие поставки.

## VM

Вызываемых поведенческих изменений существующих endpoints нет, но runtime-
модули API изменены (новый пакет + additive метод store), поэтому после
зелёного CI применяется штатный coherent-релиз API/web/renderer по
`regular_release/08_december_2026.md` с сохранением baseline, IPC и holds.

Синхронизация checkout VM до утверждённого SHA (после commit тимлидом;
подставить полный согласованный **новый** SHA, placeholder не проходит
проверку; секреты не читаются):

```bash
cd /opt/cisstat/CISStat-TS-Analysis &&
export PA01_APPROVED_SHA='REPLACE_WITH_APPROVED_FULL_40_CHAR_SHA' &&
[[ "$PA01_APPROVED_SHA" =~ ^[0-9a-f]{40}$ ]] &&
test -z "$(git status --porcelain --untracked-files=normal)" &&
git pull --ff-only &&
test "$(git rev-parse HEAD)" = "$PA01_APPROVED_SHA" &&
python3 scripts/auth00/check_committed.py --target head
```

При dirty tree, другом SHA или неуспешном AUTH00 остановиться. Не выполнять
reset/clean для скрытия расхождения. Тестовые PostgreSQL/fixtures/claim на VM
не запускать; ресурсы, grants, uncertain/holds и документы не изменять.

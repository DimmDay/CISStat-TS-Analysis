# PA-00 — поставка и VM, 22.12.2026

База ZIP: aeff3749815b2b48a6f998d4ed25180068645f7e.
Только тесты/fixtures, verification tooling, существующий test runner, описания
гейтов, AUTH00 reviewed fingerprints и worklog. Runtime/API/UI/SQL/ENV прежние.

## Локальная машина

Распаковать в чистую копию указанной базы и проверить task manifest
`scripts/pa00/files.txt`. После review явно проиндексировать всю дельту:

```powershell
git add --pathspec-from-file=scripts/pa00/files.txt
python scripts/local_gates.py --skip-install
```

Существующий auth19 подхватывает новые contracts Linux/Windows, существующий
Jest — UI baseline обеих оболочек, а CI auth19 PostgreSQL16/18 обязательно
запускает прежние AUTH19/ARP06 tests и новый strict14-case PA00 runner.
Workflow/dependency pins не изменены. Дополнения local_gates.md описывают
native invocation; CLI gates прежние. Native не заменяется unit/UI fixtures.

При явно disposable DSN:

```powershell
python scripts/local_gates.py --only auth19-postgres --skip-install
```

Либо новый безопасный локальный loopback cluster (development pgserver):

```powershell
python scripts/pa00/run_local_postgres.py --suite auth19
```

Для отдельного PA00 JSON передать **новый, ещё не существующий** файл:
`python scripts/pa00/run_local_postgres.py --out pa00-native.json`.
Fresh cluster после тестов останавливается и удаляется. Production DSN
wrapper не принимает; данные/ключи VM ему не передаются. Test-only выдачи и
применение миграций выполняются исключительно в disposable схемах.

Commit/push выполняет тимлид после review и полного local_gates. Дождаться
всех обязательных CI именно нового SHA; evidence PA00 не заменяет будущие
PA01–06 и не подтверждает устранение трёх известных gaps.

## Состав и смысл

- `tests/fixtures/pa00/baseline.json`: 14 наблюдений, classification и решение.
- `tests/fixtures/pa00/admin-ui.json`: безопасный baseline существующей оболочки.
- `tests/integration/test_pa00_baseline.py`: настоящие PostgreSQL/session/HTTP
  и filesystem случаи, controlled SMTP/IdP из существующих fixtures.
- `tests/unit/test_auth19_pa00_baseline.py`: strict runner/catalog contracts.
- `packages/ui/components/pa00-account-baseline.test.tsx`: ADMIN и entry links.
- `scripts/pa00/{verify_postgres,run_local_postgres}.py`: strict mandatory runner
  и optional fresh-cluster helper; `scripts/auth19/verify_postgres.py` включает
  PA00 в прежнюю обязательную native цепочку.
- `docs/pa00/`: дизайн, фактические наблюдения/решения, provenance23 runtime
  sources и инструкция. `scripts/pa00/protocols/`, verification.json и manifest
  содержат проверяемые результаты, включая setup mistakes отдельно от GREEN.
- `scripts/local_gates.py/.md`, AUTH00 policy_review/inventory и
  `worklog/worklog16.md`: интеграция, review и журнал.

Новых/удалённых HTTP routes нет; карта entries/policies равна базе. Изменения
inventory — только reviewed test/tool sources. Новые API из спецификации
остаются PA-02. Изученная spec_personal_account.md этой поставкой не меняется.

## VM

**Пересборка образов, docker compose up и release apply для PA-00 не нужны.**
Код работающего приложения не изменён. Тестовые PostgreSQL/fixtures на VM не
запускать; ресурсы, grants, uncertain/holds и документы не изменять.

Если после зелёного CI требуется синхронизировать checkout VM, выполнить
единственный блок ниже. Подставить полный согласованный **новый** SHA, не
базу aeff374. Placeholder намеренно не проходит проверку. Секреты не читаются.

```bash
cd /opt/cisstat/CISStat-TS-Analysis &&
export PA00_APPROVED_SHA='REPLACE_WITH_APPROVED_FULL_40_CHAR_SHA' &&
[[ "$PA00_APPROVED_SHA" =~ ^[0-9a-f]{40}$ ]] &&
test -z "$(git status --porcelain --untracked-files=normal)" &&
git pull --ff-only &&
test "$(git rev-parse HEAD)" = "$PA00_APPROVED_SHA" &&
python3 scripts/auth00/check_committed.py --target head
```

При dirty tree, другом SHA или неуспешном AUTH00 остановиться. Не выполнять
reset/clean для скрытия расхождения. Штатный coherent3image release по
regular_release/08_december_2026.md потребуется последующим runtime этапам;
эта test/docs-only поставка сама по себе его не требует.

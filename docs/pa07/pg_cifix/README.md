# PA-07 PostgreSQL CI fix — 28.12.2026

Дополнение к уже установленной PA-07 CIFIX поставке. Подтверждённый GitHub run:
https://github.com/DimmDay/CISStat-TS-Analysis/actions/runs/52271209051
Commit: 0569a2afd931e950efff757a4f65f967edf21874.

## Причина и решение

В обоих native jobs (PostgreSQL 16 и 18) выполнен 91 тест: один упал
с `AssertionError: 41 != 40`, остальные 90 прошли.
`LegacySchemaDecisionTests.test_latest_schema_and_legacy_uniqueness_are_real_not_assumed`
сравнивал глобальную цепочку SQL с устаревшим максимумом 40.
PA-07 уже добавил additive миграцию 0041_research_workspaces.sql.

Тест сохраняет явный pin: максимум 41 и единственное имя для номера 41.
Будущая миграция 0042 либо второй файл с номером 0041 по-прежнему даст FAIL.
Все проверки живых legacy индексов, trigger, запрета перезаписи trial/grant/lot
сохранены. Диагностический fixture намеренно проверяет legacy billing schema;
это не проверка применения research workspace DDL — она выполняется PA-07 suite.

AUTH00 inventory пересчитан после изменения reviewed test source.
Изменился только его source fingerprint; entries, policies, маршруты и DDL
сверены с предыдущим PA-07 CIFIX архивом. Повторный запуск GitHub CI необходим
после ручного commit/push тимлидом; локальный PostgreSQL 16 не заменяет PG18 CI.

Риск исправления ограничен тестовым контролем версии схемы. Сохраняется ручной
review при следующей миграции; проверки не пропускаются и не смягчаются до >=41.
План проверки: RED старого pin, полный strict native gate, contract/route gates,
AUTH00 с отдельным INDEX, компиляция изменённых Python файлов.

## Установка из корня репозитория

Распаковать ZIP поверх текущей PA-07 CIFIX поставки. Архив содержит только
изменения этого исправления. Полный операторский worklog16 не заменяется.

```powershell
python scripts/pa07/pg_cifix/append_worklog.py
python scripts/local_gates.py --only admin-resources,auth06 --skip-install
```

Обычный локальный набор не включает этот native gate; поэтому его зелёный
результат не обнаружил устаревший pin до GitHub PostgreSQL jobs.

Native gate требует одноразовую тестовую PostgreSQL и уже настроенный
CISSTAT_AUTH_TEST_DSN, указывающий только на неё:

```powershell
python scripts/local_gates.py --only admin-resources-postgres --skip-install
```

Если доступного тестового PostgreSQL нет, выполнить native jobs в GitHub.
Отсутствующий DSN или skipped tests по-прежнему не считаются PASS.
Linux development runner с дополнительным pgserver (только disposable PG16):

```bash
python scripts/arp07/run_local_postgres.py --gate admin
```

После просмотра diff явно подготовить исправление:

```powershell
git diff -- tests/integration/test_arp01_schema_constraints.py docs/auth00/inventory.json
git add --pathspec-from-file=scripts/pa07/pg_cifix/files.txt
python scripts/local_gates.py --only auth00 --skip-install --staging-manifest scripts/pa07/pg_cifix/files.txt
```

Не выполнять auto staging либо регенерацию inventory ради PASS.
После ручного commit AUTH00 проверяют с `--auth00-target head`.
Коммит и push выполняет тимлид.

## VM и журнал

Пересборка, миграция и перезапуск VM для этого test-only исправления не нужны.
Релиз функциональности PA-07 по-прежнему описан в docs/pa07/vm-release.md;
это исправление не утверждает, что релиз на VM уже выполнен.

Запись журнала: docs/pa07/pg_cifix/worklog16_entry.md. Helper сохраняет
существующий файл побайтно, добавляет запись один раз, не создаёт отсутствующий
журнал и не меняет не-UTF-8 файл. Отчёт: docs/pa07/pg_cifix/validation.md.


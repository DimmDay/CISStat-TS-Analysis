# PA-13 — решения по сохранённым удержаниям

База **0d11c68af581b61f3b543f0ec99761a3e9762845**, подтверждённая VM PA-12. Изменения только текущей задачи, список `scripts/pa13/files.txt`.

Отдельный блок удержаний и отдельное подтверждаемое решение администратора. Для CU0 освобождается слот. Для CU>0 — выбор возврата неиспользованного резерва (accrued остаётся расходом) или учёта всего резерва как расхода. Причина и принятие риска обязательны; аудит не удаляется. Принятие риска не является stop proof. Соседние резервы не меняются.

1. Распаковать ZIP поверх указанной базы. `python scripts/pa13/append_worklog.py` допишет worklog16, сохранив прежние байты. Полный журнал из ZIP не подменяется.
2. Review diff, обычные локальные гейты `python scripts/local_gates.py --skip-install`, native PG `python scripts/admin_resources/verify_postgres.py` с disposable CISSTAT_AUTH_TEST_DSN. Linux helper: `python scripts/pa13/run_postgres.py --full` требует pgserver и создаёт свежий loopback PostgreSQL, не использовать на production.
3. После review явно подготовить INDEX: `git add --pathspec-from-file=scripts/pa13/files.txt`, затем `git add -- worklog/worklog16.md`. AUTH00 до commit: `python scripts/local_gates.py --only auth00 --skip-install --staging-manifest scripts/pa13/files.txt`. После commit тимлида — `--auth00-target head`.
4. Сборки `npm run build:all`; browser fixtures: `CISSTAT_TEST_CHROMIUM_PATH=/absolute/path/chromium node scripts/pa13/verify_ui.cjs`. Фактические проверки в validation.md и protocols.
5. Commit/push выполняет тимлид. GitHub Actions агент не включает. VM — новый coherent bundle по `docs/pa13/vm-release.md`; release сам применяет 0043 pinned API image после stop publishers. Нельзя запускать новый web без новой API/0043.

Точки изменения: `apps/api/billing/hold_admin.py`, `hold_migrations.py`, `operation_admin.py`, `resource_contract.py`, `apps/api/routers/admin_resources.py`, новая `apps/api/migrations/0043_admin_hold_decisions.sql`, UI `AdminHoldDecision.tsx` и `AdminOperationList.tsx`, shared pinned schema-probe `scripts/pa12/operation_schema.py`. Новый POST отражён в AUTH00/registry/DTO/proxy и отдельном PA13 review; прежние 42 SQL и frozen baseline PA08/PA11/PA12 не переписываются.

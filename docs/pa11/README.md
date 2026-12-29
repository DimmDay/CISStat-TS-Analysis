# PA-11 · незавершённые операции и удаление исследований

База **024c26d47038325e4256810009863e825cd2a820**. В ZIP только новые/изменённые файлы этой задачи, пути от корня репозитория. Список: `scripts/pa11/files.txt`. Перед распаковкой проверить текущий SHA и сохранить незакоммиченные изменения; архив не заменяет весь проект.

1. Распаковать в локальный checkout базы 024c26d.
2. Выполнить `python scripts/pa11/append_worklog.py`: запись дописывается в существующий `worklog/worklog16.md`, прежние байты сохраняются; повторный запуск ничего не дублирует. Полный журнал в ZIP намеренно не включён.
3. Проверить diff. Запустить `python scripts/local_gates.py --skip-install` по обычному регламенту: AUTH00 требует явного INDEX; автоматического staging нет. После просмотра вручную подготовить `git add --pathspec-from-file=scripts/pa11/files.txt` и отдельно `git add -- worklog/worklog16.md`, затем повторить AUTH00. После своего commit использовать `--auth00-target head`.
4. Дополнительно обязательны `python scripts/pa11/run_postgres.py --full` (создаёт только disposable loopback PG, требует установленного pgserver, не для production), `npm run build:all`, `CISSTAT_TEST_CHROMIUM_PATH=/absolute/path/chromium node scripts/pa11/verify_ui.cjs`. В CI штатный PostgreSQL runner `scripts/admin_resources/verify_postgres.py` включает новую suite без права на skips.
5. Коммит/push выполняет тимлид. Actions отключены по его решению; зелёный CI не заявляется. Порядок VM с новым bundle и обязательной миграцией 0042: `docs/pa11/vm-release.md`.

Связь подтверждена: блокируют расчётные записи `auth_worker_jobs` именно этого run; те же записи видны в ресурсах. После согласованного административного снятия они скрываются из рабочего списка и остаются в истории. Неподтверждённые удержания running/uncertain сохраняются и могут продолжать ограничивать новые операции/смену периода. Обхода подтверждения остановки нет. Delivery не удаляется и исследование не блокирует.

Основные точки: `apps/api/billing/operation_admin.py`, `operation_migrations.py`, `apps/api/migrations/0042_admin_worker_deletions.sql`, `apps/api/research_workspace.py`, `apps/api/routers/admin_resources.py`; UI `packages/ui/components/AdminOperationList.tsx`, `AdminResources.tsx`, `PersonalAccountRuns.tsx`. Подробности и риски: design.md; фактические проверки: validation.md.

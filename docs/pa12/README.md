# PA-12 · законченный контур удаления операций

База **be41261c9e9db19e0b37776808ad669c51dc9ed1**. ZIP содержит только текущие новые/изменённые файлы. Список: `scripts/pa12/files.txt`.

Причина на VM подтверждена безопасной диагностикой: нет записи и таблицы 0042. Успешный старый release apply означал запуск образов, но не готовность удаления. Дополнительный дефект — технические ID вместо понятного контекста операции.

Теперь назначение документа/модели, датасет/колонка, исследование, дата, статус и удержания доступны до миграции. Причина неготовности точная. Удаление подтверждается в контексте выбранной операции, финансовая и audit-семантика PA-11 сохранена.

1. Распаковать на локальном checkout указанной базы и выполнить `python scripts/pa12/append_worklog.py`. Полный операторский журнал в ZIP не заменяется; помощник дописывает запись в worklog16.
2. Просмотреть diff. Гейты: `python scripts/local_gates.py --skip-install`; для AUTH00 требуется явный INDEX. После review: `git add --pathspec-from-file=scripts/pa12/files.txt` и отдельно `git add -- worklog/worklog16.md`. После commit тимлида проверять AUTH00 с `--auth00-target head`.
3. Native: обычный disposable PostgreSQL + `python scripts/admin_resources/verify_postgres.py`; локальный Linux helper `python scripts/pa12/run_postgres.py --full` сам создаёт loopback PG, требует pgserver и не предназначен для production. Сборки `npm run build:all`; browser runner `CISSTAT_TEST_CHROMIUM_PATH=/absolute/path/chromium node scripts/pa12/verify_ui.cjs` после сборок.
4. Commit/push выполняет тимлид. Actions агент не включает и не запускает. На VM — только новый coherent bundle по `docs/pa12/vm-release.md`, без обычного `compose build web`/потери overlays.

В новом release `check` — read-only, с явным pending 0042. `apply --quiesced` после остановки publishers сам применяет отсутствующую 0042 новой pinned API image через captured Compose inputs. Без ready=true сервисы не запускаются. Подмены checksum/guard, request-time DDL, автоматического удаления задач и сброса неизвестных резервов нет. Rollback не выполняет DDL. SQL 0042 и остальные миграции не менялись; HTTP-маршруты прежние. Внутренний operator boundary пересмотрен явно в AUTH00 и отдельном PA12 extension; замороженные PA08/PA11 baseline сохранены.

Основные пути: `apps/api/billing/operation_context.py`, `operation_admin.py`, `operation_migrations.py`; `packages/ui/components/AdminOperationList.tsx`; `scripts/pa12/operation_schema.py`, `migrate_vm.py`; `scripts/pgv13release/release.py`. Проверки: `docs/pa12/validation.md`; проектирование: `docs/pa12/design.md`.

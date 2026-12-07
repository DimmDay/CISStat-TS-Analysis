# ADMIN-RESOURCES-4: проверка и выпуск

База поставки: main `bae9c6d400c815bf5016995192c6528de9b01c13`.
Причина/риски/TDD: [admin_resources_environment_store.md](admin_resources_environment_store.md).

## Локальная машина

Распаковать cisstat-admin-resources-env-store.zip в корень checkout с заменой.
В ZIP только файлы этой задачи. Изменения runtime — только
apps/api/billing/resource_admin.py; UI runtime/контракты/DDL прежние.
Полный актуальный worklog/worklog14.md входит в поставку.

PowerShell, Node22, активированная Python-среда проекта:

```powershell
git diff --check
git add --pathspec-from-file=scripts/admin_resources_env/files.txt
python scripts/local_gates.py --only admin-resources,auth00,rules --skip-install
```

Строгий native-гейт (отдельный disposable PostgreSQL, как в CI):

```powershell
python scripts/local_gates.py --only admin-resources-postgres --with-admin-resources-postgres --skip-install
```

Последняя команда требует CISSTAT_AUTH_TEST_DSN тестовой базы; она не должна
указывать на production. Новые три native кейса находятся в существующем
tests/integration/test_admin_resources.py и автоматически входят в discovery
scripts/admin_resources/verify_postgres.py и CI PG16/18. Новый UI-кейс входит
в existing default admin-resources. scripts/local_gates/CI менять не требуется.
Далее обычные гейты проекта; commit/push выполняет тимлид.

## VM

Новых миграций нет: 0038/0039 сохраняются. Требуется новый API image.
Действующий release protocol требует coherent комплект API/web/print-renderer
из одной committed ревизии; остальные сервисы не пересобираются.
Не использовать base-only compose up: это теряет ordered overlays/UDS.

После review/gates/push тимлида из корня checkout на VM:

```bash
git pull --ff-only
```

Проверить чистый checkout и версию, затем начать новый bundle:

```bash
export PGV13_BUNDLE="/opt/cisstat/releases/admin-resources-env-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)"
env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
  python3 scripts/pgv13release/release.py build --bundle "$PGV13_BUNDLE"
```

Далее полный неизменный порядок [pgv13_release.md](pgv13_release.md):
capture реального production renderer project и ordered stack inputs →
prepare-ipc → A/B → candidate-first → candidate kill/recreate → preflight
check → штатный drain → apply --quiesced → live → public health.
Не применять apply до завершения этих этапов. Каждый блок выполняется
оператором отдельно с проверкой вывода; при FAIL остановиться и сохранить
исходные отчёты. Uncertain jobs/financial holds не сбрасывать, прежние
bundles/images/volumes сохранять. Секреты VM не извлекать.

## Приёмка после live

1. Свежий личный вход ADMIN с MFA; открыть /admin/resources.
2. У внутреннего аккаунта отметить только «Без ограничения числа операций».
3. Основание: «Admin ресурсы». Применить в пределах пяти минут после MFA.
4. POST allocations должен вернуть 200 с command_id/entitlement_version;
   последующий GET — concurrency=null. UI: «Изменения сохранены», галочка
   отмечена и остаётся после обновления страницы. Остальные лимиты прежние.
5. Reserved/uncertain не исчезают. Новый экспорт допускается в соответствии
   с остальными действующими правами и техническими ограничениями.

Истёкшее MFA по-прежнему 403 mfa_required; неприменённые миграции по-прежнему
503 resource_schema_not_ready. Эти отказы не являются данным AttributeError.
Локальное воспроизведение доказывает механизм; подтверждение исправления на
datasetup.ru требует нового API image и указанной пользовательской приёмки.
PGV13/14 сертификаты этим исправлением не выдаются.

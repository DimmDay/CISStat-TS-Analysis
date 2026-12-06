# ADMIN-RESOURCES-3 — применение на VM

Два независимых шага. Шаг A восстанавливает сервис с текущими образами
(7649beca) — именно он устраняет сообщение «Управление ресурсами временно
недоступно». Шаг B доставляет фикс кода после review/push тимлида.

## Шаг A — применить ресурсные миграции (пересборка образов не требуется)

Проверка готовности цепочки 0038→0039 (read-only; код возврата 0 = готово):

```bash
docker exec -i cisstat-stack-api-1 python -m apps.api.billing.unlimited_migrations --check
```

Ожидаемый отказ до применения: код возврата 1 и
`{"schema": "0039_resource_unlimited", "ready": false, ...}`.

Применение одной командой: внутри одной транзакции применяется 0038, затем
0039 (idempotent — повторный запуск вернёт changed=false и ready=true).
Секреты VM не извлекать; DDL во время HTTP не выполняется — команда явная.

```bash
docker exec -i cisstat-stack-api-1 python -m apps.api.billing.unlimited_migrations --apply
docker exec -i cisstat-stack-api-1 python -m apps.api.billing.unlimited_migrations --check
curl -fsS https://api.datasetup.ru/health
```

Перезапуск контейнеров не требуется: проверка схемы выполняется per-request.
Затем пользовательская приёмка в UI: войти личным администратором, подтвердить
MFA, открыть /admin/resources → «Мой аккаунт» — панель должна показать квоты
без сообщения «Управление ресурсами временно недоступно».

Если база уже прошла 0038/0039, apply вернёт ready=true без изменений.

## Шаг B — coherent release фикса кода (после push тимлида)

Распаковать ZIP в корень checkout, локальные гейты, commit/push тимлида
(агент не коммитит):

```bash
git add --pathspec-from-file=scripts/admin_resources_fix/files.txt
python scripts/local_gates.py --only admin-resources,auth00 --skip-install
bash scripts/admin_resources_fix/run_native.sh tests/integration/test_admin_resources.py -q
```

Примечание: гейт auth00 (INDEX-parity) проходит только после staging выше.

Затем по действующему протоколу docs/pgv13_release.md: pull ревизии на VM,
полная пересборка ТРЁХ образов (api, web, renderer) и candidate-стек c
health/UDS/live-проверками. Одиночный base-only `up` API запрещён из-за
потери IPC. Изменённые рантаймы: apps/api (resource_admin.py,
authentication/context.py) и web-бандл (AdminResources.tsx,
lib/adminResources.ts — входят в обе оболочки). Renderer-код не менялся,
но образ пересобирается в общем coherent release по протоколу.

## Контроль после шага B

```bash
docker exec -i cisstat-stack-api-1 python -m apps.api.billing.unlimited_migrations --check
curl -fsS https://api.datasetup.ru/health
```

Панель /admin/resources при неготовой схеме обязана показывать явный
эксплуатационный текст «Миграции ресурсов ещё не применены…» БЕЗ ссылки
«Подтвердить вход заново»; при готовой схеме — обычные квоты. Отказ остаётся
503 (fail-closed), меняются только код и текст.

# PA-05 — список и возобновление

База **7d104e6a586a660108e15b6e804c7a8b09ec2b71**. Task-only overlay;
проверить базу/чистоту checkout перед распаковкой. Commit/push выполняет тимлид.

## Реализовано

- Общий список исследований в применимой MONO/MULTI/demo-панели. Account/tenant
  фильтруются в SQL существующего store; MULTI видит разрешённую общую историю,
  demo без history — только current-session-only. По 20 строк, status, обновление,
  next/previous через server cursor; фильтр/обновление начинает первую страницу.
- Durable имя/цель/даты/статус/безопасный автор, явные неизвестные этап/TTL.
  Рабочие данные и availability исходят из GET runs; новый optional working_data
  — metadata/stat probe после scoped query, без dataset bytes/trace/event bulk.
  Файловая доступность не атомарна с SQL и не обещает успешный будущий parse.
- История по явному клику использует existing GET detail с limit=50; UI берёт
  только type/stage/time, checkpoints labels и context/revision, без сырого
  payload/session IDs/fingerprint. Completed остаётся read-only. Report —
  existing first-party GET, с теми же guards; его доступность решает сервер.
- Open/resume сверяет текущие trace/current и контекст. Open дополнительно
  перечитывает статус; resume — прежний POST. Raw restore — прежний CSRF POST
  restoreResearchRun, подтверждение перед сменой данных, без второго resume.
  Возврат от сервера проверяется по run_id/status/mode. Квота новых исследований
  и общий «CU>0» не используются как клиентское разрешение existing run.
- После успеха показаны raw-ограничение и разрешённый server stage; переход
  отдельным кликом полностью загружает документ, очищая старые кэши. Неизвестный
  или запрещённый stage ведёт на /upload с пояснением. Никакого auto-pipeline.
- Сетевой/5xx неопределённый исход блокирует повтор команды. Явная проверка
  перечитывает working context, run detail и список; только доказанное active
  состояние текущей сессии открывает переход. Иначе требуется обновление и
  новая отдельная попытка. Restore не объявляется идемпотентным.
- Общий enforce_dataframe добавлен в raw restore сразу после чтения исходника,
  до supersede/save/cookie/event. Existing preflight мог видеть прежний frame,
  а kernel guard в set_dataset находился после supersede старых запусков.
  Новая ранняя проверка применяет текущий лимит к реальному raw DataFrame без
  изменения policy, claims, CAS, event batch или outbox. Исследование сохраняет
  run_id; восстановление не выдаёт новую квоту.

Таблица — operational business controls. Добавлено ровно одно точечное
scientific exclusion с явной причиной в TS/JSON; scientific sites/version
не меняются, coverage продолжает отклонять неизвестные сайты. ADMIN branch,
/demo menu, entitlements, resource counters и миграции сохранены.

## Маршруты и проверки

Новых HTTP/Next paths и операций нет: 295 API, 299 bindings, 689 inventory.
Entries должны совпадать с базой; меняются reviewed sources/observed и
optional working_data в runs/1. AUTH01 OpenAPI/TS сгенерированы; AUTH00 карта,
source fingerprints и local_gates coverage обновлены. Вызов существующего
POST restore уточнён ранним guard, без нового programmatic bypass.

Итоговые evidence и границы проверки: `scripts/pa05/verification.json`.
Промежуточные RED/нефинальные протоколы имеют отдельные имена и не являются
заявлением PASS. Browser проверяет собранный кабинет, CSRF adapter, controls и
навигацию на синтетических ответах; destination document перехвачен. SQL/raw
semantics и claim invariants проверяются отдельно native PostgreSQL.

## Приёмка тимлида

Пути — `scripts/pa05/files.txt`, SHA-256 — `docs/pa05/PA-05-MANIFEST.json`.
После распаковки поверх правильной базы проверить diff/hashes; без reset/clean:

```bash
git diff --check &&
git add --pathspec-from-file=scripts/pa05/files.txt &&
python scripts/local_gates.py --skip-install
```

Зависимости — штатные npm ci с dev/workspaces и Python requirements гейтов.
Native только disposable PostgreSQL, не VM production:

```bash
python scripts/local_gates.py --only auth19-postgres --with-auth19-postgres --skip-install
npm run build:all
npm run build --workspace=@cisstat/print-renderer
```

`CISSTAT_AUTH_TEST_DSN` — disposable БД; missing DSN/skips не PASS. Dev helper
`scripts/pa05/run_local_postgres.py` сам создаёт свежий loopback cluster с
pgserver. Browser после обеих сборок: `node scripts/pa05/verify_ui.cjs`, с
`CISSTAT_TEST_CHROMIUM_PATH` на локальный Chromium.

После review/full local gates — commit/push тимлидом, обязательные CI нового
SHA, затем VM pull и coherent API/web/renderer по `vm.md` и штатному регламенту.
Новых DDL/переменных/выдач ресурсов нет. PA06 и полная production acceptance
не подменяются локальными PA05 evidence.

# SVIS-09 ADR — Freeze точного принятого источника и совместимость истории

Задача: `upgrade_science_visual.md` §6 SVIS-09. База main@e23d90c
(SVIS-08). Дата: 02.12.2026.

## Контекст

Экспорт «Скачать PNG» (PGV-10/12) связывал print input с «последним»
зафиксированным результатом view: клиент НЕ передавал response-bound
identity (result_ref/context/data_revision) и resolved display
selection — частично обновлённый экран мог связаться с «последним»
результатом ДРУГОГО ответа (гонка старого UI); identity снапшота не
учитывала profile_id (одинаковый вход «A4 после figure» давал тот же
print input), display selection (изменение выборки/легенды не меняло
снапшот) и версии сборки; экранный SVG входил в ключ усечённым
16-символьным префиксом; frozen снапшот терял warnings frozen факта,
counts/legend (жили только в payload data) и provenance; закреплённая
renderer-среда не участвовала в identity. Клиент при клике не имел
identity показанного ответа вовсе.

## Решение

1. **Response-bound клиент (строка 1 спецификации)**: identity
   (result_ref/context/data_revision/digest) захватывается В МОМЕНТ
   ПОКАЗА — один GET /visual-sources на остановку «Загрузка»
   (TsAnalysisUpload, эффект от uploadData); кнопки переиспользуют
   сохранённое; клик не делает свежего «доказательства показа».
   Готовая identity приоритетнее self-capture (sourceIdentity prop);
   неудача захвата — честный legacy-поток без result_ref. Resolved
   display selection (subview/series/entity/window/sort/filter)
   передаётся пропом selection и в POST.
2. **Проверка связей ДО создания артефакта (строка 2)**:
   request_visual_export валидирует selection на allowlist вида
   (view_params ∪ site.display_selection; неизвестный ключ — 422
   invalid_selection, значения — скаляры), сверяет
   expected_context_id/expected_data_revision клиента с ЗАФИКСИРОВАННЫМ
   результатом ДО сборки/создания (расхождение — PrintContextConflict →
   409 context_changed, ни одного нового артефакта). Авторизация —
   по-прежнему первый шаг (R09).
3. **Полнота frozen снапшота (строка 3)**: warnings — из frozen факта
   ответа; counts/legend_ordering — честный lift из frozen data
   (отсутствие — {}/None, не фабрикация; секция recharts несет список
   из данных, печатный контракт секции — string[]); provenance —
   execution_ref/producer_origin/dataset_fingerprint из durable-фактов
   (refs результата SVIS-02 → dataset запуска → None); реальные
   timestamps сохранены (computed_at unknown не заменяется временем
   экспорта — контрактно зафиксировано тестом).
4. **Разделение identity результата и печатного снимка (строка 4)**:
   версионированный print identity pgv.print_identity/2 = канонический
   payload из view_id, result_ref, content digest, ПОЛНОГО sha256
   экранного SVG, profile_id, selection, digest закреплённой
   renderer-среды, presentation/builder/layout versions
   (visual_print_snapshot/1 · visual_exports/2 · print_schema/1:profile).
   producer-key v2 `pgv.print_snapshot:v2:{view}:{identity_digest}`;
   повтор идентичного запроса не создаёт дубль; любой значимый диф —
   другой immutable print input. Вшитая identity хранится в снапшоте
   (result.print_identity), renderer_env получает env_digest.
5. **Совместимость истории (DoD)**: payload БЕЗ print_identity даёт
   прежний producer-key байт-в-байт (historical v1 без current-session
   fallback, «старые bytes/refs не меняются») — контрактно
   тестом на реальной сборке прежнего состава; validator persist
   применялся и раньше — legacy-снапшот валиден без изменений.
6. **Клиент-контракт**: RequestVisualExportInput += resultRef/
   expectedDataRevision/selection (пустые — не сериализуются,
   legacy-совместимость); captureVisualSourceIdentity — честное null
   при отсутствии frozen результата/сети.

## Альтернативы

- Свежий GET identity при клике — отклонено: это и есть «новое
  доказательство показа», связывающее экспорт с состоянием НА МОВЕНТ
  КЛИКА, а не с показанным ответом.
- Миграция старых снапшотов на v2-ключи — отклонено: «старые bytes/
  refs не меняются»; v1-ключи остаются находимыми.
- Включение render_requested_at в identity — отклонено: время запроса
  рендера не является значимой метадатой входа; повтор идентичного
  запроса в другое время обязан переиспользовать снапшот.
- Расширение HTTP-DTO новым endpoint'ом — отклонено: спецификация
  «новый endpoint заранее не предписывается»; аддитивные поля
  существующего POST /visuals закрывают DoD.

## Последствия

- Гонка старого UI: честный 409 без побочных артефактов; response-bound
  экспорт воспроизводим (restore/повтор не создают дубль).
- SVIS-10 получает стабильный versioned print input (identity v2) для
  presenter'а; SVIS-11 — Audit-поверхность над теми же facts.
- Совместимость: клиентские изменения аддитивны (legacy-клиенты без
  новых полей идут прежним потоком «последнего» с честной меткой
  binding.kind=latest); серверные поля ответов не менялись.
- Ограничения: это freeze-вертикаль; PRINT-presenter и аудит —
  SVIS-10/11; перечисление display_selection ключей в реестре — по
  мере подключения остановок (механизм allowlist готов).

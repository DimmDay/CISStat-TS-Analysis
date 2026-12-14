# Валидация: потерянная временная колонка при экспорте PNG

База: 59849989f8926f083c520440ef9c07b54cfd241d. Проектирование до кода.

## Воспроизведение и причина

Реальный multipart demo CSV → GET /v1/session/dataset/validate → POST
/v1/documentation/runs/{run_id}/visuals без date_column (так отправляют
ValidationTypeMatrix и восемь Validation*Overview). Ответ проверки 200,
VisualResult существует. Экспорт 409/source_unavailable с причиной
«обязательный ref снапшота недоступен: date_column». Передача date_column=date
на той же базе даёт 202. Подтверждение структуры не выполнялось:
session.date_column=None, хотя validation.profile_sufficiency уже разрешил
реальную временную колонку date. Предыдущая поставка исправила строки таблиц,
но её тесты не проверяли этот путь получения обязательных refs.

## Решение и границы

Не подтверждать структуру автоматически и не ослаблять обязательность refs.
Захватить временную колонку в момент вычисления: явная session.date_column,
иначе date_column из УЖЕ рассчитанного current_sufficiency. Принимать только
непустую строку, присутствующую в каноническом scope_df; отсутствующая колонка
остаётся неизвестной. Дополнительного научного расчёта/детектора не требуется.

Передать её в trusted params notify_visual_result. Params участвуют в result_ref,
поэтому иная колонка создаёт новый immutable результат даже при одинаковом
численном ответе. Builder дополняет новые validation payload.data значением
date_column из этих params. Старые VisualResult и снимки не переписывать.
Snapshot builder использует эту frozen дату раньше session fallback; явный
date_column запроса сохраняет существующий приоритет. Legacy результаты без
нового факта продолжают использовать прежний fallback.

Изменения: apps/api/routers/session.py, visual_producers.py, visual_exports.py.
HTTP/DTO/SQL/guards/лимиты/renderer/UI не меняются. Все десять validation view
получают факт даты; девять html_table проверяются сквозным HTTP-корпусом.
Полное переоформление восьми предметных профилей вместо сводок checks.items
не относится к причине этого отказа и в этот срез не включается.

## Проверки и риски

- RED на точной базе: реальная загрузка → validate → все девять таблиц PNG,
  проверка payload/общего presenter. Отказ должен быть assertion 409 vs 202.
- Eager и lazy transfer передают один date факт. При lazy использовать точные
  headers показанного ответа; ни экспорт, ни renderer не запускают validation.
- Иная разрешённая дата меняет result_ref при одинаковом response JSON;
  исторические artifact bytes/refs остаются прежними.
- Frozen дата читается без обращения к изменяемой session date.
- Нет даты/невалидное правило: не фабриковать ref; сохранить честный отказ.
- Stale context по-прежнему 409, без новых snapshot/job.
- AUTH00 фактический ASGI/routes/inventory; fingerprints только reviewed sources.
- Existing svis-sheet/svis-print/svis-validation-preprocessing и pgv1314cert;
  renderer + embedded/standalone builds на Node22.

Тесты добавляются в существующий unittest-модуль source_acceptance, уже вызываемый
svis-sheet и CI Ubuntu/Windows. Нативные pixels/UDS/PGV13/14 нельзя заявлять по
одним HTTP/SSR тестам. Если Chromium доступен, выполнить существующий native gate.

## Поставка и VM

Только changed/new пути текущего исправления, полный worklog15, manifest,
pack helper, raw RED/GREEN evidence и инструкция. ZIP: exact members/CRC/bytes
и clean overlay на точной базе. Нужен coherent API/web/renderer rollout по
regular_release/08_december_2026.md после commit/зелёного CI тимлида. Команды
на VM по одной; без secrets/config dump, новых миграций, issue/credit или
reset/requeue/refund исторических uncertain. Приёмка: новое выполнение
валидации, новый PNG (старые документы не исправляются ретроспективно).

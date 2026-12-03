# SVIS-11 — акт реализации и локальной проверки

База: main@e37a3227ab992061b60d8332937716ced9638deb; 03.12.2026.
Проектирование: `docs/svis11_design.md`. Поставка не включает commit/push,
образы Docker или результат VM rollout.

| Контур | Реализация и проверяемый результат |
|---|---|
| Default | Новый A4 portrait2480×3508 /300ppi в TS/JSON/API/двух POST/UI/application factory. Explicit A4 landscape3508×2480 и figure2400×1500 сохранены. |
| Версии | `pgv.science_sheet/1`, `pgv.science_metadata/1`, V01 builder4, passport builder5. Caption facts/profile/layout входят в identity. Исторический input не переписывается. |
| Метаданные V01 | Dataset/source → признак/единицы → структура/date/entity → observed/displayed period/counts. Нет выдуманного первоисточника по имени файла или observed period по выборке. |
| Происхождение | V01 берет имя из frozen visual-result refs, P01/P02 — новые capture-time facts. Переименование текущего датасета не меняет снимок. В старых фактах отсутствие остаётся неизвестным. |
| Композиция | Оси и plot-frame одиночного ряда37.5% A4, легенда отдельно; почти вся ширина, поля12mm. Ticks/notice8.5pt, основной текст9.5pt, заголовок16pt. |
| Цвет | Новая научная страница явно связывает светлые chart variables; фактический stroke и swatch ряда совпадают. Реальный график виден в JS-off Chromium. |
| Таблицы/матрицы/mixed | Целые строки; отдельные полосы столбцов, общий signed domain/NA и повтор шкалы в thead; mixed по исходным секциям. Измеряемая пагинация без скрытого усечения. |
| P01/P02 | Профиль A4 portrait/landscape; понятные шапки; notice один на физическую страницу. Состав научных групп и сравнений сохраняется. Полные refs/версии остаются в metadata. |
| Документы | Подпись сохранённого профиля; PNG preview загружает тот же rendition; ZIP показывает JSON-состав той же ревизии, несовпадение профиля блокирует preview. JSON скачивается отдельно. |
| Границы | Невместимый compact figure, неделимая огромная строка и превышение page budget дают явный отказ. Нет fallback формата или уменьшения шрифтов. |

## Воспроизводимая проверка

`scripts/svis11/protocols/` содержит RED, GREEN, полный Jest, сравнение
case catalogs, полный default local_gates, routes/inventory/isolated INDEX,
native compiled-worker/Chromium и API validation настоящих page archives.
Полный source-bound PGV1314 local CI сохраняется в `protocols/ci/`.

Полный Jest:3573PASS,0FAIL,2 прежнихSKIP;312 suites (311PASS/1SKIP).
Case parity3567→3575:8 новых тестов; один существующий тест переименован
в соответствии с новым default. Четыре DKT-5 параметризованных пути
нормализованы по checkout prefix; состав проверок сохранён. Skip set
побайтно по нормализованным IDs совпадает с базой, whitelist не расширялся.

PGV1314 exact Jest catalog422→428:6 новых cases и одно переименование
default-теста, без удаления проверок. Python denominator168 не изменён.
Адресный durable/history/HTTP/новая политика:106PASS,0SKIP; пересечения
корпусов не суммировать. Предшествующий общий адресный корпус109PASS.

Native:16 сценариев,26 контрольных PNG страниц;12 новых архивов (24 страницы)
принимает настоящий API validator. Два legacy-контроля проверены отдельно.
Строго проверяются полные95 строк,48 ячеек/24 столбца,60 метрик паспортов,
повтор шапок/шкал/notice, отсутствие clipping/сетевых запросов, pHYs11811,
детерминизм PNG/SSR и неизменность frozen input. Три ожидаемых отказа:
compact figure, неделимая строка, page budget. Подмена frozen revision и
source refs отвергается API у каждого нового архива.

Исторический SSR семи форм v1/v2/P01/P02 побайтно совпадает с отдельно
скомпилированной базойe37a322 (`legacy-parity.json`). Это не только сравнение
компонента с собственным новым golden.

Роуты:288API /292bindings /678inventory entries /4renderer routes;
added=[]/missing=[]. У существующих POST поменялся default, time-series DTO
аддитивно получает selected_count и observed_start/end до LTTB. Карта AUTH00
обновлена после review. ACL/финансовая settlement authority/DDL/holds не менялись.
Старый SQL default и legacy row fallback сохранены для чтения истории;
новый INSERT явно сохраняет выбранный profile_id.

## Ограничения акта

Это локальные проверки Node22/Python3.12 и Chromium143.0.7499.0. Production
Playwright pin, sandbox/seccomp/UDS policy не менялись. Настоящие Docker builds,
PG16/18, native Windows, production OCR и datasetup.ru здесь не выполнялись.
Новое CI повторяет дешёвый корпус на Ubuntu/Windows и native на Linux.

Общие source тела поддерживаются в объёме SVIS-10: series/table/continuous
heatmap/ScientificChart. Остальные графики сохраняют frozen SVG passthrough;
эта задача не заявляет полной миграции всех source render sites. Большие
неделимые SVG/headers остаются честным отказом. Научная полнота всех сцен и
полная паспортная matrix приёмки развиваются SVIS-12/13/16; пересчёта науки
в export не добавлено. VM порядок — `docs/svis11_vm.md` и действующий
`docs/pgv13_release.md`.

Полный source-bound local CI:10/10 checks PASS; Python168,51 subtests;
print Jest428; typography18; CP1252 parity; routes/inventory; renderer;
typecheck и production embedded/standalone builds. Отчёт и исходные логи
скопированы в `scripts/svis11/protocols/ci/`. Task certification PGV13/14=false.

Финальный default local_gates: 51/51 PASS, включая повтор полного Jest.
AUTH00 strict INDEX и clean-base overlay inventory/routes — PASS. Основной
index/HEAD сохранены; before/after SHA256 index совпадают.

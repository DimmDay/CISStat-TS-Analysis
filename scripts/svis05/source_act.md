# SVIS-05 — SOURCE-акт: эталонный источник «Загрузка» и демо Навигатора

Задача: `upgrade_science_visual.md` §6 SVIS-05 (этап B «Источник пилота»).
База: main@2d6a940 (SVIS-04). Дата акта: 02.12.2026.
Статус: **SOURCE-приёмка экрана принята** — научное содержание каждой
сцены видно на экране без наведения мыши; SOURCE-пакет (фикстуры +
семантические пробы) зафиксирован ДО реализации нового PNG этой
вертикали (требование DoD). FREEZE/PRINT этой вертикали — SVIS-09/10/11
и в акт не входят.

## Состав приёмки (сцены «Загрузки» из SVIS-00 + демо Навигатора)

| # | Сцена | Критерии SOURCE (§1 плана: смысл без наведения) | Доказательства |
|---|---|---|---|
| 1 | Линейный ряд (новый upload) | конкретный признак+единицы в subtitle; dataset/source в caption; период наблюдений; лестница counts; разрывы/дубли честны; оси подписаны (§5.1) | Jest `TsAnalysisUpload.test.tsx` (chart stop: FigureFrame/subtitle/caption), `TimeSeriesLineChart.test.tsx` (период, оси с единицами, describeCounts) |
| 2 | Линейный ряд (restore) | caption источника сохраняется после гидратации `GET /session/dataset`; legacy `""` — «не зафиксирован», не выдуманный kind | Jest restore-тесты (file + legacy), unittest `test_svis05_upload_source.py::SourceKindInUploadResponse` |
| 3 | Линейный ряд (до/после подтверждения структуры) | без уверенной даты — честное сообщение, формы нет; после подтверждения — форма с колонтитулом §5.4 | Jest «before structure confirmation» + интеграционные тесты остановки «График» (55 прежних PASS) |
| 4 | Scatter | ось X — «Позиция в очищенном ряде», не вторая ось «Значение» (экран + печатные оси) | Jest `DistributionCharts.test.tsx`, unittest `ScatterAxisPosition` (CHART_AXES) |
| 5 | Histogram | ось Y «Число наблюдений»; интервалы честны; малые числа тиков не сваливаются | Jest (тики 0,25/0,75 различимы; `formatAxisNumber` fixtures case `axis_ticks_small_values`) |
| 6 | KDE | ось Y «Плотность, 1/ед.X» при известной единице; метод/полоса из фактического расчёта; различённая неприменимость без наведения | Jest (meta line, причина producer'а, legacy-фолбэк), unittest `KdeMetaProbe` (фактор = scipy kde.factor) |
| 7 | Декомпозиция (component-toggle) | легенда из фактических серий; toggle добавляет/убирает серию; метод/частота/период из результата; эвристическая цикличность маркирована | Jest `DecompositionSeriesChart.test.tsx`, unittest `UnitsInChartResponses::test_decomposition_units_and_series_period` |
| 8 | Partial/expanded (zoom/раскрытие) |sampling честен; бейдж SamplingBadge сохраняется; counts не теряются при узком/расширенном виде | Jest `SamplingBadge` + `printLayout.test.tsx` (SamplingBadge при раскрытии) + `upload-panel-chart-refresh(.cert-oracles)` |
| 9 | Head/tail превью | явный пропуск середины (счётчик из фактического rows); «показаны все N» для малого; исходные имена колонок | Jest preview-тесты (пропущено 6/996; headers date/value), fixtures `head_tail_large/small` |
| 10 | Демо Навигатора (Chart) | ТЕ ЖЕ presenters (TimeSeriesLineChart, UTC-ось, честные counts) + демо-метка + честный demo-источник; нет кнопки экспорта | Jest `NavigatorChartPreview.test.tsx` (SVIS-05 describe) |
| 11 | Демо Навигатора (Distribution) | ТЕ ЖЕ DistributionCharts + FigureFrame + демо-метка (прежний запрет бейджа снят решением задачи); нет кнопки экспорта | Jest `NavigatorDistributionPreview.test.tsx` (SVIS-05 describe) |
| 12 | Демо — не результат исследования | demo-export закрыт бэкендом (SC_V025/OutOfScope) и экраном (нет кнопок); реестр static_demo не изменён | существующие гейты SVIS-00/PGV-03 + новые «renders no export button» |

## Единицы — доверенный слой (не значения колонок)

Декларации аналитика (persisted слой SVIS-02, authority=analyst, CAS)
проверены сквозным HTTP-контрактом: `set_column_meta(session, column,
units=…)` → `units={"value": …, "reason": null}` в ответах всех четырёх
chart-эндпоинтов; без декларации — `{"value": null, "reason": "unknown"}`.
UI-поверхность ручного описания и HTTP-поле декларации — отдельная
поставка (ADR «Границы»); на экране отсутствующая декларация — честная
метка, никогда не выдуманное значение.

## Фикстуры SOURCE-пакета

`scripts/svis05/fixtures/upload_source_fixtures.json` — 18 канонических
случаев (file/db/demo/legacy; units declared/unknown/producer_not_reported;
KDE applicable/constant/legacy; decomposition period/без периода; head/tail
большой/малый; период date_only/year_only; тики малых чисел). Каждая
фикстура валидируется РЕАЛЬНЫМИ функциями presenter-слоя
(`packages/ui/lib/scientificUploadSource.fixtures.test.ts`, 18/18) —
фикстура, разошедшаяся с реализацией, роняет тест.

## Протоколы и границы

- RED: `scripts/svis05/protocols/red_evidence.txt` (unittest 16 честных
  провалов + 2 инварианта прежнего поведения),
  `red_evidence_jest_lib.txt` (TS2307 presenter-слоя),
  `red_evidence_jest_components.txt` (TS2353 аддитивных полей).
- GREEN: `green_evidence_python.txt` (18 unittest + 97 смежных),
  `green_evidence_gates.txt` (гейт svis-upload-source), полный список
  смежных регрессий — в worklog13.
- Средовая граница (честная): реальный Chromium в песочнице недоступен
  (ProcessSingleton EPERM) — DOM-пробы в jsdom с явными размерами
  (прецедент SVIS-03/04); пиксельные приёмки и сквозной сценарий
  «Загрузка → PNG» — SVIS-12/13 (VM/native).
- Роуты: фактический ASGI check_routes PASS, счётчики прежние
  (288/292/678); HTTP-дельта — только аддитивные поля ответов
  (см. worklog13 и AUTH-00 fingerprints).

## Вердикт

SOURCE-вертикаль «Загрузка» принята по всем 12 сценам таблицы;
знаменатель сцен — SVIS-00 (92 сайта) — не закрыт этой задачей и
остаётся для SVIS-06…08/14. Реализация нового PNG вертикали
(SVIS-09/10/11) может начинаться только после FREEZE-поставки SVIS-09.

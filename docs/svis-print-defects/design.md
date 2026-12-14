# SVIS print defects — декомпозиция и таблицы «Валидации»

База f8008f96b9ffa5709c997a3971a91fc17da69e77. Проектирование до реализации.
Два дефекта печати из UI-приёмки SVIS-контура (14.12.2026):

1. **«Загрузка» → «График» → «Считать декомпозицию» → «Скачать PNG»**: шаблон
   листа соблюдён, но график компонент занимает лишь экранную ширину
   (~926 px) посреди печатной формы. Требование плана §5.3
   (upgrade_science_visual.md): одиночный график — почти вся ширина между
   полями, 35–40% высоты листа (plot-frame).
2. **«Валидация» → «Типы данных» → «Скачать PNG»**: PNG навсегда остаётся в
   очереди; в «Документах» — «Не удалось создать PNG».

## Корни (установлены чтением кода, без правок)

### Дефект 1

`upload.chart.decomposition_series` (apps/api/visual_producers.py) морозит
срез `{series, method}` БЕЗ `shared_chart`. Печатная секция recharts_svg
без shared-модели идёт по legacy-ветке rendererCore.tsx: контейнер получает
`frozenSvgViewport` экранного SVG (926×354), а не ширину листа. Science-рамка
(V01) при этом полная: ширина `profile.width_px-2*page_margin` передаётся
только секциям С shared-моделью (rendererCore buildPrintHtml →
renderSectionElement). Растягивать SVG запрещено планом §5.2 («временное
растяжение SVG не считается завершением») — нужен общий presenter.

### Дефект 2

`_validation_check_data` морозит `{check_id,status,count,scope,rule_source,
mode,error,items}` — ни одной канонической табличной формы
(`{columns,rows}` / `{headings,rows}` / `{columns,matrix}`). Поэтому:
`prepare_shared_snapshot._table()` → None (снапшот без shared_table) и
`_table_content()` → None → PrintRenderPayloadIncomplete
«missing_section_content … без frozen rows» → render job падает →
«Не удалось создать PNG». Дефект затрагивает ВСЕ 9 html_table-видов
«Валидации» (data_types.matrix + 8 *.overview), не только типы данных.

## Решение

### Дефект 1 — shared scientific chart (SVIS-10 паттерн, не растяжение)

- Адаптер `upload.chart.decomposition_series` дополняет срез канонической
  shared-моделью `{"kind": "scientific", "data": {presentation, series_data}}`:
  4 серии (trend/seasonal/cyclical/resid; labels Тренд/Сезонность/Цикличность/
  Остаток; role `component` из SP_SERIES_ROLES; явные hex из светлой карты
  CHART_VARS_LIGHT — паритет экрана: #2563EB/#16A34A/#D97706/#9CA3AF; units —
  доверенные units ответа, XOR, fallback {reason:"unknown"}); axes x=time,
  y=linear; series_data — {t: epoch-ms из ISO x, y} по всем показанным точкам.
  Только well-formed точки; при любом неканоничном значении shared_chart не
  строится вовсе (честный откат к legacy SVG, не фабрикация).
- `prepare_shared_snapshot` (print_presenter.py): ветка `scientific` —
  section axes/legend_ordering/units из presentation (паритет ветки
  timeseries).
- `build_science_metadata` (science_sheet.py): для kind `scientific` source =
  chart["data"]; displayed range/points — из series_data (честные показанные
  факты); observed — только из ответа (не фабрикуется).
- Срез дополняется input_count/valid_count/selected_count = original_count
  (выровненный очищенный ряд, реально использованный STL) — лестница полноты
  шапки листа без выдуманных чисел.
- Renderer/scienceSheet/UI НЕ меняются: ScientificChart уже рендерит
  scientific на полной ширине с высотой 37.5% страницы (layout.single),
  легенда — из реальных серий; экран и его SVG остаются без изменений.
- Старые frozen-артефакты (без shared_chart) продолжают печататься по
  legacy-ветке — история не переписывается (SVIS-09).

### Дефект 2 — каноническая таблица shown-матрицы

- `_validation_check_data` дополняет срез канонической формой
  `{columns, rows, row_count, column_specs}` + notes сводки проверки:
  - data_types: rows из `response["type_profile"]` — ТА ЖЕ показанная
    матрица экрана (Колонка/dtype/Ожидаемый тип/Статус/Нарушения);
    type_profile отсутствует или пуст → честный откат к items-таблице;
  - остальные 8 overview: rows из items [{label,count}]
    (Показатель/Число нарушений);
  - notes: статус/число нарушений/область/правило/режим (+ошибка) —
    печатается списком под таблицей (rendererCore spec.notes).
- Прежние ключи среза сохранены (совместимость чтения истории).
- `prepare_shared_snapshot._table()` строит shared_table (column_specs несут
  русские метки/типы/units/na_reason), снапшот морозит shared_table,
  payload/build_render_payload и renderer идут существующим shared-путём
  (ScientificTable на всю ширину листа). TABLE_HEADINGS не меняются
  (legacy-метаданные, история не переписывается).
- build_science_metadata: displayed_rows = len(data["rows"]) — уже
  реализовано, работает без правок.

## Точки изменения

| Файл | Изменение |
| --- | --- |
| apps/api/visual_producers.py | extract decomposition: shared scientific chart; extract validation: каноническая таблица + notes |
| apps/api/print_presenter.py | ветка scientific: axes/legend_ordering/units |
| apps/api/science_sheet.py | kind scientific: source/coverage из series_data |
| tests/unit/test_svis05_upload_source.py | RED: адаптер декомпозиции строит scientific |
| tests/unit/test_svis06_preprocessing_meta.py | RED: адаптеры validation несут {columns,rows,column_specs}/notes |
| tests/unit/test_svis10_print_bridge.py | RED: bridge scientific + validation shared_table + wire |
| tests/unit/test_svis11_science_sheet.py | RED: покрытие scientific в science metadata |
| apps/print-renderer/src/sharedPresenter.test.tsx | RED: SSR scientific на полной ширине/высоте листа |
| scripts/local_gates.md | описание обновлённого покрытия гейтов |

## Роуты

Новых URL/методов/DTO/guards нет: изменения внутри существующих producer
адаптеров и печатной сборки. Проверка фактом: actual ASGI check_routes
(API293/bindings297/entries687) added/missing [] до и после.

## Риски

| Риск | Проверка |
| --- | --- |
| Сломать экран/кэш сохранённых ответов | экран читает свои API-ответы; extract меняет только frozen срез; result_ref хеширует response, не data |
| Неканоничный shared_chart роняет SSR renderer | validateSharedSection fail-before-SSR + RED-тесты на точную модель; non-finite → shared_chart не строится |
| Разъезд наукометрики шапки (coverage) | только факты из показанного ряда; observed не фабрикуется; тест на отсутствие observed |
| Алиасинг истории (артефакты без shared) | legacy-ветка сохранена; старые артефакты не переписываются; тест паритета |
| Таблица validation теряет сводку проверки | notes из фактического check-состояния; тест содержания notes |
| Дрейф AUTH00 fingerprints | обновление fingerprints изменённых проверочных источников; route map/entries без изменений |
| Windows-переносимость | unittest без pytest-зависимостей в гейтовых модулях; UTF-8 чтение фикстур |

## TDD

RED до реализации: адаптер-тесты (декомпозиция scientific, validation
каноническая форма), bridge-тесты (scientific axes/units + shared_table
validation + wire без incomplete), science metadata (показанные
диапазон/точки/строки), Jest SSR (scientific полная ширина, легенда, высота
листа). Затем реализация, GREEN, гейты: svis-print, svis-sheet,
svis-upload-source, svis-validation-preprocessing, pgv-png-overflow
(check_routes), AUTH00 parity; сборки renderer/embedded/standalone.

Границы: Chromium/native PNG в песочнице недоступен — print-SSR на реальном
браузере остаётся за VM/CI (svis-sheet-native), не заявляется локально.
Новых миграций/ENV/секретов нет. На VM — штатный coherent release
API/web/renderer по regular_release/08_december_2026.md (код в API image),
затем повторная UI-приёмка обоих дефектов: PNG декомпозиции на всю ширину
шаблона и PNG «Типов данных» создан/открывается.

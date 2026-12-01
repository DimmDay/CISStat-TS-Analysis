# ADR SVIS-00 — Инвентарь научных сцен и корпус приёмки

Дата: 01.12.2026. База: `main@1c09b5d` (SVIS-01). Задача: SVIS-00 из
`upgrade_science_visual.md` (§6 SVIS-00, §8). Статус: поставка
инвентаря-знаменателя; runtime, wire-форматы v1, маршруты и DDL не менялись.

## 1. Контекст и решение

План §6 требует baseline-матрицу всех 92 сайтов и внутренних подвидов с
статусами SOURCE/FREEZE/PRINT и критериями, корпус именованных датасетов,
отдельный учёт паспортных сцен (матрица §5.5) и отрицательный
unknown-сценарий. SVIS-01 оставил per-kind обязательность подвидов открытой
(ADR §5) — инвентарь SVIS-00 закрывает знаменатель, не меняя контракт
`pgv.scientific_presentation/1`.

**Принятые имена и размещение:**

| Сущность | Значение | Источник истины |
|---|---|---|
| Схема инвентаря | `pgv.scientific_scene_inventory/1` | `packages/ui/lib/scientificScenes.ts` |
| Версия инвентаря | `sv00-<FNV-1a/64 ядра>` | тот же модуль (`sceneInventoryVersion`) |
| JSON twin | `config/scientific_scenes.json` | генератор `scripts/svis00/export_inventory.ts` |
| Python зеркало | `apps/api/scientific_scenes.py` (чистый stdlib) | — |
| Корпус мутаций | `tests/fixtures/scientific_scenes/*.json` + `expected.json` (26 фикстур) | генератор `scripts/svis00/make_mutation_fixtures.py` |
| Тесты | Jest `packages/ui/lib/scientificScenes.test.ts` (25), unittest `tests/unit/test_svis00_scenes.py` (27) | гейт `svis-scenes` |
| Спецификация | `spec_passport_graphics_visual.md` §6.2 | — |

Ключевое архитектурное решение: **модуль самодостаточен (без импортов), как
`scientificPresentation.ts`**. Действующий реестр `VISUAL_SITE_REGISTRY`
передаётся параметром в `buildSceneInventory`/`validateSceneInventory` —
view-сцены выводятся из реестра 1:1 (scene_id = view_id), поэтому покрытие
полно по построению, а дрейф реестра ловится как `SC_V005` (незакрытый сайт).
Это же делает модуль совместимым со strip-types генератором без расширений
в импортах.

## 2. Структура знаменателя

1. **Сцены (93 = 92 view + 1 subview).** `upload.overview.preview#full` —
   единственная выделенная подвид-сцена (вкладка «Весь датасет»); вкладка
   «Типы колонок» — отдельная сцена реестра `upload.overview.tech_table`.
2. **Mixed-секции (86 на 16 сайтах).** Состав секций сверен с фактическими
   компонентами (kind/section_id/title). Находки о расхождении
   `renderer_kind` реестра с фактической разметкой
   (`navigator.upload.passport.groups` — только html_cards;
   `preprocessing.regularity.gap_map` — обе секции recharts_svg) и о
   расходящихся notes («Bar×3», KS) зафиксированы в notes сцен; реестр
   этой поставкой не менялся.
3. **Состояния (state-оси).** `panel_display` (normal/expanded) у 30 view
   ExpandableChartPanel; `display` acf/pacf/table и `max_lags` у корреляции;
   `components` декомпозиции; `overview_tab` превью; `panel_section`/
   `entities_visible`/`panel_contour` у панельных сцен.
4. **Печать.** `print_sections` выводятся из renderer_kind/секций с
   переопределениями (`ih_conditional`, `passport_record`,
   `passport_comparison`).
5. **Статусы.** Демо: FREEZE/PRINT `not_applicable` с причиной (экспорт демо
   запрещён, план §1/SVIS-05). Паспортные сайты: FREEZE `not_applicable`
   (durable-слой снимков/checkpoints), PRINT pending через SVIS-16. Остальные
   68 V01 — все ступени pending. Валидатор требует причину для каждой
   `not_applicable` (`SC_V007`) и запрещает pending у демо (`SC_V025`).
6. **Каталог §8 (23 сценария sc01…sc23).** Каждый сценарий обязан иметь ≥1
   покрытие (`SC_V016`); ссылки покрытия разрешаются в corpus/сцены/матрицу
   (`SC_V015`) или будущие задачи SVIS-00…16/CERT (закрытый список).
7. **Корпус (14 датасетов).** Источники честные: existing_generator
   (`dataset_forecast_monitor.py::generate_series`),
   existing_fixture (`sample_bad_data.csv`, legacy-фикстуры SVIS-01),
   recipe (детерминированные конструкции для будущих RED→GREEN). Recipe не
   может заявлять materialized-артефакты (`SC_V014`); пустое покрытие без
   plan_ref отвергается (`SC_V013`).
8. **Паспортная матрица §5.5 (18 строк pm-01…pm-18).** single×5 стадий
   (включая panel_entry), set (checkpoint / явные refs), compare (checkpoint /
   два refs / историческая пара), reused/unchanged tri-state, partial gaps,
   metadata после reload (F21), профиль, D02≠P01. set/compare не привязаны к
   стадии (`SC_V018`); обязательные строки — `SC_V017`.
9. **Закрытие.** `sceneClosureStatus`: pending любой ступени у любой из 111
   записей приёмки (93 сцены + 18 строк) блокирует `full_closure_allowed`
   (реализуется SVIS-CERT, не этой задачей).

## 3. Паритет и отрицательные сценарии

- 26 кодов `SC_V001…SC_V026`; общий корпус мутаций применяется обоими
  рантаймами: каждая фикстура отвергается ровно ожидаемым набором кодов
  (короткая форма кода в фикстуре — алиас полного имени, целостность
  списка сверяется с `SC_VIOLATION_CODES`).
- Фикстуры — патчи подлинного twin «добросовестного упаковщика»: счётчики и
  версия ядра пересчитываются после мутаций, чтобы код изолировал конкретное
  нарушение; исключения — сами счётчики (`SC_V019`) и версия (`SC_V026`).
- DoD-сценарий: append сцены с несуществующим view_id отвергается
  (`SC_V004`), удалённая сцена вскрывает незакрытый сайт реестра (`SC_V005`);
  неизвестная сцена не расширяет знаменатель молча.
- Runtime-сверка в unittest: `ADAPTER_SPECS` = 68, `export_view_ids()` = 68,
  `static_demo_view_ids()` = 16, паспортные сайты реестра = 8;
  `response_source` сцен совпадает с `source_adapter` реестра (`SC_V022`).
- Inventory version — тот же FNV-1a/64 канон, что у реестра PGV-16
  (`JSON.stringify` ⇄ `json.dumps(separators)`, UTF-8); дрейф TS⇄Python
  ловится `SC_V026`.

## 4. Wire/schema/version, DDL, AUTH-00, CI

- **Runtime/wire:** не меняются. Новые файлы не импортируются
  runtime-путями API/web/renderer (модуль вне barrel index.ts — урок
  DOCLOG-8-UI-FIX); поведение обеих оболочек и print-конвейера идентично.
- **DDL:** не требуется. **Новые HTTP-маршруты:** не требуются (§6 SVIS-00:
  «новые маршруты не ожидаются»).
- **AUTH-00:** новых discovery-surfaces нет; обновлены source fingerprints
  (новые/изменённые файлы через `inventory.py --write`) и `reviewed_sources`
  (дельта в `policy_review.json`); `inventory.py --check` PASS.
- **CI/гейты:** новый default gate `svis-scenes`
  (+ `.github/workflows/svis_scenes.yml`, Ubuntu/Windows), зарегистрирован
  перед `svis-contract` в `GATES`; docstring/`local_gates.md` обновлены.
  Каталоги pgv1314cert не затронуты: новый Jest-файл вне выборки print_jest
  (`packages/ui/print`, `apps/print-renderer/src`, `scripts/pgv07cert`,
  `scripts/pgv08cert`), новый unittest вне pytest SELECTION pgv1314cert.

## 5. Ограничения

- Статусы всех ступеней остаются pending — SVIS-00 строит знаменатель и
  критерии, а не приёмки; ни одна SOURCE/FREEZE/PRINT приёмка этой поставкой
  не заявляется.
- Секции mixed-сайтов зафиксированы по фактическому коду компонентов; их
  печатный перенос — SVIS-10. Расхождения notes реестра — находки, реестр
  не переписывался (решение за SVIS-04/10 при переносе presenters).
- `sceneClosureStatus` — счётчик, а не вердикт: полное закрытие выполняется
  SVIS-CERT по актам; инвентарь не ослабляет PGV-00/16 coverage-оракулы.

## 6. Проверки поставки

- RED→GREEN: Python 27 PASS (после RED на отсутствующем модуле), Jest 25 PASS
  (после RED); общий корпус мутаций, идентичные коды в обоих рантаймах.
- Twin побайтно согласован с `serializeSceneInventory` (глубокое сравнение).
- Гейт локально: `python scripts/local_gates.py --only svis-scenes
  --skip-install` PASS; смежные регрессии — svis-contract, pgv16 coverage,
  printSchema/registry coverage Jest, auth00 unittest/inventory/check_routes.
- Фикс-след TDD-цикла: regex matrix_id допускает дефисы; экспортируемый
  фильтр исключает subview; счётчик не растёт на невалидном статусе; append
  резолвит полный путь; EXPANDABLE-ось добавляется 30 view без дублей.

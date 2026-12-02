# SVIS-08 SOURCE-акт — Источники моделирования и прогнозирования

Задача: `upgrade_science_visual.md` §6 SVIS-08 (зависимости SVIS-04,
SVIS-05 выполнены в 2d6a940/6cb9773). База main@a679a78. Дата:
02.12.2026.

## Покрытие DoD (построчно)

- **«Сравнение: конкретная метрика, направление "лучше"»** —
  `metric_direction_note`/`comparisonSortNote` (обе рантайма,
  корпус: direction_mae…direction_upper_case, sort_note_*); экран:
  data-testid comparison-sort-note («Сортировка: MASE по возрастанию
  (ниже — лучше) · лучшая — первая по порядку из N протестированных
  (цветом не кодируется)»), шапка таблицы «MAE (ниже — лучше)» и т.д.
- **«выбор лучших не кодируется одним цветом»** — Cell-подсветка
  зелёным удалена; Bar один, fill=var(--chart-brand); порядок =
  возрастание MASE; тест wiring «best choice is NOT encoded by a
  single color (order + text)».
- **«условия сопоставимости данных/folds/цели»** —
  `comparison_conditions_lines` из фактических полей пула
  (objective/horizon/n_folds+strategy/evaluation_scale/cohort_id);
  конфликт — «различается по моделям (6 / 12) — условия
  сопоставимости нарушены», legacy — «не заявлена (legacy-ответ)»;
  корпус: conditions_*; экран: comparison-conditions.
- **«неопределённые значения»** — таблица: «—» с title «не определена
  для этой модели (не 0)», data-testid metric-missing; корпус:
  panel_point_display_null/nan (панель), формат ru.
- **«Полные названия доступны постоянно или в сопроводительной
  таблице»** — comparison-names-table: полные model_name без обрезки
  (ось графика сохраняет компактный префикс, полное имя — постоянно
  в таблице и tooltip).
- **«OOF: model/run/fold/origin/horizon, факт и прогноз, границы
  folds»** — `oof_source_lines` (модель (id), folds/стратегия,
  «Горизонт: N шагов (fixed-origin)», objective, границы folds);
  вертикали подписаны `fold N →` (fold_boundary_label; «fold →» при
  отсутствии номера), data-fold-boundaries DOM-факт; корпус:
  oof_lines_*, fold_boundary_*.
- **«не соединять разные выпуски/несопоставимые участки без
  обозначения»** — OOF-ряд одного выпуска; границы folds обозначены;
  сравнение — проверка сопоставимости пула (конфликты названы);
  forecast-мост одной линии документирован §5.3 (продолжение той же
  оси, срез назван).
- **«Forecast: cutoff/origin, history/forecast, модель/horizon,
  уровень и метод интервала»** — forecast-source-note («Модель: … ·
  Срез (cutoff): … · дальше — прогноз · Горизонт: N шагов»),
  cutoff_label выпуска + honest fallback из history.labels;
  forecast-ribbon-note: уровень из фактического alpha_effective
  (аналитический/параметрическая симуляция/адаптер модели/эмпирические
  OOF-квантили) + сырой ci_method («метод выпуска: …»).
- **«реальная лента между lower и upper»** — Area-пара строится
  только из фактических ci_lower/ci_upper (buildRows честные null);
  рендер Area отключён при отсутствии границ; корпус:
  bounds_all/none/partial/missing_only_lower/empty/non_numeric;
  тесты buildRows: отрицательные и пересекающие ноль интервалы
  сохраняются как есть, нули не подставляются.
- **«отсутствие границ»** — «Границы интервала отсутствуют (метод:
  …) — лента не строится»; частичность — «Границы частично
  отсутствуют (K из N шагов) — лента не фабрикуется» (ribbon_*).
- **«Панель: выбранная entity/набор сущностей»** — panel-selection-note
  «Показано сущностей: K из N (выбор пользователя)» (панельная секция
  TsAnalysisForecasting); метки/серии раздельны (переключатель сущностей
  сохранён).
- **«D12/accuracy — vintage факта/прогноза, зрелость горизонтов и
  единицы»** — accuracy-source-note («Метрики — бэктест run… ·
  горизонт H · folds N (метод) · карта от …») +
  accuracy-horizon-maturity (совпадение/≠ «зрелость горизонтов
  различается») из expected_accuracy_source выпуска; отсутствие —
  строк нет; единицы — target_column в источнике, экран не выдумывает
  недекларированные единицы.
- **«Sensitivity и comparison сохраняют фактический выбор
  пользователя»** — выбор сущностей панели отображается; параметры
  веера — постоянный текст (#N: k=v · … → значение (шаг M)); varied
  axes/усечение — прежние факты сохранены.
- **«никакого нового прогноза/fit ради оформления»** — наука не
  вызывалась; все строки из существующих ответов/срезов (producer
  bridge аддитивен, legacy — отсутствие).
- **«bounds не фабрикуются и не подменяются нулями»** — панельная
  подмена `(record.point[index] ?? 0)` устранена; interval_bounds
  считает границей только конечные числа; absent-лента не строится.

## Доказательства

- RED: scripts/svis08/protocols/red_evidence_python.txt
  (ModuleNotFoundError), red_evidence_http.txt (3+3 на отсутствующих
  полях/фактах), red_evidence_jest.txt, red_evidence_jest_wiring.txt
  (Cannot find module слоя).
- GREEN: tests/unit/test_svis08_modeling_meta 46/46 (включая 78
  fixture-случаев корпуса); tests/api/test_svis08_modeling_http 8/8
  (HTTP-аддитивность полного пути до прогноза + producer-мост +
  honest legacy); Jest scientificModelingSource.test.ts + корпус
  (паритет рантаймов), svis08-source-wiring.test.tsx (все DoD-строки
  без наведения); регрессии смежных сьют PASS (BacktestComparison/
  BacktestOof/ForecastChart/ForecastAccuracyPanel/TsAnalysisModeling).
- Роуты: фактическая ASGI-сверка PASS (actual 288 = inventory 288,
  bindings 292, entries 678, added/missing пусты;
  protocols/check_routes_evidence.txt); дельта инвентаря — только
  номера строк evidence и отпечатки изменённых источников (аддитивные
  поля ответов), ни одного нового URL/метода.

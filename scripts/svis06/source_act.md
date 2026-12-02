# SVIS-06 SOURCE-акт — «Валидация» и «Предобработка»

База main@12e0e6e (SVIS-05). Дата: 02.12.2026. Требования плана
`upgrade_science_visual.md` §6 SVIS-06 закрыты построчно; каждая строка
подтверждается конкретным тестом/гейтом. Это SOURCE-акт (экранная
семантика), не FREEZE/PRINT/VM/production сертификация.

## DoD «шкала на экране подписана»

- Единицы признака из доверенного слоя SVIS-02 на конвертах
  variance/smoothing/stationarity/spectral/scaling/feature_generation/
  decomposition и outlier line/histogram/density/boxplot:
  tests/api/test_svis06_units_http.py (UnitsIn*Envelope,
  OutlierChartUnits) — `{"value": None, "reason": "unknown"}` без
  декларации, declared value при декларации.
- Оси variance до/после подписаны единицами и фактом метода;
  распределения variance — подписи осей X до/после:
  packages/ui/components/svis06-source-wiring.test.tsx
  (PreprocessingVarianceOverview), Jest-корпус
  scientificPreprocessingSource.test.ts (axis titles).
- Ось методов стабилизации «Score нестабильности (0–100)» —
  svis06-source-wiring.test.tsx + правка MethodsChart.
- Спектральные оси частоты/периода из факта шага:
  tests/unit/test_svis06_preprocessing_meta.py
  (FrequencyUnitsDeclaration), HTTP
  SpectralEnvelopeUnits, экран — scientificPreprocessingSource.test.ts
  (frequency axis title, period tooltip) + компонент.
- ValidationCheckChart: ось «Нарушений» + строка источника правил
  (svis06-source-wiring.test.tsx ValidationCheckChart).

## DoD «before/after не меняет выборку незаметно»

- Парная выборка: `paired_sample_line` из фактических
  n_observations/missing_count; missing явно назван, не спрятан в 0:
  PairedSampleFacts (Python) + buildPairedSampleLine (Jest) +
  экранная строка variance-paired-sample.
- Различие шкал после преобразования — честные подписи
  (`variance_scale_note`/`scaling_scale_note`, `transformed_units`):
  TransformedUnitsDeclaration/ScaledUnitsDeclaration (Python) +
  buildVarianceScaleNote/buildScalingScaleNote (Jest + fixtures).
- «История не наследует безусловно свойства текущего датасета»:
  степенные/логарифмические шкалы — not_applicable; нормировка —
  dimensionless; отсутствие преобразования — None (не выдумка).

## DoD «примеры не выдаются за полный список»

- EXAMPLES_NOTE/buildExamplesCaption (cap backend head(5) уникальных):
  scientificValidationSource.test.ts + fixtures; экран
  PreprocessingMissingOverview — «Строки (до 5 уникальных): …» с
  title-подсказкой.

## DoD «matrices не смешивают 0 и NA»

- Матрица покрытия пропусков: отсутствующий ключ бина — NA
  (нейтральная рамка + «нет данных»), 0 — настоящий ноль:
  buildMissingShareCell (Jest) + shareCell в
  PreprocessingMissingVisualizations; корреляция индикаторов
  (null/0 уже различены) сохранена и покрыта прежними тестами.
- ValidationTypeMatrix: violations «—» при не рассчитанных —
  прежнее честное поведение сохранено (режим профиля назван).

## DoD «проверки: имя правила/порога, знаменатель, status vs
не применимо/неизвестно»

- Строка источника правил/порога: buildCheckRuleLine (закрытый набор
  system/template/session/not_applicable + mode + status_reason,
  неизвестный токен не маскируется): ValidationCheckMetaProbe
  (Jest/fixtures) + экран ValidationCheckChart/
  ValidationRangeOverview (range-rule-line).
- Знаменатель: buildDenominatorLine («пропуски не считаются
  нарушениями» — контракт engine.py notna().sum()):
  scientificValidationSource.test.ts + экран range-denominator-line.
- Status vs не применимо/неизвестно: не_required/disabled/needs_rule
  различены в закрытом наборе; skipped/pending состояния графика
  сохранены прежними контрактными тестами ValidationCheckChart.

## DoD «оси, спектральные единицы/частоты, окна и исключения по
фактическому результату»

- frequency/period units: фактический frequency-алиас/order_source
  (FrequencyUnitsDeclaration, disambiguation min/M, якоря W-SUN/
  QE-DEC/YS-JAN, честный unknown);
- окно скользящей σ — фактический rolling_window диагностики
  (RollingWindowFact + экран variance-rolling-window);
- исключения выборки: missing_count назван явно (PairedSampleFacts),
  LTTB-подписи выбросов сохранены прежними тестами
  PreprocessingOutliersVisualizations (15/15).

## DoD «состав данных сверяется с backend result»

- Producer-адаптеры переносят unit-факты в frozen срезы:
  ProducersTransferUnits (Python) + FreezeBridgeAcceptsEnvelopeUnits
  (HTTP); legacy-конверты без поля — отсутствие, не фабрикация.
- Фикстуры-корпуса валидируются РЕАЛЬНЫМИ функциями presenter-слоёв
  (Jest), Python-модуль гвардит те же строки: расхождение фикстуры с
  реализацией роняет тест.

## Границы акта (честные)

- Это SOURCE (экран + response metadata + producer transfer): печатная
  композиция осей/легенд V01 этих семейств — SVIS-10/11; пиксельные
  приёмки — VM/native гейты SVIS-12/13 (Chromium в песочнице
  недоступен — ProcessSingleton EPERM; DOM-пробы в jsdom с явными
  размерами).
- EDA-семейство и задачи — SVIS-07; паспорта — SVIS-16; UI-поверхность
  ручного описания единиц — отдельная поставка.
- «Production certified» не заявляется; локальные прогоны не являются
  подтверждением deployment.

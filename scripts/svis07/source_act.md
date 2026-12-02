# SVIS-07 SOURCE-акт — «EDA/IH и задачи»

База main@91b59e0 (SVIS-06). Дата: 02.12.2026. Требования плана
`upgrade_science_visual.md` §6 SVIS-07 закрыты построчно; каждая строка
подтверждается конкретным тестом/гейтом. Это SOURCE-акт (экранная
семантика), не статистическая сертификация алгоритмов, не FREEZE/PRINT/
VM/production сертификация.

## «ACF/PACF: вид, лаг и его единица, bounds/alpha/method, число
   наблюдений; убрать захардкоженные 95%. Выбранная вкладка имеет
   собственную identity»

- Захардкоженные «95%» убраны; уровень ДИ из фактического alpha
  (0.01→99%, 0.025→97,5%): tests/unit/test_svis07_eda_meta.py
  (CiLevelPercent) + fixtures corpus (ci_level_*) +
  scientificEdaSource.test.ts (уровень ДИ из фактического alpha) +
  экран svis07-eda-source-wiring.test.tsx (honest CI level without
  hardcoded 95%: «уровень 99%», отсутствие «95%»).
- Вид/метод/границы — факты движка (acf_method=fft, pacf_method=ywm,
  ci_basis=statsmodels_confint): tests/api/test_svis07_eda_http.py
  (CorrelationEnvelopeFacts.test_engine_method_facts_present) + строка
  метода на экране (eda-ci-line: «Метод: ACF (FFT) · PACF (ywm) …»).
- Лаг и его единица из фактического order_source (шаг сетки D /
  нерегулярная сетка / порядок строк): LagUnitLine (Python) +
  buildLagUnitLine (Jest/fixtures) + экран eda-lag-line.
- Число наблюдений и пропуски: n_observations/missing_count переносятся
  в frozen срез (ProducerBridgeTransfersFacts.test_acf_pacf_frozen_
  target_carries_facts).
- Вкладка — собственная identity: тест «selected tab keeps own
  identity» (ACF активна — PACF не отрисована; переключение меняет
  панель), aria-метки «График ACF/PACF для {column}», заголовки панелей
  различны (прецедентSVIS-00: подвид display acf/pacf/table —
  собственные сцены инвентаря).

## «IH: точные Y/X, категории/бины/знаменатели, пропуски, estimator и
   ограничения; условная карта и таблицы сверяются с числовым
   результатом полностью»

- Estimator/baseline/FDR — факты ответа строкой в шапке:
  IhEnvelopeFacts.test_estimator_facts_present + ih-estimator-line
  (экран) + ih_estimator_line (Python/Jest/fixtures).
- Знаменатели условной карты (counts строк через reindex): ProducerBridge
  test_ih_frozen_target_carries_facts + conditional-denominator
  (Python/Jest) + экран ih-conditional-denominator («40 · 3»; legacy —
  «не передан», не выдумка).
- Пропуски названы явно: NaN-бин «Пропуски (NA)» (conditional_missing_bins;
  ih_missing_bin_label; экран: «Пропуски (NA)», отсутствие «nan» в DOM).
- Y/X точные: факты цели (target_bins/цель: N бинов) и фактора
  (conditional_feature) — шапка/карта из одного ответа; таблицы
  результатов/метрик — значения producer'а без пересчёта (обычные
  паритеты прежних тестов сохранены).

## «Seasonality/structural breaks/feature selection/test distributions:
   ось времени/периода, p-value vs statistic, пороги/метод,
   correlation vs importance не смешиваются»

- Сезонность: фазовые границы из факта базиса (±1,96·SE):
  SeasonalityEnvelopeFacts.test_phase_ci_basis_and_units_xor + фазовый
  экран (eda-phase-bounds-line, отсутствие «Верхняя 95% граница»);
  value-единицы осей — доверенный слой SVIS-02 (units-конверт, экран
  eda-seasonality-units); печатная ось спектра — «Частота, циклов/
  наблюдение» (CHART_AXES).
- Структурные сдвиги: строка метода (PELT/штраф ×N, CUSUM 5%, поправка
  Холма при α) — StructuralEnvelopeFacts.test_holm_and_cusum_level_facts
  + экран eda-structural-method-line; p-value vs statistic — столбец
  «Статистика Чоу» рядом с p после Холма (экран-тест «candidates table
  shows Chow statistic»); ось — порядковый номер наблюдения (метки
  осей Regimes/CUSUM/Sensitivity); value-единица оси ряда — units.
- Отбор признаков: ассоциация ≠ причинность — константа слоя на
  вкладке «Связь с Y» (eda-association-note); Granger —
  «доказательность предсказания во времени»; знаковый домен матрицы
  подписан; пороги α/|r|/VIF — контролы шапки (факты параметров);
  granger_fdr_method=fdr_bh — FeatureSelectionFdrFact.
- Тестовые распределения: p-экстремумы как явные границы
  (format_p_value; таблица тестов — «<0,0001», не «0»); statistic
  рядом с p/adjusted p (таблица TestsView); факт подстройки бинов
  («Интервалов: 12 (запрошено 20)»); оси гистограммы подписаны
  (интервал значения + число наблюдений); печатные оси CHART_AXES
  исправлены на содержание chart-секции (гистограмма, не «Тест/p»).
- Стационарность: p-экстремумы честно (таблица тестов); value-единицы
  рядов/σ (units-конверт, eda-stationarity-units); ось — порядковый
  номер (метка точки — дата); KPSS-клэмп сохранён (прежний тест).

## «Fold-важность: метод, усреднение и число folds, единица/нормировка,
   uncertainty только при наличии расчёта. Корреляция/importance не
   подписываются доказанной причинностью»

- Метод/усреднение/число folds/единица — факты available-метода
  (importance_source/aggregation/share_normalization + provenance.n_folds):
  FoldImportanceFacts.test_available_method_carries_facts + экран
  causes-fold-method-line («MDI … по 3 fold(ам) · единица — доля»).
- not_computed не фабрикует facts: test_method_payload_carries_facts
  (честный gap §9.1).
- Uncertainty НЕ рисуется: разброс движком не вычисляется — честное
  отсутствие (отсутствие строки разброса в компоненте; в срезе нет
  выдуманных σ/интервалов).
- Не причинность: FOLD_IMPORTANCE_NOT_CAUSAL на экране
  (causes-not-causal-note) + константный тест.

## DoD-пробы

- alpha≠0.05: ci_level 99%/90%/97,5% (fixtures ci_level_*; экран-тест
  «уровень 99%»).
- Отрицательная корреляция: знаковый домен матрицы отбора подписан
  («Домен −1…1; синий — положительная, красный — отрицательная»); pearson
  −0.45 в фикстуре wiring-теста рендерится без подмены цвета.
- NA: NaN-бин карты IH «Пропуски (NA)»; null-VIF «не рассчитан»
  исключён из графика с явным счётчиком «не показан(ы) (не 0)»; p=null →
  «—».
- p-value extremes: 1e-300/0.0 → «<0,0001»; 0.999999 → «≥0,9999»
  (fixtures p_extreme_*; экран-тесты распределения и отбора).
- Multivariate matrix: корреляционная матрица отбора — та же форма
  {row,column,pearson,spearman} из ответа (паритет прежних тестов);
  диагональ/симметрия не переписываются экраном.
- Active subview: вкладки корреляции/IH/сезонности/структурных сдвигов —
  собственные identity (fireEvent-тесты переключения).

## Честные границы

- Это SOURCE-акт: экранная семантика источников. Полная статистическая
  сертификация алгоритмов (ACF/PACF/KPSS/PELT/MI) по виду графика не
  заявляется (DoD §6 SVIS-07).
- FREEZE-мост/печатная композиция/пагинация — SVIS-09/10/11; паспортные
  сцены — SVIS-16; пиксельные приёмки — VM/native SVIS-12/13.
- Recharts Tooltip остаётся дополнительным источником: все ключевые
  подписи уровня/метода/знаменателей/NA видны без наведения (§5.4).

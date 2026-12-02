// packages/ui/lib/scientificModelingSource.test.ts
//
// SVIS-08 — presenter-слой pgv.scientific_modeling_source/1: честные
// подписи источников моделирования и прогнозирования из фактических
// данных producer'а (план upgrade_science_visual.md §6 SVIS-08).
//
// Фиксируется:
//  - направление «лучше» — явная строка из факта метрики (unknown — null);
//  - условия сопоставимости сравнения из фактических полей пула
//    (расхождение — «условия сопоставимости нарушены», legacy — «не
//    заявлено»); сортировка выражена текстом, НЕ цветом;
//  - OOF: строки источника (модель/folds/horizon/fixed-origin), границы
//    folds названы, absence — честное отсутствие строки;
//  - forecast: срез (cutoff) — последняя фактическая метка; сводка границ
//    из ФАКТИЧЕСКИХ точек (None не считается имеющимся); подпись ленты —
//    полная/отсутствующая («лента не строится»)/частичная («лента не
//    фабрикуется»);
//  - панель: выбор сущностей (K из N); отсутствующая точка — «—», не 0;
//  - ожидаемая точность: винтаж метрик из expected_accuracy_source,
//    зрелость горизонтов (совпадение/различие); отсутствие — null;
//  - sensitivity: параметры комбинации — постоянный текст.
//
// Функции чистые, детерминированные, без состояния/времени/сети.
// Зеркало backend-строк гвардится корпусом
// scripts/svis08/fixtures/modeling_source_fixtures.json (общий корпус с
// tests/unit/test_svis08_modeling_meta.py) и HTTP-тестом
// tests/api/test_svis08_modeling_http.py.

import {
  accuracySourceLine,
  comparisonConditionsLines,
  comparisonSortNote,
  foldBoundaryLabel,
  forecastCutoffLine,
  horizonMaturityNote,
  intervalBoundsSummary,
  intervalRibbonNote,
  LOWER_IS_BETTER_METRICS,
  metricDirectionNote,
  oofSourceLines,
  panelPointDisplay,
  panelSelectionNote,
  sensitivityParamsText,
  SP_MODELING_SOURCE_VERSION,
  SVIS08_PGV_TASK,
} from "./scientificModelingSource";
import fixturesCorpus from "../../../scripts/svis08/fixtures/modeling_source_fixtures.json";

// Отображение python-имён корпуса на TS-функции слоя (паритет рантаймов).
const FIXTURE_FUNCTIONS: Record<
  string,
  (...args: unknown[]) => unknown
> = {
  metric_direction_note: metricDirectionNote as unknown as (...args: unknown[]) => unknown,
  comparison_sort_note: comparisonSortNote as unknown as (...args: unknown[]) => unknown,
  comparison_conditions_lines: comparisonConditionsLines as unknown as (...args: unknown[]) => unknown,
  oof_source_lines: oofSourceLines as unknown as (...args: unknown[]) => unknown,
  fold_boundary_label: foldBoundaryLabel as unknown as (...args: unknown[]) => unknown,
  forecast_cutoff_line: forecastCutoffLine as unknown as (...args: unknown[]) => unknown,
  interval_bounds_summary: intervalBoundsSummary as unknown as (...args: unknown[]) => unknown,
  interval_ribbon_note: intervalRibbonNote as unknown as (...args: unknown[]) => unknown,
  panel_selection_note: panelSelectionNote as unknown as (...args: unknown[]) => unknown,
  panel_point_display: panelPointDisplay as unknown as (...args: unknown[]) => unknown,
  accuracy_source_line: accuracySourceLine as unknown as (...args: unknown[]) => unknown,
  horizon_maturity_note: horizonMaturityNote as unknown as (...args: unknown[]) => unknown,
  sensitivity_params_text: sensitivityParamsText as unknown as (...args: unknown[]) => unknown,
};

describe("SVIS-08: общий корпус фикстур (паритет рантаймов)", () => {
  it("corpus identity pinned", () => {
    expect(fixturesCorpus.version).toBe("pgv.scientific_modeling_source/1");
    expect(fixturesCorpus.task).toBe("SVIS-08");
    expect(fixturesCorpus.cases.length).toBeGreaterThanOrEqual(60);
  });

  it.each(fixturesCorpus.cases.map((c) => [c.name, c.function, c.args, c.expected]))(
    "fixture %s",
    (_name, functionName, args, expected) => {
      const fn = FIXTURE_FUNCTIONS[functionName as string];
      expect(fn).toBeDefined();
      expect(fn(...(args as unknown[]))).toEqual(expected);
    },
  );

  it("corpus functions all mapped (no silent drift)", () => {
    const used = new Set(fixturesCorpus.cases.map((c) => c.function as string));
    expect(used).toEqual(new Set(Object.keys(FIXTURE_FUNCTIONS)));
  });
});

describe("SVIS-08: контракт слоя", () => {
  it("version and task are pinned", () => {
    expect(SP_MODELING_SOURCE_VERSION).toBe("pgv.scientific_modeling_source/1");
    expect(SVIS08_PGV_TASK).toBe("SVIS-08");
  });

  it("lower-is-better catalog is explicit", () => {
    expect(LOWER_IS_BETTER_METRICS).toEqual([
      "mae", "rmse", "mse", "mape", "mase", "smape", "rmsse",
    ]);
  });
});

describe("SVIS-08: направление метрики — явная строка (не цвет)", () => {
  it("known metrics lower is better", () => {
    for (const metric of ["mae", "rmse", "mse", "mape", "mase", "smape", "rmsse"]) {
      expect(metricDirectionNote(metric)).toBe("ниже — лучше");
    }
    expect(metricDirectionNote("RMSE")).toBe("ниже — лучше");
  });

  it("unknown metric honest null", () => {
    expect(metricDirectionNote("r2")).toBeNull();
    expect(metricDirectionNote(null)).toBeNull();
    expect(metricDirectionNote(undefined)).toBeNull();
  });
});

describe("SVIS-08: сравнение — условия сопоставимости", () => {
  it("consistent pool produces condition lines", () => {
    const pool = [
      { objective: "level_forecast", horizon: 6, n_folds: 5, strategy: "expanding", cohort_id: "c1", preprocessing: { evaluation_scale: "level" } },
      { objective: "level_forecast", horizon: 6, n_folds: 5, strategy: "expanding", cohort_id: "c1", preprocessing: { evaluation_scale: "level" } },
    ];
    expect(comparisonConditionsLines(pool)).toEqual([
      "Цель (objective): level_forecast",
      "Горизонт: 6 шагов",
      "Folds: 5 (стратегия expanding)",
      "Шкала оценки: level",
      "Cohort: c1",
    ]);
  });

  it("horizon conflict named explicitly", () => {
    const pool = [
      { objective: "level_forecast", horizon: 6 },
      { objective: "level_forecast", horizon: 12 },
    ];
    expect(comparisonConditionsLines(pool)).toContain(
      "Горизонт: различается по моделям (6 / 12) — условия сопоставимости нарушены",
    );
  });

  it("legacy absence not fabricated", () => {
    const lines = comparisonConditionsLines([{ model_id: "m1" }, { model_id: "m2" }]);
    expect(lines).toContain("Цель (objective): не заявлена (legacy-ответ)");
  });

  it("empty pool honest empty", () => {
    expect(comparisonConditionsLines([])).toEqual([]);
  });

  it("sort note expresses order as text", () => {
    expect(comparisonSortNote("mase")).toBe("Сортировка: MASE по возрастанию (ниже — лучше)");
    expect(comparisonSortNote("rmse")).toBe("Сортировка: RMSE по возрастанию (ниже — лучше)");
    expect(comparisonSortNote("r2")).toBeNull();
  });
});

describe("SVIS-08: OOF — источник и границы folds", () => {
  it("full source lines", () => {
    expect(oofSourceLines({
      model_id: "arima", model_name: "ARIMA(1,1,1)", n_folds: 5,
      horizon: 6, objective: "level_forecast", strategy: "expanding",
    })).toEqual([
      "Модель: ARIMA(1,1,1) (arima)",
      "Folds: 5 · стратегия expanding",
      "Горизонт: 6 шагов (fixed-origin)",
      "Objective: level_forecast",
      "Пунктирные вертикали — границы folds (test_start)",
    ]);
  });

  it("legacy absence honest", () => {
    expect(oofSourceLines({})).toEqual([
      "Пунктирные вертикали — границы folds (test_start)",
    ]);
  });

  it("boundary label with honest missing fold", () => {
    expect(foldBoundaryLabel({ fold: 2 })).toBe("fold 2 →");
    expect(foldBoundaryLabel({})).toBe("fold →");
  });
});

describe("SVIS-08: forecast — срез и честная лента интервала", () => {
  it("cutoff from last history label", () => {
    expect(forecastCutoffLine({ history: { labels: ["2026-01-31", "2026-03-31"] } })).toBe(
      "Срез (cutoff): 2026-03-31 · дальше — прогноз",
    );
    expect(forecastCutoffLine({})).toBeNull();
    expect(forecastCutoffLine({ history: { labels: [] } })).toBeNull();
  });

  it("bounds summary counts only actual numeric bounds", () => {
    expect(intervalBoundsSummary([
      { ci_lower: 1, ci_upper: 2 },
      { ci_lower: null, ci_upper: null },
    ])).toEqual({ n_points: 2, n_with_bounds: 1, n_missing_bounds: 1 });
    expect(intervalBoundsSummary([])).toEqual({ n_points: 0, n_with_bounds: 0, n_missing_bounds: 0 });
    expect(intervalBoundsSummary([{ ci_lower: "1", ci_upper: "2" }])).toEqual({
      n_points: 1, n_with_bounds: 0, n_missing_bounds: 1,
    });
  });

  it("ribbon note: full / absent / partial / none honestly", () => {
    expect(intervalRibbonNote("analytic", 0.05, { n_points: 4, n_with_bounds: 4, n_missing_bounds: 0 })).toBe(
      "Лента — интервал (95%, метод: аналитический)",
    );
    expect(intervalRibbonNote("native_adapter", 0.05, { n_points: 4, n_with_bounds: 0, n_missing_bounds: 4 })).toBe(
      "Границы интервала отсутствуют (метод: адаптер модели) — лента не строится",
    );
    expect(intervalRibbonNote("analytic", 0.05, { n_points: 6, n_with_bounds: 3, n_missing_bounds: 3 })).toBe(
      "Границы частично отсутствуют (3 из 6 шагов) — лента не фабрикуется",
    );
    expect(intervalRibbonNote("analytic", 0.05, { n_points: 0, n_with_bounds: 0, n_missing_bounds: 0 })).toBeNull();
  });
});

describe("SVIS-08: панель — выбор сущностей и честная точка", () => {
  it("selection note", () => {
    expect(panelSelectionNote(3, 12)).toBe("Показано сущностей: 3 из 12 (выбор пользователя)");
    expect(panelSelectionNote(0, 0)).toBeNull();
  });

  it("missing point is dash, not zero", () => {
    expect(panelPointDisplay(null)).toBe("—");
    expect(panelPointDisplay(Number.NaN)).toBe("—");
    expect(panelPointDisplay(5)).toBe("5,00");
    expect(panelPointDisplay(-2.455)).toBe("-2,46");
  });
});

describe("SVIS-08: ожидаемая точность — винтаж и зрелость горизонтов", () => {
  it("source line from expected_accuracy_source", () => {
    expect(accuracySourceLine({
      expected_accuracy_source: {
        backtest_run_id: "run-abc", backtest_horizon: 6, n_folds: 5,
        validation_method: "expanding", card_created_at: "2026-12-01T10:00:00+00:00",
      },
    })).toBe(
      "Метрики — бэктест run-abc · горизонт 6 · folds 5 (expanding) · карта от 2026-12-01T10:00:00+00:00",
    );
    expect(accuracySourceLine({})).toBeNull();
    expect(accuracySourceLine({ expected_accuracy_source: {} })).toBeNull();
  });

  it("horizon maturity match and mismatch named", () => {
    expect(horizonMaturityNote({ backtest_horizon: 6 }, 6)).toBe(
      "Горизонт бэктеста совпадает с горизонтом прогноза (6)",
    );
    expect(horizonMaturityNote({ backtest_horizon: 6 }, 12)).toBe(
      "Горизонт бэктеста 6 ≠ горизонту прогноза 12 — зрелость горизонтов различается",
    );
    expect(horizonMaturityNote({}, 12)).toBeNull();
    expect(horizonMaturityNote(null, 12)).toBeNull();
  });
});

describe("SVIS-08: sensitivity — параметры как постоянный текст", () => {
  it("deterministic sorted key order", () => {
    expect(sensitivityParamsText({ seasonal_period: 12, trend: "add" })).toBe(
      'seasonal_period=12 · trend="add"',
    );
    expect(sensitivityParamsText({})).toBe("");
    expect(sensitivityParamsText({ alpha: null })).toBe("alpha=null");
  });
});

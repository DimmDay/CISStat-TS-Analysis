// packages/ui/components/svis08-source-wiring.test.tsx
//
// SVIS-08 — экранное подключение honest-строк источников моделирования
// и прогнозирования (DoD: «выбор лучших не кодируется одним цветом»,
// «полные названия доступны постоянно», «границы folds», «cutoff/origin»,
// «реальная лента между lower и upper», «bounds не фабрикуются и не
// подменяются нулями», «vintage факта/прогноза, зрелость горизонтов»).
// Каждый тест рендерит фактический компонент с фактами producer'а и
// проверяет честные строки экрана без наведения (§5.4).

import "@testing-library/jest-dom";
import { render, screen, within } from "@testing-library/react";

import { BacktestComparisonChart } from "./BacktestComparisonChart";
import { BacktestOofChart } from "./BacktestOofChart";
import { ForecastChart, buildRows } from "./ForecastChart";
import { ForecastAccuracyPanel } from "./ForecastAccuracyPanel";
import { buildPanelTableRows } from "./TsAnalysisForecasting";
import type { BacktestResponse, BacktestPredictionPoint } from "../lib/modeling";
import type { ForecastRun } from "../lib/forecasting";

const BT = (overrides: Partial<BacktestResponse> & { model_id: string; model_name: string }): BacktestResponse => ({
  family_id: "baselines",
  metrics: { mae: 2.5, rmse: 3.1, mape: 4.2, mase: 1.1, weighted_score: null },
  n_train: 80,
  n_test: 16,
  train_ratio: 0.83,
  duration_ms: 120,
  objective: "level_forecast",
  horizon: 6,
  n_folds: 5,
  strategy: "expanding",
  cohort_id: "cohort-1",
  ...overrides,
});

const OOF_POINTS: BacktestPredictionPoint[] = [
  { fold: 1, horizon_step: 1, index: 80, label: "2025-09-01", actual: 10.0, predicted: 10.4, residual: 0.4 },
  { fold: 1, horizon_step: 2, index: 81, label: "2025-10-01", actual: 10.2, predicted: 10.4, residual: 0.2 },
  { fold: 2, horizon_step: 1, index: 82, label: "2025-11-01", actual: 10.6, predicted: 10.2, residual: -0.4 },
  { fold: 2, horizon_step: 2, index: 83, label: "2025-12-01", actual: 10.8, predicted: 10.2, residual: -0.6 },
];

const FORECAST_RUN: ForecastRun = {
  forecast_id: "f-00000001",
  model_card_id: "card-00000001",
  model_id: "naive",
  model_name: "Наивный сезонный",
  generated_at: "2026-12-02T10:00:00+00:00",
  horizon: 2,
  alpha: 0.05,
  alpha_effective: 0.05,
  alpha_source: "platform_default",
  ci_method: "analytic",
  points: [
    { step: 1, date: "2026-01-31", value: 131.0, ci_lower: 128.0, ci_upper: 134.0, is_anomalous: false },
    { step: 2, date: "2026-02-28", value: 131.4, ci_lower: 127.0, ci_upper: 135.8, is_anomalous: false },
  ],
  history: { labels: ["2025-11-30", "2025-12-31"], values: [129.0, 130.5] },
  expected_accuracy: { mae: 2.5, rmse: 3.1, mape: 4.2, mase: 1.1, mse: 9.61 },
  prediction_interval_coverage: 0.95,
  warnings: [],
  trace_events: [],
  lineage: {},
  sensitivity: null,
};

describe("SVIS-08: сравнение бэктестов — направление/условия/полнота имён", () => {
  it("best choice is NOT encoded by a single color (order + text)", () => {
    // jsdom не рендерит SVG recharts: правило «цветом не кодируется»
    // проверяется постоянным текстом (§5.4) и отсутствием прежней
    // подсветки var(--status-success) в DOM.
    const { container } = render(
      <BacktestComparisonChart
        backtestResults={{
          naive: BT({ model_id: "naive", model_name: "Наивный сезонный", metrics: { mae: 2.5, rmse: 3.1, mape: 4.2, mase: 1.1, weighted_score: null } }),
          ets: BT({ model_id: "ets", model_name: "ETS (A,N,A)", metrics: { mae: 2.7, rmse: 3.4, mape: 5.1, mase: 1.3, weighted_score: null } }),
        }}
      />,
    );
    expect(screen.getByTestId("comparison-sort-note")).toHaveTextContent(
      "лучшая — первая по порядку",
    );
    expect(screen.getByTestId("comparison-sort-note")).toHaveTextContent(
      "цветом не кодируется",
    );
    const greenElements = container.querySelectorAll("[fill='var(--status-success)']");
    expect(greenElements.length).toBe(0);
  });

  it("sort direction and comparability conditions visible without hover", () => {
    render(
      <BacktestComparisonChart
        backtestResults={{
          naive: BT({ model_id: "naive", model_name: "Наивный сезонный" }),
          ets: BT({ model_id: "ets", model_name: "ETS (A,N,A)" }),
        }}
      />,
    );
    expect(screen.getByTestId("comparison-sort-note")).toHaveTextContent(
      "Сортировка: MASE по возрастанию (ниже — лучше)",
    );
    expect(screen.getByTestId("comparison-conditions")).toHaveTextContent(
      "Цель (objective): level_forecast",
    );
    expect(screen.getByTestId("comparison-conditions")).toHaveTextContent(
      "Горизонт: 6 шагов",
    );
    expect(screen.getByTestId("comparison-conditions")).toHaveTextContent(
      "Folds: 5 (стратегия expanding)",
    );
  });

  it("companion table shows FULL names and all metrics honestly", () => {
    render(
      <BacktestComparisonChart
        backtestResults={{
          naive: BT({ model_id: "naive", model_name: "Наивный сезонный (seasonal naive, m=12)" }),
          ets: BT({
            model_id: "ets", model_name: "ETS (A,N,A) — экспоненциальное сглаживание с трендом",
            metrics: { mae: 2.7, rmse: 3.4, mape: null, mase: null, weighted_score: null },
          }),
        }}
      />,
    );
    const table = screen.getByTestId("comparison-names-table");
    // Полные названия НЕ обрезаны (DoD «полные названия доступны постоянно»).
    expect(within(table).getByText("Наивный сезонный (seasonal naive, m=12)")).toBeInTheDocument();
    expect(within(table).getByText("ETS (A,N,A) — экспоненциальное сглаживание с трендом")).toBeInTheDocument();
    // Неопределённая метрика — честная «—» с причиной, не число и не 0.
    expect(screen.getAllByTestId("metric-missing").length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByTestId("metric-missing")[0]).toHaveTextContent("—");
  });

  it("empty pool keeps the honest placeholder", () => {
    render(<BacktestComparisonChart backtestResults={{}} />);
    expect(screen.getByText(/Запустите бэктест хотя бы для одной модели/)).toBeInTheDocument();
  });
});

describe("SVIS-08: OOF — границы folds и строки источника", () => {
  it("fold boundaries labeled with fold number (DOM fact)", () => {
    // jsdom не рендерит SVG recharts: метки границ проверяются
    // DOM-фактом data-fold-boundaries (дублируют подписи вертикалей).
    const result = BT({ model_id: "naive", model_name: "Наивный сезонный" });
    result.oof_predictions = OOF_POINTS;
    const { container } = render(<BacktestOofChart result={result} />);
    const boundaries = container.querySelector("[data-fold-boundaries]");
    expect(boundaries).not.toBeNull();
    const labels = (boundaries?.getAttribute("data-fold-boundaries") ?? "").split(" | ");
    expect(labels).toContain("fold 2 →");
    expect(labels.length).toBe(2);
  });

  it("source lines visible without hover", () => {
    const result = BT({ model_id: "naive", model_name: "Наивный сезонный" });
    result.oof_predictions = OOF_POINTS;
    render(<BacktestOofChart result={result} />);
    const note = screen.getByTestId("oof-source-note");
    expect(note).toHaveTextContent("Модель: Наивный сезонный (naive)");
    expect(note).toHaveTextContent("Folds: 5");
    expect(note).toHaveTextContent("Горизонт: 6 шагов (fixed-origin)");
    expect(note).toHaveTextContent("Пунктирные вертикали — границы folds (test_start)");
  });

  it("legacy backtest without folds facts keeps honest boundary line only", () => {
    const result = BT({ model_id: "naive", model_name: "Наивный сезонный" });
    delete (result as Partial<BacktestResponse>).n_folds;
    delete (result as Partial<BacktestResponse>).horizon;
    result.oof_predictions = OOF_POINTS;
    render(<BacktestOofChart result={result} />);
    const note = screen.getByTestId("oof-source-note");
    expect(note).toHaveTextContent("Пунктирные вертикали — границы folds (test_start)");
    expect(note).not.toHaveTextContent("Горизонт:");
  });
});

describe("SVIS-08: прогноз — срез и честная лента", () => {
  it("cutoff and model visible in caption", () => {
    render(<ForecastChart run={FORECAST_RUN} />);
    const note = screen.getByTestId("forecast-source-note");
    expect(note).toHaveTextContent("Модель: Наивный сезонный");
    expect(note).toHaveTextContent("Срез (cutoff): 2025-12-31");
    expect(note).toHaveTextContent("Горизонт: 2 шагов");
  });

  it("ribbon honest with full bounds (level from actual alpha)", () => {
    render(<ForecastChart run={FORECAST_RUN} />);
    expect(screen.getByTestId("forecast-ribbon-note")).toHaveTextContent(
      "Лента — интервал (95%, метод: аналитический)",
    );
  });

  it("ribbon absent when bounds missing — band NOT fabricated", () => {
    const run: ForecastRun = {
      ...FORECAST_RUN,
      ci_method: "native_adapter",
      points: [
        { step: 1, date: "2026-01-31", value: 131.0, ci_lower: null as unknown as number, ci_upper: null as unknown as number, is_anomalous: false },
        { step: 2, date: "2026-02-28", value: 131.4, ci_lower: null as unknown as number, ci_upper: null as unknown as number, is_anomalous: false },
      ],
    };
    const { container } = render(<ForecastChart run={run} />);
    expect(screen.getByTestId("forecast-ribbon-note")).toHaveTextContent(
      "Границы интервала отсутствуют (метод: адаптер модели) — лента не строится",
    );
    expect(container.querySelector(".recharts-area")).toBeNull();
  });

  it("buildRows does not fabricate zeros for missing bounds", () => {
    const run: ForecastRun = {
      ...FORECAST_RUN,
      points: [
        { step: 1, date: "2026-01-31", value: 131.0, ci_lower: null as unknown as number, ci_upper: null as unknown as number, is_anomalous: false },
      ],
    };
    const rows = buildRows(run);
    const forecastRow = rows.find((row) => row.x === "2026-01-31");
    expect(forecastRow?.ci_lower).toBeNull();
    expect(forecastRow?.ci_upper).toBeNull();
    expect(forecastRow?.forecast).toBe(131.0);
  });

  it("buildRows keeps negative and zero-crossing intervals real", () => {
    const run: ForecastRun = {
      ...FORECAST_RUN,
      points: [
        { step: 1, date: "2026-01-31", value: -3.0, ci_lower: -6.0, ci_upper: -1.0, is_anomalous: false },
        { step: 2, date: "2026-02-28", value: 0.5, ci_lower: -2.0, ci_upper: 3.0, is_anomalous: false },
      ],
    };
    const rows = buildRows(run);
    const first = rows.find((row) => row.x === "2026-01-31");
    expect(first?.ci_lower).toBe(-6.0);
    expect(first?.ci_upper).toBe(-1.0);
    const second = rows.find((row) => row.x === "2026-02-28");
    expect(second?.ci_lower).toBe(-2.0);
    expect(second?.ci_upper).toBe(3.0);
  });
});

describe("SVIS-08: ожидаемая точность — винтаж и зрелость горизонтов", () => {
  it("vintage line from expected_accuracy_source", () => {
    const run: ForecastRun = {
      ...FORECAST_RUN,
      expected_accuracy_source: {
        source: "model_card_performance_backtest",
        backtest_run_id: "run-abc",
        backtest_horizon: 2,
        n_folds: 2,
        validation_method: "expanding",
        card_created_at: "2026-12-01T10:00:00+00:00",
      },
    };
    render(<ForecastAccuracyPanel run={run} />);
    expect(screen.getByTestId("accuracy-source-note")).toHaveTextContent(
      "Метрики — бэктест run-abc · горизонт 2 · folds 2 (expanding)",
    );
    expect(screen.getByTestId("accuracy-horizon-maturity")).toHaveTextContent(
      "Горизонт бэктеста совпадает с горизонтом прогноза (2)",
    );
  });

  it("mismatched horizon maturity named honestly", () => {
    const run: ForecastRun = {
      ...FORECAST_RUN,
      horizon: 12,
      expected_accuracy_source: {
        source: "model_card_performance_backtest",
        backtest_horizon: 6,
      },
    };
    render(<ForecastAccuracyPanel run={run} />);
    expect(screen.getByTestId("accuracy-horizon-maturity")).toHaveTextContent(
      "Горизонт бэктеста 6 ≠ горизонту прогноза 12",
    );
  });

  it("absence of source is honest (no fabricated vintage)", () => {
    render(<ForecastAccuracyPanel run={FORECAST_RUN} />);
    expect(screen.queryByTestId("accuracy-source-note")).toBeNull();
    expect(screen.queryByTestId("accuracy-horizon-maturity")).toBeNull();
  });
});

describe("SVIS-08: панель — выбор сущностей и честные отсутствия", () => {
  it("table rows use dash for missing points and bounds, never zero", () => {
    const rows = buildPanelTableRows({
      entities: [
        { entity: "region-1", dates: ["2026-01-31", "2026-02-28"], point: [5.0, null], lower: [null, 4.0], upper: [6.0, 8.0] },
        { entity: "region-2", dates: ["2026-01-31"], point: [null], lower: null, upper: null },
      ],
    });
    expect(rows).toEqual([
      { entity: "region-1", date: "2026-01-31", point: "5,00", lower: "—", upper: "6,00" },
      { entity: "region-1", date: "2026-02-28", point: "—", lower: "4,00", upper: "8,00" },
      { entity: "region-2", date: "2026-01-31", point: "—", lower: "—", upper: "—" },
    ]);
  });

  it("selection note reflects the actual user selection", () => {
    // Панельная строка выбора строится слоем (паритет с Python).
    const { panelSelectionNote } = jest.requireActual("../lib/scientificModelingSource") as {
      panelSelectionNote: (selected: number, total: number) => string | null;
    };
    expect(panelSelectionNote(2, 5)).toBe("Показано сущностей: 2 из 5 (выбор пользователя)");
    expect(panelSelectionNote(0, 0)).toBeNull();
  });
});

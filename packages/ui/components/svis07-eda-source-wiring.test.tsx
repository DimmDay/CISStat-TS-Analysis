// packages/ui/components/svis07-eda-source-wiring.test.tsx
//
// SVIS-07 — экранное подключение honest-строк остановок EDA и задач
// «Причины» (DoD: «убрать захардкоженные 95%», «p-value vs statistic»,
// «correlation vs importance не смешиваются», «знаменатели/пропуски»,
// «выбранная вкладка имеет собственную identity»). Каждый тест рендерит
// фактический компонент с фактами producer'а и проверяет честные строки
// экрана; Tooltip — дополнительный, не единственный источник смысла
// (§5.4), поэтому ключевые подписи видны без наведения.

import "@testing-library/jest-dom";
import { fireEvent, render, screen } from "@testing-library/react";
import { CHART_VARS_LIGHT } from "../lib/chartVars";

import { EdaCorrelationOverview, type EdaCorrelationResponse } from "./EdaCorrelationOverview";
import { EdaIhOverview, type EdaIhResponse } from "./EdaIhOverview";
import { EdaSeasonalityOverview, type EdaSeasonalityResponse } from "./EdaSeasonalityOverview";
import { EdaStructuralBreaksOverview, type EdaStructuralBreaksResponse } from "./EdaStructuralBreaksOverview";
import { EdaFeatureSelectionOverview, type EdaFeatureSelectionResponse } from "./EdaFeatureSelectionOverview";
import { EdaDistributionOverview, type EdaDistributionResponse } from "./EdaDistributionOverview";
import { EdaStationarityOverview, type EdaStationarityResponse } from "./EdaStationarityOverview";
import { EdaValidationStrategyOverview, type EdaValidationStrategyResponse } from "./EdaValidationStrategyOverview";
import { EdaModelMatrixOverview, type EdaModelMatrixResponse } from "./EdaModelMatrixOverview";
import { TasksCauses } from "./TasksCauses";
import { StageStatus } from "../lib/stages";
import type { TasksCausesResponse } from "../lib/tasks";

const MODELING_DONE: StageStatus = "done";

const CORRELATION: EdaCorrelationResponse = {
  column: "price", applicable: true, reason: null, n_observations: 64,
  missing_count: 0, requested_max_lags: 10, max_lag: 10, alpha: 0.01,
  order_source: "time_column", order_column: "date", order_warning: null,
  frequency: "D",
  acf: [{ lag: 1, value: 0.42, confidence_lower: 0.2, confidence_upper: 0.64, significant: true }],
  pacf: [{ lag: 1, value: 0.42, confidence_lower: 0.2, confidence_upper: 0.64, significant: true }],
  significant_acf_lags: [1], significant_pacf_lags: [1],
  ljung_box_lag: 10, ljung_box_pvalue: 0.4, is_white_noise: false,
  suggested_p: 1, suggested_q: 0,
  acf_method: "fft", pacf_method: "ywm", ci_basis: "statsmodels_confint",
};

const IH: EdaIhResponse = {
  column: "price", applicable: true, reason: null, n_observations: 60,
  features_analyzed: 2, sharpness: 0.25, min_samples: 20, top_k: 10,
  max_lag: 3, permutations: 49, target_entropy: 2.1, target_bins: 4,
  order_source: "time_column", order_column: "date", order_warning: null,
  frequency: "D", lag_features_included: false,
  results: [{
    feature: "factor", kind: "numeric", dtype: "float64", n_observations: 57,
    r: 0.5, r_adjusted: 0.4, mi: 0.3, h_x: 1.2, h_y: 2.1, n_bins_x: 4,
    n_bins_y: 4, permutation_baseline: 0.05, p_value: 0.02, q_value: 0.03,
    significant: true, error: null,
  }],
  synergies: [], conditional_feature: "factor",
  conditional_x_bins: ["[1, 10)", "nan"], conditional_y_bins: ["[10, 20)"],
  conditional_matrix: [
    { x_bin: "[1, 10)", values: [100] },
    { x_bin: "nan", values: [100] },
  ],
  conditional_row_counts: [40, 3], conditional_missing_bins: ["nan"],
  recommendations: [],
  estimator: "binned_mutual_information", baseline_method: "permutation",
  fdr_method: "benjamini_hochberg",
};

const SEASONALITY: EdaSeasonalityResponse = {
  column: "price", applicable: true, reason: null, n_observations: 64,
  missing_count: 0, min_cycles: 3, max_candidates: 5, max_period: 10,
  detrend: "linear", window: "hann", order_source: "time_column",
  order_column: "date", order_warning: null, frequency: "D",
  spectral_entropy: 0.9, dominant_period: 7, dominant_strength: 0.4,
  confirmed_periods: 1,
  fft: [{ frequency: 0.1, period: 10, amplitude: 1.2, power: 1.4, is_peak: true }],
  periodogram: [{ frequency: 0.1, period: 10, amplitude: 1.2, power: 1.4, is_peak: false }],
  candidates: [{
    rank: 1, period: 7, period_rounded: 7, frequency: 0.14, amplitude: 1.1,
    power: 1.2, power_share: 32.1, prominence: 0.4, spectral_snr: 3.2,
    autocorrelation: 0.5, seasonal_strength: 0.4, cycles: 9.1, confirmed: true,
    calendar_hint: null, harmonic_of: null,
  }],
  phase_period: 7,
  phase_profile: [{ phase: 1, mean: 2.0, lower: 1.4, upper: 2.6, count: 9 }],
  recommendations: [], phase_ci_basis: "normal_1_96_se",
  units: { value: "млн руб.", reason: null },
};

const STRUCTURAL: EdaStructuralBreaksResponse = {
  column: "price", applicable: true, reason: null, n_observations: 64,
  missing_count: 0, min_observations: 10, alpha: 0.05,
  requested_min_segment: 10, min_segment: 10,
  requested_penalty_multiplier: 1, penalty_multiplier: 1, penalty_value: null,
  max_breaks: 5, jump: 1, model: "piecewise_linear", status: "stable",
  break_count: 0, supported_count: 0, order_source: "time_column",
  order_column: "date", order_warning: null, frequency: "D",
  cusum: { statistic: 0.4, p_value: 0.6, reject_stability: false, critical_values: { "5%": 1.36 }, level: 0.05 },
  candidates: [{
    rank: 1, index: 30, label: "2020-01-31", level_change: 1.5,
    standardized_level_change: 0.8, slope_before: 0.1, slope_after: -0.1,
    slope_change: -0.2, rss_gain: 4.2, chow_statistic: 3.4, p_value: 0.01,
    adjusted_p_value: 0.01, stability_support: 0.8, supported: false,
  }],
  segments: [{ id: 1, start_index: 0, end_index: 63, start_label: "2020-01-01", end_label: "2020-03-04", n_observations: 64, mean: 100, std: 10, slope: 0.01 }],
  series: [{ index: 0, label: "2020-01-01", value: 100, fitted: 100, segment_id: 1 }],
  cusum_path: [{ index: 0, label: null, value: 0, upper: 1.36, lower: -1.36 }],
  sensitivity: [{ penalty_multiplier: 1, index: 30, label: null }],
  series_sampled: false, series_original_count: 64, cusum_sampled: false,
  recommendation: null, recommendations: [], warnings: [],
  p_adjust_method: "holm", units: { value: "млн руб.", reason: null },
};

const FEATURE_SELECT: EdaFeatureSelectionResponse = {
  column: "price", applicable: true, applicability_status: "applicable",
  reason: null, n_observations: 64, min_observations: 10,
  numeric_candidates: 2, analyzed_features: 2, alpha: 0.05,
  requested_max_lag: 3, max_lag: 3, correlation_threshold: 0.3,
  vif_threshold: 10, difference_order: 0, granger_n_observations: 64,
  granger_available: true, granger_reason: null, order_source: "time_column",
  order_column: "date", order_warning: null, frequency: "D",
  correlation_matrix: [{ row: "factor", column: "factor", pearson: 1, spearman: 1 }],
  features: [{
    name: "factor", n_observations: 64, pearson: -0.45, spearman: -0.5,
    vif: null, vif_infinite: true, max_abs_predictor_correlation: 0,
    granger_available: true, best_granger_lag: 1, granger_p_value: 0.000001,
    granger_adjusted_p_value: 0.000001, granger_significant: true,
    decision: "keep", decision_reason: "Связь и доказательность",
  }],
  granger: [{ feature: "factor", lag: 1, f_statistic: 8.1, p_value: 0.000001, adjusted_p_value: 0.000001, significant: true }],
  high_correlation_pairs: [], excluded_features: [],
  kept_features: ["factor"], review_features: [], low_signal_features: [],
  recommendation: null, recommendations: [], warnings: [],
  granger_fdr_method: "fdr_bh",
};

const DISTRIBUTION: EdaDistributionResponse = {
  column: "price", applicable: true, reason: null, n_observations: 64,
  missing_count: 0, min_observations: 8, alpha: 0.05, requested_bins: 20,
  bins: 12, is_discrete: false, unique_count: 60, mean: 100, median: 99,
  std: 10, q1: 93, q3: 107, iqr: 14, mad: 9, skewness: 0.2,
  excess_kurtosis: -0.1, shape_label: "близко к симметричной",
  normality_applicable: true, normality_status: "compatible", qq_r: 0.99,
  qq_slope: 1.0, qq_intercept: 0.0,
  tests: [{
    id: "shapiro", label: "Шапиро–Уилк", available: true, statistic: 0.98,
    p_value: 0.4, adjusted_p_value: 0.4, reject_normality: false,
    n_used: 64, calibration: "standard", note: null,
  }],
  histogram: [{ x0: 90, x1: 100, count: 20, density: 0.02, normal_expected_count: 18 }],
  density: [{ x: 95, empirical: 0.04, normal: 0.039 }],
  qq: [{ theoretical: 0, observed: 0.1, reference: 0 }],
  cdf: [{ x: 95, empirical: 0.5, normal: 0.5 }],
  recommendation: null, recommendations: [], warnings: [],
  units: { value: "млн руб.", reason: null },
};

const STATIONARITY: EdaStationarityResponse = {
  column: "price", applicable: true, reason: null, n_observations: 64,
  missing_count: 0, min_observations: 8, alpha: 0.05,
  requested_rolling_window: 12, rolling_window: 12, consensus: "stationary",
  recommendation: null, order_source: "time_column", order_column: "date",
  order_warning: null, frequency: "D", breakpoint_index: null,
  breakpoint_label: null,
  tests: [{
    id: "adf_level", label: "ADF (уровень)",
    null_hypothesis: "ряд содержит единичный корень",
    alternative_hypothesis: "ряд стационарен", available: true,
    statistic: -3.2, p_value: 0.001, lags: 1, reject_null: true,
    supports_stationarity: true, critical_values: {}, note: null,
  }],
  rolling: [{ index: 0, label: "2020-01-01", value: 100, rolling_mean: 100, rolling_std: null }],
  rolling_sampled: false, rolling_original_count: 64,
  recommendations: [], warnings: [],
  units: { value: "млн руб.", reason: null },
};

const VALIDATION: EdaValidationStrategyResponse = {
  column: "price", applicable: true, reason: null, strategy: "expanding",
  horizon: 6, requested_splits: 3, effective_splits: 3, gap: 0,
  train_window: 0, min_train_observations: 10, n_observations: 64,
  missing_count: 0, required_observations: 28, initial_train_size: 40,
  unused_observations: 5, test_coverage: 82.5, order_source: "time_column",
  order_column: "date", order_warning: null, frequency: "D",
  comparable_duration: true,
  folds: [{
    fold: 1, train_start: 0, train_end: 39, train_size: 40,
    gap_start: null, gap_end: null, gap_size: 0,
    test_start: 40, test_end: 45, test_size: 6,
    train_start_label: "2020-01-01", train_end_label: "2020-02-09",
    test_start_label: "2020-02-10", test_end_label: "2020-02-15",
  }],
  alternatives: [{
    strategy: "sliding", label: "Скользящее окно", suitable: true,
    required_observations: 40, reason: "Достаточно наблюдений.",
  }],
  recommendation: null, recommendations: [], warnings: [],
};

const MODEL_MATRIX: EdaModelMatrixResponse = {
  column: "price", applicable: true, reason: null, task: "forecast",
  horizon: 6, spec_version: "mm1",
  profile: {
    n_observations: 64, missing_count: 0, numeric_series_count: 1,
    n_exogenous: 0, order_source: "time_column", order_column: "date",
    frequency: "D", is_regular: true, temporal_status: "regular",
    seasonality_status: "unknown", seasonal_periods: [],
    stationarity_status: "unknown", has_negative_values: false,
  },
  summary: { total_models: 2, candidates: 1, conditional: 1, blocked: 0, ready: 2, catalog_only: 0 },
  families: [], models: [], shortlist: [], runnable_shortlist: [],
  recommendation: "", methodology_note: "", warnings: [],
};

describe("SVIS-07: EdaCorrelationOverview — уровень ДИ из фактического alpha", () => {
  it("honest CI level without hardcoded 95%", () => {
    render(
      <EdaCorrelationOverview
        profile={CORRELATION} loading={false} error={null} noDataset={false}
        maxLags={10} onMaxLagsChange={() => {}}
      />,
    );
    const line = screen.getByTestId("eda-ci-line");
    expect(line).toHaveTextContent("уровень 99%");
    expect(line.textContent).not.toContain("95%");
  });

  it("lag unit line and method line from actual facts", () => {
    render(
      <EdaCorrelationOverview
        profile={CORRELATION} loading={false} error={null} noDataset={false}
        maxLags={10} onMaxLagsChange={() => {}}
      />,
    );
    expect(screen.getByTestId("eda-lag-line")).toHaveTextContent(
      "Лаг — один шаг сетки (D)",
    );
    expect(screen.getByTestId("eda-ci-line")).toHaveTextContent(
      "Метод: ACF (FFT) · PACF (ywm)",
    );
  });

  it("selected tab keeps own identity (ACF active, PACF not rendered)", () => {
    render(
      <EdaCorrelationOverview
        profile={CORRELATION} loading={false} error={null} noDataset={false}
        maxLags={10} onMaxLagsChange={() => {}}
      />,
    );
    expect(screen.getByRole("img", { name: /График ACF для price/ })).toBeInTheDocument();
    expect(screen.queryByRole("img", { name: /График PACF/ })).not.toBeInTheDocument();
    // Переключение вкладки меняет identity панели.
    fireEvent.click(screen.getByRole("tab", { name: "PACF" }));
    expect(screen.getByRole("img", { name: /График PACF для price/ })).toBeInTheDocument();
    expect(screen.queryByRole("img", { name: /График ACF для price/ })).not.toBeInTheDocument();
  });
});

describe("SVIS-07: EdaIhOverview — estimator, знаменатели, NA", () => {
  it("estimator line from facts", () => {
    render(
      <EdaIhOverview
        profile={IH} loading={false} error={null} noDataset={false}
        parameters={{ sharpness: 0.25, minSamples: 20, topK: 10, maxLag: 3 }}
        onParametersChange={() => {}}
      />,
    );
    const line = screen.getByTestId("ih-estimator-line");
    expect(line).toHaveTextContent("MI по биннам");
    expect(line).toHaveTextContent("49 перестановок");
    expect(line).toHaveTextContent("FDR Бенджамини–Хохберга");
  });

  it("conditional map NA bin and row denominators", () => {
    const { container } = render(
      <EdaIhOverview
        profile={IH} loading={false} error={null} noDataset={false}
        parameters={{ sharpness: 0.25, minSamples: 20, topK: 10, maxLag: 3 }}
        onParametersChange={() => {}}
      />,
    );
    fireEvent.click(screen.getByRole("tab", { name: "Условная карта" }));
    expect(container.textContent).toContain("Пропуски (NA)");
    expect(container.textContent).not.toContain("nan");
    expect(screen.getByTestId("ih-conditional-denominator")).toHaveTextContent(
      "Знаменатель строки (наблюдений): 40 · 3",
    );
  });
});

describe("SVIS-07: EdaSeasonalityOverview — фазовые границы и оси спектра", () => {
  it("phase bounds honest label (no hardcoded 95% series names)", () => {
    const { container } = render(
      <EdaSeasonalityOverview
        profile={SEASONALITY} loading={false} error={null} noDataset={false}
        parameters={{ minCycles: 3, maxCandidates: 5 }}
        onParametersChange={() => {}}
      />,
    );
    fireEvent.click(screen.getByRole("tab", { name: "Фазовый профиль" }));
    const line = screen.getByTestId("eda-phase-bounds-line");
    expect(line).toHaveTextContent("±1,96·SE");
    expect(line.textContent).not.toContain("Верхняя 95% граница");
    expect(screen.getByTestId("eda-seasonality-units")).toHaveTextContent("млн руб.");
  });
});

describe("SVIS-07: EdaStructuralBreaksOverview — оси, метод, статистика Чоу", () => {
  it("honest method line visible", () => {
    render(
      <EdaStructuralBreaksOverview
        profile={STRUCTURAL} loading={false} error={null} noDataset={false}
        parameters={{ alpha: 0.05, minSegment: 10, penaltyMultiplier: 1 }}
        onParametersChange={() => {}} datasetKey="ds"
      />,
    );
    expect(screen.getByTestId("eda-structural-method-line")).toHaveTextContent(
      "Метод: кусочно-линейная модель (PELT, штраф ×1)",
    );
    expect(screen.getByTestId("eda-structural-method-line")).toHaveTextContent(
      "поправки Холма",
    );
  });

  it("candidates table shows Chow statistic next to p-value", () => {
    const { container } = render(
      <EdaStructuralBreaksOverview
        profile={STRUCTURAL} loading={false} error={null} noDataset={false}
        parameters={{ alpha: 0.05, minSegment: 10, penaltyMultiplier: 1 }}
        onParametersChange={() => {}} datasetKey="ds"
      />,
    );
    fireEvent.click(screen.getByRole("tab", { name: "Кандидаты" }));
    expect(container.textContent).toContain("Статистика Чоу");
    expect(container.textContent).toContain("3,4");
  });
});

describe("SVIS-07: EdaFeatureSelectionOverview — ассоциация ≠ причинность, честный VIF", () => {
  it("association note visible and honest", () => {
    render(
      <EdaFeatureSelectionOverview
        profile={FEATURE_SELECT} loading={false} error={null} noDataset={false}
        parameters={{ alpha: 0.05, maxLag: 3, correlationThreshold: 0.3, vifThreshold: 10, differenceOrder: 0 }}
        onParametersChange={() => {}}
      />,
    );
    const note = screen.getByTestId("eda-association-note");
    expect(note).toHaveTextContent("мера связи, не причинность");
    expect(note).toHaveTextContent("не доказанная причинность");
  });

  it("SVIS-10 matrix keeps missing cells distinct from zero after switching method", () => {
    const profile = {...FEATURE_SELECT, correlation_matrix:[{row:"A",column:"A",pearson:1,spearman:1},{row:"B",column:"B",pearson:1,spearman:1},{row:"A",column:"B",pearson:-0.2,spearman:0.6}]};
    const {container} = render(<EdaFeatureSelectionOverview profile={profile} loading={false} error={null} noDataset={false} parameters={{alpha:0.05,maxLag:3,correlationThreshold:0.3,vifThreshold:10,differenceOrder:0}} onParametersChange={()=>{}} />);
    fireEvent.click(screen.getByRole("tab", {name:"Матрица"}));
    expect(container.querySelector('[title="B × A: —"]')).toBeInTheDocument();
    // NA tile is light in either theme: text uses the canonical light axis role.
    expect(container.querySelector('[title="B × A: —"]')).toHaveStyle({color:CHART_VARS_LIGHT["chart-axis"]});
    expect(container.querySelector('[title="A × B: -0,2"]')).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", {name:"Spearman"}));
    expect(container.querySelector('[title="A × B: 0,6"]')).toBeInTheDocument();
    expect(container.querySelector('[title="B × A: —"]')).toBeInTheDocument();
    // NA tile is light in either theme: text uses the canonical light axis role.
    expect(container.querySelector('[title="B × A: —"]')).toHaveStyle({color:CHART_VARS_LIGHT["chart-axis"]});
  });

  it("VIF infinite honest clamp and p-value extremes honest", () => {
    const { container } = render(
      <EdaFeatureSelectionOverview
        profile={FEATURE_SELECT} loading={false} error={null} noDataset={false}
        parameters={{ alpha: 0.05, maxLag: 3, correlationThreshold: 0.3, vifThreshold: 10, differenceOrder: 0 }}
        onParametersChange={() => {}}
      />,
    );
    fireEvent.click(screen.getByRole("tab", { name: "VIF" }));
    expect(screen.getByTestId("eda-vif-clamp-note")).toHaveTextContent("∞");
    expect(screen.getByTestId("eda-vif-clamp-note")).toHaveTextContent(
      "2×порога (10)",
    );
    fireEvent.click(screen.getByRole("tab", { name: "Решение" }));
    // Granger q в таблице решений — честная нижняя граница, не «0».
    expect(container.textContent).toContain("<0,0001");
  });
});

describe("SVIS-07: EdaDistributionOverview — bins и p-value extremes", () => {
  it("adjusted bins line and units honest", () => {
    render(
      <EdaDistributionOverview
        profile={DISTRIBUTION} loading={false} error={null} noDataset={false}
        parameters={{ alpha: 0.05, bins: 20 }}
        onParametersChange={() => {}}
      />,
    );
    expect(screen.getByTestId("eda-distribution-bins-line")).toHaveTextContent(
      "Интервалов: 12 (запрошено 20)",
    );
    expect(screen.getByTestId("eda-distribution-units")).toHaveTextContent("млн руб.");
  });

  it("tests table honest p extremes", () => {
    const tiny: EdaDistributionResponse = {
      ...DISTRIBUTION,
      tests: [{
        id: "shapiro", label: "Шапиро–Уилк", available: true, statistic: 0.5,
        p_value: 1e-300, adjusted_p_value: 1e-300, reject_normality: true,
        n_used: 64, calibration: "standard", note: null,
      }],
    };
    const { container } = render(
      <EdaDistributionOverview
        profile={tiny} loading={false} error={null} noDataset={false}
        parameters={{ alpha: 0.05, bins: 20 }}
        onParametersChange={() => {}}
      />,
    );
    fireEvent.click(screen.getByRole("tab", { name: "Тесты" }));
    expect(container.textContent).toContain("<0,0001");
  });
});

describe("SVIS-07: EdaStationarityOverview — оси value-графиков с единицами", () => {
  it("units subtitle and honest p formatting", () => {
    const { container } = render(
      <EdaStationarityOverview
        profile={STATIONARITY} loading={false} error={null} noDataset={false}
        parameters={{ alpha: 0.05, rollingWindow: 12 }}
        onParametersChange={() => {}}
      />,
    );
    expect(screen.getByTestId("eda-stationarity-units")).toHaveTextContent("млн руб.");
    fireEvent.click(screen.getByRole("tab", { name: "Таблица" }));
    expect(container.textContent).toContain("0,001");
  });
});

describe("SVIS-07: EdaValidationStrategyOverview — знаменатели", () => {
  it("unused observations and coverage line", () => {
    render(
      <EdaValidationStrategyOverview
        profile={VALIDATION} loading={false} error={null} noDataset={false}
        parameters={{ strategy: "expanding", horizon: 6, nSplits: 3, gap: 0, trainWindow: 0 }}
        onParametersChange={() => {}}
      />,
    );
    const line = screen.getByTestId("eda-validation-denominator");
    expect(line).toHaveTextContent("Не использовано наблюдений: 5");
    expect(line).toHaveTextContent("82,5%");
  });
});

describe("SVIS-07: EdaModelMatrixOverview — ось счётчиков", () => {
  it("families chart axis labeled honestly", () => {
    render(
      <EdaModelMatrixOverview
        profile={MODEL_MATRIX} loading={false} error={null} noDataset={false}
        parameters={{ task: "forecast", horizon: 6 }}
        onParametersChange={() => {}}
      />,
    );
    expect(screen.getByTestId("eda-model-matrix-axis-note")).toHaveTextContent(
      "число моделей",
    );
  });
});

// TasksCauses сам ходит в сеть через fetchCauses (паттерн OUTL-1);
// модуль мокается целиком (прецедент TasksCauses.test.tsx).
let mockStages: Record<string, StageStatus> = {};
let mockSessionLoading = false;
jest.mock("../context/AppShellContext", () => ({
  useAppShell: () => ({
    stages: mockStages,
    sessionLoading: mockSessionLoading,
    activeDataset: null,
    log: [],
  }),
}));
const fetchCauses = jest.fn();
jest.mock("../lib/tasks", () => ({
  fetchCauses: (...args: unknown[]) => fetchCauses(...args),
}));

describe("SVIS-07: TasksCauses — метод fold-важности и не-причинность", () => {
  const CAUSES: TasksCausesResponse = {
    card: { card_id: "c1", model_id: "m1", model_name: "Random Forest", selection_kind: "single", created_at: null },
    methods: [{
      method_id: "fold_importance", kind: "feature_importance",
      title: "Вклад факторов во время бэктеста", status: "available",
      reason: null,
      importance_source: "model.feature_importances_",
      aggregation: "mean_of_within_fold_shares",
      share_normalization: "per_fold_sum_to_one",
      factors: [{
        feature_name: "factor", mean_share: 0.6, n_folds: 3,
        fold_values: [
          { fold: 1, importance: 0.6, share: 0.6, matrix_hash: "hash" },
          { fold: 2, importance: 0.6, share: 0.6, matrix_hash: "hash" },
          { fold: 3, importance: 0.6, share: 0.6, matrix_hash: "hash" },
        ],
      }],
      provenance: { backtest_run_id: "r1", plan_id: "p1", n_folds: 3 },
    }],
  };

  it("method facts and not-causal note visible", async () => {
    mockStages = { modeling: MODELING_DONE };
    mockSessionLoading = false;
    fetchCauses.mockReset();
    fetchCauses.mockResolvedValue(CAUSES);
    const { findByTestId } = render(<TasksCauses />);
    const line = await findByTestId("causes-fold-method-line");
    expect(line).toHaveTextContent("MDI");
    expect(line).toHaveTextContent("по 3 fold(ам)");
    expect(screen.getByTestId("causes-not-causal-note")).toHaveTextContent(
      "не доказанная причинность",
    );
  });
});

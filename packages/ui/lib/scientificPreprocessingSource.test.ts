// packages/ui/lib/scientificPreprocessingSource.test.ts
//
// SVIS-06 — presenter-слой pgv.scientific_preprocessing_source/1:
// честные подписи осей/шкал остановок «Предобработки» из фактических
// данных producer'а (units доверенного слоя SVIS-02, метод
// преобразования, частотный алиас, окно диагностики, парная выборка).
//
// Правила (план §6 SVIS-06):
//  - шкала на экране подписана; before/after показывает ЯВНОЕ различие
//    единиц после log/scaling, без фабрикации единиц;
//  - оси и спектральные единицы/частоты — из фактического результата;
//  - отсутствие факта — честная причина (закрытый набор SVIS-01),
//    не «0» и не выдуманная подпись.

import {
  buildAxisTitle,
  buildFrequencyAxisTitle,
  buildPairedSampleLine,
  buildPeriodTooltipLabel,
  buildRollingWindowLine,
  buildScalingScaleNote,
  buildUnitsSubtitle,
  buildVarianceBeforeAfterLegend,
  buildVarianceScaleNote,
  SP_PREPROCESSING_SOURCE_VERSION,
} from "./scientificPreprocessingSource";
import fixtures from "../../../scripts/svis06/fixtures/preprocessing_source_fixtures.json";

const FIXTURE_CASES = fixtures as {
  cases: Array<{
    id: string;
    kind: string;
    input: Record<string, unknown>;
    expected: unknown;
  }>;
};

function fixtureCase(id: string) {
  const found = FIXTURE_CASES.cases.find((item) => item.id === id);
  if (!found) throw new Error(`fixture ${id} отсутствует`);
  return found;
}

describe("scientificPreprocessingSource (SVIS-06)", () => {
  it(" declares versioned presenter layer", () => {
    expect(SP_PREPROCESSING_SOURCE_VERSION).toBe(
      "pgv.scientific_preprocessing_source/1",
    );
  });

  it("fixture corpus is present", () => {
    expect(FIXTURE_CASES.cases.length).toBeGreaterThanOrEqual(18);
  });

  describe("axis titles from trusted units", () => {
    it("appends declared units to axis base name", () => {
      expect(
        buildAxisTitle("Значение", { value: "млн руб.", reason: null }),
      ).toBe("Значение, млн руб.");
    });

    it("honest reason suffix when units unknown", () => {
      expect(
        buildAxisTitle("Значение", { value: null, reason: "unknown" }),
      ).toBe("Значение (единицы неизвестны)");
    });

    it("legacy unknown is honestly labeled", () => {
      expect(
        buildAxisTitle("Значение", { value: null, reason: "legacy_unknown" }),
      ).toBe("Значение (единицы неизвестны (legacy-данные))");
    });

    it("no declaration — plain title without fabrication", () => {
      expect(buildAxisTitle("Значение", null)).toBe("Значение");
    });

    it("fixture parity: axis titles", () => {
      const c = fixtureCase("axis-title-units");
      expect(buildAxisTitle(c.input.base as string, c.input.units as never)).toBe(
        c.expected as string,
      );
    });
  });

  describe("variance before/after scale difference", () => {
    it("power transforms explicitly deny original units", () => {
      const note = buildVarianceScaleNote("log1p", null);
      expect(note).toContain("log1p");
      expect(note).toContain("неприменимы");
    });

    it("box-cox note includes lambda", () => {
      const note = buildVarianceScaleNote("box_cox", 0.25);
      expect(note).toContain("Box–Cox");
      expect(note).toContain("0,25");
    });

    it("no method — no note (nothing fabricated)", () => {
      expect(buildVarianceScaleNote(null, null)).toBeNull();
    });

    it("before/after legend pairs original units with scale note", () => {
      const legend = buildVarianceBeforeAfterLegend(
        { value: "млн руб.", reason: null },
        { value: null, reason: "not_applicable" },
        "log1p",
        null,
      );
      expect(legend.before).toContain("млн руб.");
      expect(legend.after).toContain("неприменимы");
    });

    it("legend keeps original units on both axes when no transform", () => {
      const legend = buildVarianceBeforeAfterLegend(
        { value: "млн руб.", reason: null },
        null,
        null,
        null,
      );
      expect(legend.before).toBe("млн руб.");
      expect(legend.after).toBe("млн руб.");
    });

    it("fixture parity: variance notes", () => {
      const c = fixtureCase("variance-scale-note-boxcox");
      expect(
        buildVarianceScaleNote(
          c.input.method as string,
          (c.input.lambda ?? null) as number | null,
        ),
      ).toBe(c.expected as string);
    });
  });

  describe("paired sample line (before/after does not change sample silently)", () => {
    it("reports single sample with observations count", () => {
      expect(buildPairedSampleLine(120, 0)).toBe(
        "До/после — одна и та же выборка: 120 наблюдений",
      );
    });

    it("reports missing rows explicitly", () => {
      expect(buildPairedSampleLine(120, 7)).toBe(
        "До/после — одна и та же выборка: 120 наблюдений (пропущенных значений ряда: 7)",
      );
    });

    it("honest absence without observations", () => {
      expect(buildPairedSampleLine(0, 0)).toBeNull();
    });

    it("fixture parity: paired sample", () => {
      const c = fixtureCase("paired-sample-missing");
      expect(
        buildPairedSampleLine(
          c.input.n_observations as number,
          c.input.missing_count as number,
        ),
      ).toBe(c.expected as string);
    });
  });

  describe("rolling window fact", () => {
    it("line from actual diagnostics window", () => {
      expect(buildRollingWindowLine(24)).toBe(
        "Скользящее окно σ: 24 наблюдения (параметр диагностики corr(mean, σ))",
      );
    });

    it("honest absence without window fact", () => {
      expect(buildRollingWindowLine(null)).toBeNull();
    });

    it("fixture parity: rolling window", () => {
      const c = fixtureCase("rolling-window");
      expect(buildRollingWindowLine(c.input.window as number)).toBe(
        c.expected as string,
      );
    });
  });

  describe("spectral frequency/period labels", () => {
    it("frequency axis title from recognized alias", () => {
      expect(
        buildFrequencyAxisTitle({ value: "цикл/день", reason: null }),
      ).toBe("Частота, цикл/день");
    });

    it("honest unknown frequency axis", () => {
      expect(
        buildFrequencyAxisTitle({ value: null, reason: "unknown" }),
      ).toBe("Частота (единицы неизвестны)");
    });

    it("period tooltip keeps unit only when known", () => {
      expect(buildPeriodTooltipLabel(7, { value: "дней", reason: null })).toBe(
        "Период ≈ 7 дней",
      );
      expect(buildPeriodTooltipLabel(7, { value: null, reason: "unknown" })).toBe(
        "Период ≈ 7",
      );
    });

    it("fixture parity: frequency axis", () => {
      const c = fixtureCase("frequency-axis-title");
      expect(
        buildFrequencyAxisTitle(c.input.units as never),
      ).toBe(c.expected as string);
    });
  });

  describe("scaling scale note", () => {
    it("states dimensionless fact", () => {
      expect(buildScalingScaleNote("standard")).toContain("безразмерны");
    });

    it("fixture parity: scaling note", () => {
      const c = fixtureCase("scaling-note-minmax");
      expect(buildScalingScaleNote(c.input.method as string)).toBe(
        c.expected as string,
      );
    });
  });

  describe("units subtitle", () => {
    it("declared value", () => {
      expect(buildUnitsSubtitle({ value: "млн руб.", reason: null })).toBe(
        "Единицы признака: млн руб.",
      );
    });

    it("honest reason without value", () => {
      expect(buildUnitsSubtitle({ value: null, reason: "unknown" })).toBe(
        "Единицы признака: единицы неизвестны",
      );
    });

    it("fixture parity: units subtitle", () => {
      const c = fixtureCase("units-subtitle");
      expect(buildUnitsSubtitle(c.input.units as never)).toBe(
        c.expected as string,
      );
    });
  });
});

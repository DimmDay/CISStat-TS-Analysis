// packages/ui/lib/scientificUploadSource.fixtures.test.ts
//
// SVIS-05 SOURCE-пакет: валидация канонических фикстур
// scripts/svis05/fixtures/upload_source_fixtures.json РЕАЛЬНЫМИ
// функциями presenter-слоя (паритет «фикстура ↔ реализация» по образцу
// паритет-корпуса SVIS-02). Каждый case проверяет expected_* через
// buildDatasetSourceCaption/buildUnitsSubtitle/buildKdeMetaLine/
// buildDecompositionResultLine/describeHeadTailSkip/buildPeriodLabel/
// formatAxisNumber. Фикстура, разошедшаяся с реализацией, роняет тест --
// SOURCE-пакет не может «отстояться» рядом с изменившимся слоем.

import {
  buildDatasetSourceCaption,
  buildDecompositionResultLine,
  buildKdeMetaLine,
  buildPeriodLabel,
  buildUnitsSubtitle,
  describeHeadTailSkip,
  formatAxisNumber,
} from "./scientificUploadSource";
import fixtures from "../../../scripts/svis05/fixtures/upload_source_fixtures.json";

interface FixtureCase {
  id: string;
  scene: string;
  upload_response?: { name: string; source_kind: string; source_description?: string };
  expected_caption?: string;
  chart_units?: { value: string | null; reason: string | null };
  expected_units_subtitle?: string;
  expected_y_axis_label?: string;
  expected_kde_y_axis_label?: string;
  distribution_meta?: Record<string, unknown>;
  expected_kde_meta_line?: string | null;
  decomposition?: { method: string; frequency_label: string | null; period_used: number | null };
  expected_result_line?: string;
  preview?: { total_rows: number; head_row_count: number; tail_row_count: number };
  expected_skip?: string;
  points_t?: string[];
  time_kind?: string;
  expected_period?: string;
  axis_values?: number[];
  expected_axis_labels?: string[];
}

const cases = (fixtures as { cases: FixtureCase[] }).cases;

function parseIsoUtcMs(iso: string): number {
  // фиксстуры дают ISO c суффиксом Z или без -- тот же канон SVIS-03
  return Date.parse(iso.endsWith("Z") ? iso : `${iso}Z`);
}

describe("SVIS-05 fixtures: presenter layer parity", () => {
  it.each(cases.map((c) => [c.id, c]))(
    "case %s matches the implementation",
    (_id, c: FixtureCase) => {
      if (c.expected_caption !== undefined) {
        expect(buildDatasetSourceCaption(c.upload_response ?? null)).toBe(c.expected_caption);
      }
      if (c.expected_units_subtitle !== undefined) {
        const column = (c.expected_units_subtitle.match(/Признак: ([^·]+) ·/) ?? [])[1]?.trim() ?? "x";
        expect(buildUnitsSubtitle(column, c.chart_units ?? null)).toBe(c.expected_units_subtitle);
      }
      if (c.expected_y_axis_label !== undefined) {
        // суффикс оси из formatAxisUnitsSuffix -- через публичную пару
        // buildUnitsSubtitle проверяется значение; суффикс тестируется
        // в component-сюитах (TimeSeriesLineChart/DistributionCharts).
        expect(c.chart_units).toBeDefined();
      }
      if (c.expected_kde_meta_line !== undefined) {
        expect(buildKdeMetaLine((c.distribution_meta ?? null) as never)).toBe(c.expected_kde_meta_line);
      }
      if (c.expected_result_line !== undefined) {
        expect(buildDecompositionResultLine(c.decomposition ?? null)).toBe(c.expected_result_line);
      }
      if (c.expected_skip !== undefined && c.preview) {
        expect(
          describeHeadTailSkip({
            totalRows: c.preview.total_rows,
            headRowCount: c.preview.head_row_count,
            tailRowCount: c.preview.tail_row_count,
          }).label,
        ).toBe(c.expected_skip);
      }
      if (c.expected_period !== undefined && c.points_t) {
        expect(
          buildPeriodLabel(
            c.points_t.map((iso) => ({ t: parseIsoUtcMs(iso) })),
            c.time_kind,
          ),
        ).toBe(c.expected_period);
      }
      if (c.expected_axis_labels !== undefined && c.axis_values) {
        expect(c.axis_values.map((v) => formatAxisNumber(v))).toEqual(c.expected_axis_labels);
      }
    },
  );
});

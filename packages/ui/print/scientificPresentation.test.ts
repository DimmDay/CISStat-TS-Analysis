// packages/ui/print/scientificPresentation.test.ts
//
// SVIS-01 — контракт научного представления pgv.scientific_presentation/1.
// Jest-корпус: валидные фикстуры проходят, malformed/противоречивые единицы,
// подписи, количества и шкалы отвергаются точными стабильными кодами,
// колонтитул platform_notice/1 дословен, чтение legacy v1 честно.
// Фикстуры и manifest общие с Python-корпусом tests/unit/test_svis01_contract.py.
import {
  PLATFORM_NOTICE_TEXT,
  PLATFORM_NOTICE_VERSION,
  SP_SCHEMA_VERSION,
  SP_VIOLATION_CODES,
  readLegacyPrintSnapshotV1,
  readLegacyVisualResultV1,
  validateScientificPresentation,
} from "./scientificPresentation";

const FIXTURES = "../../../tests/fixtures/scientific_presentation";
const TWIN = "../../../config/scientific_presentation.json";

// eslint-disable-next-line @typescript-eslint/no-var-requires
const twin = require(TWIN) as {
  schema_version: string;
  generated_from: string;
  violation_codes: string[];
  platform_notice: { version: string; text: string };
};

// eslint-disable-next-line @typescript-eslint/no-var-requires
const expected = require(`${FIXTURES}/expected.json`) as {
  valid: string[];
  invalid: Record<string, string[]>;
  legacy: string[];
};

function load(name: string): unknown {
  // eslint-disable-next-line @typescript-eslint/no-var-requires
  return require(`${FIXTURES}/${name}`);
}

function codes(violations: { code: string }[]): string[] {
  return violations.map((v) => v.code).sort();
}

describe("SVIS-01 contract parity", () => {
  test("twin is versioned and generated from the TS source", () => {
    expect(twin.schema_version).toBe(SP_SCHEMA_VERSION);
    expect(twin.generated_from).toBe("packages/ui/print/scientificPresentation.ts");
  });

  test("violation codes match the JSON twin exactly", () => {
    expect([...SP_VIOLATION_CODES].sort()).toEqual([...twin.violation_codes].sort());
    expect(SP_VIOLATION_CODES).toHaveLength(34);
  });

  test("platform notice is byte-exact and matches the twin", () => {
    expect(PLATFORM_NOTICE_TEXT).toBe(twin.platform_notice.text);
    expect(PLATFORM_NOTICE_VERSION).toBe(twin.platform_notice.version);
    expect(PLATFORM_NOTICE_TEXT).not.toContain("—");
    expect(PLATFORM_NOTICE_TEXT).not.toContain("–");
    expect(PLATFORM_NOTICE_TEXT.endsWith(".")).toBe(false);
    expect(PLATFORM_NOTICE_TEXT.split(" - ")).toHaveLength(2);
  });

  test("manifest covers every fixture file", () => {
    const fs = require("fs");
    const path = require("path");
    const dir = path.join(__dirname, FIXTURES);
    const files = fs
      .readdirSync(dir)
      .filter((f: string) => f.endsWith(".json") && f !== "expected.json");
    const declared = new Set([
      ...expected.valid,
      ...Object.keys(expected.invalid),
      ...expected.legacy,
    ]);
    expect(declared).toEqual(new Set(files));
  });
});

describe("SVIS-01 valid fixtures", () => {
  test.each(expected.valid)("%s passes without violations", (name) => {
    const result = validateScientificPresentation(load(name));
    expect(result.ok).toBe(true);
    expect(result.violations).toEqual([]);
  });
});

describe("SVIS-01 malformed inputs are rejected", () => {
  test.each(Object.entries(expected.invalid))(
    "%s rejected with exact codes",
    (name, expectedCodes) => {
      const result = validateScientificPresentation(load(name));
      expect(result.ok).toBe(false);
      expect(codes(result.violations)).toEqual([...expectedCodes].sort());
    },
  );

  test("missing schema_version rejected", () => {
    const data = load("valid_chart_timeseries.json") as Record<string, unknown>;
    const clone = JSON.parse(JSON.stringify(data));
    delete clone.schema_version;
    const result = validateScientificPresentation(clone);
    expect(result.ok).toBe(false);
    expect(codes(result.violations)).toContain("SP_V001_SCHEMA_VERSION_UNKNOWN");
  });

  test("absent notice block rejected", () => {
    const data = JSON.parse(JSON.stringify(load("valid_chart_timeseries.json")));
    delete data.platform_notice;
    const result = validateScientificPresentation(data);
    expect(result.ok).toBe(false);
    expect(codes(result.violations)).toContain("SP_V007_NOTICE_MISMATCH");
  });

  test("non-object input rejected", () => {
    for (const payload of [null, 42, "x", []]) {
      const result = validateScientificPresentation(payload);
      expect(result.ok).toBe(false);
      expect(result.violations.length).toBeGreaterThan(0);
    }
  });
});

describe("SVIS-01 identity scope rules", () => {
  test("research scope requires context and data revision", () => {
    const data = JSON.parse(JSON.stringify(load("valid_chart_timeseries.json")));
    data.identity.context_id = null;
    const result = validateScientificPresentation(data);
    expect(result.ok).toBe(false);
    expect(codes(result.violations)).toContain("SP_V022_IDENTITY_REF_MISSING");
  });

  test("demo scope passes with demo dataset id and honest refusals", () => {
    const data = JSON.parse(JSON.stringify(load("valid_cards_metrics.json")));
    data.identity = {
      ...data.identity,
      scope: "demo",
      demo_dataset_id: "demo-42",
      result_ref: null,
      result_ref_reason: "demo не создаёт durable результат",
      context_id: null,
      data_revision: null,
      data_revision_reason: "демо-данные без версии",
      research_run_id: null,
    };
    const result = validateScientificPresentation(data);
    expect(result.ok).toBe(true);
  });

  test("comparison scope requires run and comparison refs", () => {
    const data = JSON.parse(JSON.stringify(load("valid_table_basic.json")));
    data.identity.scope = "comparison";
    const result = validateScientificPresentation(data);
    expect(result.ok).toBe(false);
    expect(codes(result.violations)).toContain("SP_V022_IDENTITY_REF_MISSING");
  });
});

describe("SVIS-01 section rules", () => {
  test("chart kind forbids table section", () => {
    const data = JSON.parse(JSON.stringify(load("valid_chart_timeseries.json")));
    data.table = JSON.parse(JSON.stringify(load("valid_table_basic.json"))).table;
    const result = validateScientificPresentation(data);
    expect(result.ok).toBe(false);
    expect(codes(result.violations)).toContain("SP_V004_SECTION_CONFLICT");
  });

  test("heatmap kind forbids series", () => {
    const data = JSON.parse(JSON.stringify(load("valid_heatmap_signed.json")));
    data.series = JSON.parse(JSON.stringify(load("valid_chart_timeseries.json"))).series;
    const result = validateScientificPresentation(data);
    expect(result.ok).toBe(false);
    expect(codes(result.violations)).toContain("SP_V004_SECTION_CONFLICT");
  });

  test("single labelled series allows direct label instead of legend", () => {
    const data = JSON.parse(JSON.stringify(load("valid_chart_timeseries.json")));
    data.series = [data.series[0]];
    data.legend = {
      ordering: [],
      reason: "одиночная подписанная линия — прямая подпись вместо легенды",
      style_note: null,
    };
    const result = validateScientificPresentation(data);
    expect(result.ok).toBe(true);
  });
});

describe("SVIS-01 legacy v1 reading is explicit", () => {
  test("visual result v1 maps known fields without fabrication", () => {
    const reader = readLegacyVisualResultV1(load("legacy_visual_result_v1.json"));
    expect(reader.producer_schema_version).toBe("pgv.visual_result/1");
    expect(reader.mapped["identity.view_id"]).toBe("upload.chart.series");
    expect(reader.mapped["identity.producer_schema_version"]).toBe("pgv.visual_result/1");
    expect(reader.mapped["identity.result_ref"]).toBe("vr-0123456789abcdef0123456789abcdef");
    expect(reader.mapped["identity.data_digest.subject"]).toBe("result_slice");
    expect(reader.mapped["research_object.feature_column"]).toBe("sales");
    expect(reader.mapped["preparation.sorting.was_resorted"]).toBe(true);
    expect(reader.mapped["method.origin"]).toBe("producer_freeze");
    expect(reader.mapped["timestamps.computed_at_reason"]).toBe("producer_not_reported");
    expect(reader.mapped.kind).toBe("chart");
    for (const fabricated of [
      "series",
      "axes",
      "legend",
      "dataset.name",
      "identity.context_id",
      "identity.data_revision",
      "research_object.structure",
      "preparation.counts.valid_pairs",
      "platform_notice.text",
    ]) {
      expect(reader.mapped).not.toHaveProperty(fabricated);
    }
    const paths = reader.unresolved.map((u) => u.path);
    for (const p of [
      "identity.context_id",
      "dataset.name",
      "research_object.goal",
      "time.observed_start",
      "preparation.counts.valid_pairs",
      "series",
      "legend",
      "platform_notice",
    ]) {
      expect(paths).toContain(p);
    }
    for (const entry of reader.unresolved) {
      expect(entry.reason.trim().length).toBeGreaterThan(0);
    }
  });

  test("visual result v1 rejects unknown schema", () => {
    const data = JSON.parse(JSON.stringify(load("legacy_visual_result_v1.json")));
    data.schema_version = "pgv.visual_result/2";
    expect(() => readLegacyVisualResultV1(data)).toThrow();
  });

  test("print snapshot v1 maps identity/object/method/timestamps without fabrication", () => {
    const reader = readLegacyPrintSnapshotV1(load("legacy_print_snapshot_v1.json"));
    expect(reader.mapped["identity.view_id"]).toBe("upload.chart.series");
    expect(reader.mapped["identity.scope"]).toBe("research");
    expect(reader.mapped["identity.context_id"]).toBe("ctx-1001");
    expect(reader.mapped["identity.data_revision"]).toBe("7");
    expect(reader.mapped["research_object.feature_column"]).toBe("sales");
    expect(reader.mapped["research_object.structure"]).toBe("univariate");
    expect((reader.mapped["preparation.sampling"] as { mode: string }).mode).toBe("full");
    expect(reader.mapped["timestamps.frozen_at"]).toBe("2026-11-30T10:00:00+00:00");
    expect(reader.mapped["timestamps.timezone"]).toBe("UTC");
    expect(reader.mapped.selection).toEqual({ allowlist: [], values: {} });
    // Технический subtitle сайта не подменяет имя датасета.
    expect(reader.mapped).not.toHaveProperty("dataset.name");
    const paths = reader.unresolved.map((u) => u.path);
    expect(paths).toContain("dataset.name");
    expect(paths).toContain("series");
    expect(paths).toContain("legend");
    expect(paths).toContain("platform_notice");
    expect(paths).toContain("timestamps.prepared_at");
  });
});

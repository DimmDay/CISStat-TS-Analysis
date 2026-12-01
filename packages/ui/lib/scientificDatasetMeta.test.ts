// packages/ui/lib/scientificDatasetMeta.test.ts
//
// SVIS-02 — происхождение датасета, единицы и lifecycle метаданных.
// Jest-корпус паритета: минимальные презентации
// pgv.scientific_presentation/1 с блоком `dataset`, построенным
// доверенным Python-слоем apps/api/scientific_dataset_meta (file / db /
// demo / legacy), проходят TS-валидатор SVIS-01; мутации
// (DSN в описании, выдуманный source_type, отсутствие блока датасета,
// противоречивая синтетика) отвергаются теми же кодами, что и в
// Python-корпусе tests/unit/test_svis02_dataset_meta.py.
// Фикстуры общие: tests/fixtures/scientific_dataset_meta (manifest
// expected.json, генератор scripts/svis02/make_fixtures.py).

import {
  PLATFORM_NOTICE_TEXT,
  PLATFORM_NOTICE_VERSION,
  SP_SCHEMA_VERSION,
  validateScientificPresentation,
} from "../print/scientificPresentation";

const FIXTURES = "../../../tests/fixtures/scientific_dataset_meta";

// eslint-disable-next-line @typescript-eslint/no-var-requires
const expected = require(`${FIXTURES}/expected.json`) as {
  valid: string[];
  invalid: Record<string, string[]>;
};

function load(name: string): unknown {
  // eslint-disable-next-line @typescript-eslint/no-var-requires
  return require(`${FIXTURES}/${name}`);
}

function codesOf(violations: { code: string }[]): string[] {
  return violations.map((v) => v.code).sort();
}

describe("SVIS-02 dataset provenance parity", () => {
  test("manifest lists four DoD scenarios and four mutations", () => {
    expect(expected.valid).toEqual([
      "valid_file.json",
      "valid_db.json",
      "valid_demo.json",
      "valid_legacy.json",
    ]);
    expect(Object.keys(expected.invalid)).toEqual([
      "invalid_source_description_dsn.json",
      "invalid_source_type_unknown.json",
      "invalid_dataset_missing.json",
      "invalid_synthetic_xor.json",
    ]);
  });

  test("file dataset block: honest origin, filename is not the primary origin", () => {
    const presentation = load("valid_file.json") as {
      schema_version: string;
      dataset: Record<string, unknown>;
    };
    expect(presentation.schema_version).toBe(SP_SCHEMA_VERSION);
    expect(presentation.dataset["source_type"]).toBe("file");
    const description = presentation.dataset["source_description"] as string;
    // Имя файла не подменяет первоисточник: описание не повторяет имя.
    expect(description).not.toMatch(/sales_report/);
    expect(description).not.toMatch(/:\/\//);
    expect(validateScientificPresentation(presentation).ok).toBe(true);
  });

  test("db dataset block: database label in name, no DSN in origin", () => {
    const presentation = load("valid_db.json") as {
      dataset: Record<string, unknown>;
    };
    expect(presentation.dataset["source_type"]).toBe("db");
    expect(presentation.dataset["name"]).toBe("robocorp: analytics");
    const description = presentation.dataset["source_description"] as string;
    expect(description).not.toMatch(/postgres|mysql|amqp|:\/\//i);
    expect(validateScientificPresentation(presentation).ok).toBe(true);
  });

  test("demo dataset block: platform synthetic fact is declared", () => {
    const presentation = load("valid_demo.json") as {
      dataset: Record<string, unknown>;
    };
    expect(presentation.dataset["source_type"]).toBe("demo");
    expect(presentation.dataset["synthetic"]).toBe(true);
    expect(validateScientificPresentation(presentation).ok).toBe(true);
  });

  test("legacy dataset without provenance: honest unknown, not guessed file", () => {
    const presentation = load("valid_legacy.json") as {
      dataset: Record<string, unknown>;
    };
    expect(presentation.dataset["source_type"]).toBeUndefined();
    expect(presentation.dataset["source_type_reason"]).toBe("legacy_unknown");
    expect(presentation.dataset["synthetic"]).toBeUndefined();
    expect(presentation.dataset["synthetic_reason"]).toBe("legacy_unknown");
    expect(validateScientificPresentation(presentation).ok).toBe(true);
  });

  test("platform notice stays byte-exact across the SVIS-02 corpus", () => {
    for (const name of expected.valid) {
      const presentation = load(name) as {
        platform_notice: { version: string; text: string };
      };
      expect(presentation.platform_notice.version).toBe(PLATFORM_NOTICE_VERSION);
      expect(presentation.platform_notice.text).toBe(PLATFORM_NOTICE_TEXT);
    }
  });

  test("DSN in source description is rejected (SP_V023 parity)", () => {
    const presentation = load("invalid_source_description_dsn.json") as Record<string, unknown>;
    const result = validateScientificPresentation(presentation);
    expect(result.ok).toBe(false);
    expect(codesOf(result.violations)).toContain("SP_V023_SOURCE_DESCRIPTION_UNSAFE");
  });

  test("fabricated source_type is rejected (closed enum)", () => {
    const presentation = load("invalid_source_type_unknown.json") as Record<string, unknown>;
    const result = validateScientificPresentation(presentation);
    expect(result.ok).toBe(false);
    expect(codesOf(result.violations)).toContain("SP_V024_ENUM_UNKNOWN");
  });

  test("missing dataset block is rejected (metadata are not optional)", () => {
    const presentation = load("invalid_dataset_missing.json") as Record<string, unknown>;
    const result = validateScientificPresentation(presentation);
    expect(result.ok).toBe(false);
    expect(codesOf(result.violations)).toContain("SP_V025_FIELD_TYPE_INVALID");
  });

  test("contradicting synthetic declaration is rejected (value XOR reason)", () => {
    const presentation = load("invalid_synthetic_xor.json") as Record<string, unknown>;
    const result = validateScientificPresentation(presentation);
    expect(result.ok).toBe(false);
    expect(codesOf(result.violations)).toContain("SP_V034_VALUE_REASON_XOR");
  });
});

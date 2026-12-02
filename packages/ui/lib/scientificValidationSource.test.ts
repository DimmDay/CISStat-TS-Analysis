// packages/ui/lib/scientificValidationSource.test.ts
//
// SVIS-06 — presenter-слой pgv.scientific_validation_source/1:
// честные строки остановок «Валидации» — имя правила/источник порога,
// знаменатель, status vs не применимо/неизвестно, примеры не выдаются
// за полный список (план §6 SVIS-06).

import {
  buildCheckRuleLine,
  buildDenominatorLine,
  buildExamplesCaption,
  buildMissingShareCell,
  EXAMPLES_NOTE,
  SP_VALIDATION_SOURCE_VERSION,
} from "./scientificValidationSource";
import fixtures from "../../../scripts/svis06/fixtures/validation_source_fixtures.json";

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

describe("scientificValidationSource (SVIS-06)", () => {
  it("declares versioned presenter layer", () => {
    expect(SP_VALIDATION_SOURCE_VERSION).toBe(
      "pgv.scientific_validation_source/1",
    );
  });

  it("fixture corpus is present", () => {
    expect(FIXTURE_CASES.cases.length).toBeGreaterThanOrEqual(10);
  });

  describe("check rule line (threshold source is explicit)", () => {
    it("system rules and auto mode", () => {
      expect(
        buildCheckRuleLine({
          rule_source: "system",
          mode: "auto",
          status_reason: null,
        }),
      ).toBe("Правила: системные · режим: авто");
    });

    it("session rules are attributed to the analyst", () => {
      expect(
        buildCheckRuleLine({
          rule_source: "session",
          mode: "enabled",
          status_reason: null,
        }),
      ).toBe("Правила: настроены аналитиком · режим: включено аналитиком");
    });

    it("template rules named explicitly", () => {
      expect(
        buildCheckRuleLine({
          rule_source: "template",
          mode: "auto",
          status_reason: null,
        }),
      ).toBe("Правила: шаблон правил · режим: авто");
    });

    it("not_applicable rules honestly stated", () => {
      expect(
        buildCheckRuleLine({
          rule_source: "not_applicable",
          mode: "auto",
          status_reason: null,
        }),
      ).toBe("Правило не задано · режим: авто");
    });

    it("needs_rule reason is visible, not masked as done", () => {
      expect(
        buildCheckRuleLine({
          rule_source: "not_applicable",
          mode: "enabled",
          status_reason: "needs_rule",
        }),
      ).toBe(
        "Правило не задано · режим: включено аналитиком · требуется настройка правила",
      );
    });

    it("unknown values produce no fabricated parts", () => {
      expect(buildCheckRuleLine({ rule_source: null, mode: null, status_reason: null })).toBeNull();
    });

    it("fixture parity: check rule line", () => {
      const c = fixtureCase("check-rule-line-session-needs-rule");
      expect(buildCheckRuleLine(c.input as never)).toBe(c.expected as string);
    });
  });

  describe("denominator line (nulls are not violations)", () => {
    it("reports non-null denominator explicitly", () => {
      expect(buildDenominatorLine(95, 5, 100)).toBe(
        "Проверено 100 непустых значений; пропуски не считаются нарушениями",
      );
    });

    it("fixture parity: denominator", () => {
      const c = fixtureCase("denominator-line");
      expect(
        buildDenominatorLine(
          c.input.valid as number,
          c.input.invalid as number,
          c.input.total as number,
        ),
      ).toBe(c.expected as string);
    });

    it("honest absence without observations", () => {
      expect(buildDenominatorLine(0, 0, 0)).toBeNull();
    });
  });

  describe("examples never presented as the full list", () => {
    it("EXAMPLES_NOTE states the cap", () => {
      expect(EXAMPLES_NOTE).toContain("до 5");
      expect(EXAMPLES_NOTE).toContain("не полный список");
    });

    it("examples caption marks the cap", () => {
      expect(buildExamplesCaption(5)).toBe(
        "Примеры (до 5 уникальных, не полный список нарушений)",
      );
    });

    it("fixture parity: examples note", () => {
      const c = fixtureCase("examples-note");
      expect(EXAMPLES_NOTE).toBe(c.expected as string);
    });
  });

  describe("missing share cells distinguish NA from 0", () => {
    it("absent key is NA, not 0%", () => {
      const cell = buildMissingShareCell(null);
      expect(cell.isNA).toBe(true);
      expect(cell.title).toContain("нет данных");
    });

    it("zero share is a real zero", () => {
      const cell = buildMissingShareCell(0);
      expect(cell.isNA).toBe(false);
      expect(cell.share).toBe(0);
    });

    it("fixture parity: missing share NA", () => {
      const c = fixtureCase("missing-share-na");
      const cell = buildMissingShareCell(c.input.share as number | null);
      expect(cell.isNA).toBe((c.expected as { isNA: boolean }).isNA);
    });
  });
});

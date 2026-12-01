// SVIS-00 — инвентарь научных сцен и корпус приёмки (TDD-корпус, Jest).
//
// План: upgrade_science_visual.md §6 SVIS-00 и §8 (минимальный общий
// acceptance-корпус). Проверяет: покрытие всех 92 сайтов реестра сценами
// (1:1) + подвиды, полные секции 16 mixed-сайтов, переключаемые состояния
// (ACF/PACF/table, decomposition, expanded, панель), статусы
// SOURCE/FREEZE/PRINT с честными not_applicable (демо и паспорта),
// критерии-ссылки на §8-сценарии и corpus, корпус именованных
// синтетических датасетов, паспортную матрицу §5.5, счётчики-знаменатель
// и отрицательные unknown-сценарии через общий корпус мутаций фикстур
// (единый источник ожиданий Python/Jest).
import { existsSync, readFileSync, readdirSync } from "node:fs";
import path from "node:path";

import {
  VISUAL_SITE_REGISTRY,
  PGV_REGISTRY_SCHEMA_VERSION,
} from "./visualExportRegistry";
import {
  SCENE_INVENTORY_SCHEMA_VERSION,
  SCENE_INVENTORY_GENERATED_FROM,
  SC_VIOLATION_CODES,
  SC_ACCEPTANCE_LADDER,
  SC_STATUS_VALUES,
  SC_SCENE_KINDS,
  SC_SECTION_KINDS,
  SC_FUTURE_TASK_IDS,
  buildSceneInventory,
  serializeSceneInventory,
  validateSceneInventory,
  sceneClosureStatus,
  applySceneMutation,
} from "./scientificScenes";

const REPO_ROOT = path.resolve(__dirname, "..", "..", "..");
const TWIN_PATH = path.join(REPO_ROOT, "config", "scientific_scenes.json");
const FIXTURES_DIR = path.join(REPO_ROOT, "tests", "fixtures", "scientific_scenes");

interface MutationFixture {
  description: string;
  expected_codes: string[];
  mutations: Record<string, unknown>[];
}

function loadTwin(): Record<string, unknown> {
  return JSON.parse(readFileSync(TWIN_PATH, "utf-8")) as Record<string, unknown>;
}

function loadMutationFixtures(): MutationFixture[] {
  const manifest = JSON.parse(
    readFileSync(path.join(FIXTURES_DIR, "expected.json"), "utf-8"),
  ) as { mutations: string[] };
  return manifest.mutations.map((name) =>
    JSON.parse(readFileSync(path.join(FIXTURES_DIR, name), "utf-8")),
  );
}

describe("SVIS-00 inventory: схема и паритет twin", () => {
  const inv = buildSceneInventory(VISUAL_SITE_REGISTRY);

  it("схема версионирована и ссылается на SVIS-00", () => {
    expect(SCENE_INVENTORY_SCHEMA_VERSION).toBe("pgv.scientific_scene_inventory/1");
    expect(SCENE_INVENTORY_GENERATED_FROM).toBe("packages/ui/lib/scientificScenes.ts");
    expect(inv.pgv_task).toBe("SVIS-00");
  });

  it("twin существует и байт-паритетен построенному инвентарю", () => {
    expect(existsSync(TWIN_PATH)).toBe(true);
    const twin = loadTwin();
    expect(twin).toEqual(JSON.parse(JSON.stringify(serializeSceneInventory(VISUAL_SITE_REGISTRY))));
  });

  it("закрытые наборы ladder/status/kind/task ids объявлены", () => {
    expect(SC_ACCEPTANCE_LADDER).toEqual(["SOURCE", "FREEZE", "PRINT"]);
    expect(SC_STATUS_VALUES).toEqual(["pending", "accepted", "not_applicable"]);
    expect(SC_SCENE_KINDS).toEqual(["view", "subview"]);
    expect(SC_SECTION_KINDS).toEqual([
      "recharts_svg",
      "inline_svg",
      "html_table",
      "html_heatmap",
      "html_cards",
    ]);
    expect(SC_FUTURE_TASK_IDS).toContain("SVIS-CERT");
    expect(SC_FUTURE_TASK_IDS).toHaveLength(18);
    expect(SC_VIOLATION_CODES).toHaveLength(26);
  });

  it("инвентарь использует тот же реестр, что и PGV-00", () => {
    expect(PGV_REGISTRY_SCHEMA_VERSION).toBe("pgv.visual_registry/1");
    expect(inv.counters.registry_sites).toBe(VISUAL_SITE_REGISTRY.length);
  });
});

describe("SVIS-00 inventory: полный знаменатель сцен", () => {
  const inv = buildSceneInventory(VISUAL_SITE_REGISTRY);

  it("каждый сайт реестра покрыт ровно одной view-сценой", () => {
    const viewScenes = inv.scenes.filter((s) => s.scene_kind === "view");
    expect(viewScenes).toHaveLength(VISUAL_SITE_REGISTRY.length);
    const sceneViewIds = new Set(viewScenes.map((s) => s.view_id));
    for (const site of VISUAL_SITE_REGISTRY) {
      expect(sceneViewIds.has(site.view_id)).toBe(true);
    }
  });

  it("сцены-подвиды учтены отдельно (полный датасет «Весь датасет»)", () => {
    const subviews = inv.scenes.filter((s) => s.scene_kind === "subview");
    expect(subviews.map((s) => s.scene_id)).toEqual(["upload.overview.preview#full"]);
  });

  it("валидатор не находит нарушений на подлинном инвентаре", () => {
    expect(validateSceneInventory(inv, VISUAL_SITE_REGISTRY)).toEqual([]);
  });

  it("неизвестная сцена остаётся в знаменателе: unknown-сценарий отвергается", () => {
    // Отрицательный сценарий DoD: сцена с несуществующим view_id отвергается
    // точными кодами (ссылка + дрейф счётчика), а удалённая сцена вскрывает
    // незакрытый сайт реестра.
    const unknown = applySceneMutation(inv, {
      op: "append",
      path: ["scenes"],
      value: {
        ...inv.scenes[0],
        scene_id: "upload.chart.nonexistent",
        view_id: "upload.chart.nonexistent",
        component: "packages/ui/components/TimeSeriesLineChart.tsx#chart",
        response_source: "pgv-03/upload_series",
        criteria: ["sc13"],
      },
    });
    expect(
      [...new Set(validateSceneInventory(unknown, VISUAL_SITE_REGISTRY).map((v) => v.code))].sort(),
    ).toEqual(["SC_V004_VIEW_REF_UNKNOWN", "SC_V019_COUNTERS_MISMATCH", "SC_V026_INVENTORY_VERSION_MISMATCH"]);
  });

  it("файлы компонентов сцен существуют на диске", () => {
    for (const scene of inv.scenes) {
      const file = scene.component.split("#")[0];
      expect(existsSync(path.join(REPO_ROOT, file))).toBe(true);
    }
  });
});

describe("SVIS-00 inventory: mixed-секции и состояния", () => {
  const inv = buildSceneInventory(VISUAL_SITE_REGISTRY);
  const mixedSites = VISUAL_SITE_REGISTRY.filter((s) => s.renderer_kind === "mixed");

  it("каждый из 16 mixed-сайтов перечисляет ≥2 секции", () => {
    for (const site of mixedSites) {
      const scene = inv.scenes.find((s) => s.scene_id === site.view_id);
      expect(scene).toBeDefined();
      expect(scene?.sections.length).toBeGreaterThanOrEqual(2);
    }
    expect(mixedSites).toHaveLength(16);
  });

  it("немонтированные navigator-группы — честные html_cards-секции", () => {
    const scene = inv.scenes.find((s) => s.scene_id === "navigator.upload.passport.groups");
    expect(scene?.sections.length).toBe(10);
    for (const section of scene?.sections ?? []) {
      expect(section.kind).toBe("html_cards");
    }
  });

  it("ACF/PACF переключаемые состояния и секции согласованы", () => {
    const scene = inv.scenes.find((s) => s.scene_id === "eda.correlation.acf_pacf");
    const display = scene?.states.find((a) => a.axis_id === "display");
    expect(display?.values).toEqual(["acf", "pacf", "table"]);
    expect(display?.default).toEqual(["acf"]);
    const sectionIds = scene?.sections.map((s) => s.section_id) ?? [];
    for (const value of ["acf", "pacf", "table"]) {
      expect(sectionIds).toContain(value);
    }
  });

  it("expandable-панели помечены состоянием normal/expanded", () => {
    let expandable = 0;
    for (const scene of inv.scenes) {
      const axis = scene.states.find((a) => a.axis_id === "panel_display");
      if (axis) {
        expandable += 1;
        expect(axis.values).toEqual(["normal", "expanded"]);
      }
    }
    expect(expandable).toBe(30);
  });

  it("print-секции соответствуют renderer_kind и переопределениям", () => {
    const ihMap = inv.scenes.find((s) => s.scene_id === "eda.ih.conditional_map");
    expect(ihMap?.print_sections).toEqual(["ih_conditional"]);
    const passportSite = inv.scenes.find((s) => s.scene_id === "upload.passport.panel");
    expect(passportSite?.print_sections).toEqual(["passport_record"]);
    const comparisonSite = inv.scenes.find((s) => s.scene_id === "upload.passport.comparison");
    expect(comparisonSite?.print_sections).toEqual(["passport_comparison"]);
  });
});

describe("SVIS-00 inventory: статусы SOURCE/FREEZE/PRINT", () => {
  const inv = buildSceneInventory(VISUAL_SITE_REGISTRY);

  it("демо-сцены честно not_applicable по FREEZE/PRINT с причиной", () => {
    const navigatorScenes = inv.scenes.filter((s) => s.view_id.startsWith("navigator."));
    expect(navigatorScenes).toHaveLength(16);
    for (const scene of navigatorScenes) {
      expect(scene.acceptance.freeze).toBe("not_applicable");
      expect(scene.acceptance.print).toBe("not_applicable");
      expect(scene.acceptance.reasons?.freeze ?? "").not.toBe("");
      expect(scene.acceptance.reasons?.print ?? "").not.toBe("");
      expect(scene.criteria).toContain("sc06");
    }
  });

  it("паспортные сайты: V01-freeze не применяется, печать — через P01/P02", () => {
    const passportScenes = inv.scenes.filter((s) =>
      s.response_source.startsWith("pgv-04/") || s.response_source.startsWith("pgv-13/"),
    );
    expect(passportScenes).toHaveLength(8);
    for (const scene of passportScenes) {
      expect(scene.acceptance.freeze).toBe("not_applicable");
      expect(scene.acceptance.print).toBe("pending");
    }
  });

  it("все 68 экспортируемых видов V01 полностью pending", () => {
    const exportScenes = inv.scenes.filter(
      (s) => s.scene_kind === "view" && !s.view_id.startsWith("navigator.") &&
        !s.response_source.startsWith("pgv-04/") && !s.response_source.startsWith("pgv-13/"),
    );
    expect(exportScenes).toHaveLength(68);
    for (const scene of exportScenes) {
      expect(scene.acceptance.source).toBe("pending");
      expect(scene.acceptance.freeze).toBe("pending");
      expect(scene.acceptance.print).toBe("pending");
    }
  });

  it("closure: неизвестных сцен нет, но pending блокирует полное закрытие", () => {
    // Знаменатель приёмки = 93 сцены + 18 строк паспортной матрицы = 111.
    const closure = sceneClosureStatus(inv);
    expect(closure.full_closure_allowed).toBe(false);
    expect(closure.pending.source).toBe(111);
    expect(closure.pending.freeze).toBe(87);
    expect(closure.pending.print).toBe(95);
    expect(closure.not_applicable.freeze).toBe(24);
    expect(closure.not_applicable.print).toBe(16);
  });
});

describe("SVIS-00 inventory: корпус, сценарии §8 и паспортная матрица", () => {
  const inv = buildSceneInventory(VISUAL_SITE_REGISTRY);

  it("корпус именованных датасетов: уникальные id, честные источники", () => {
    expect(inv.corpus).toHaveLength(14);
    const ids = inv.corpus.map((c) => c.corpus_id);
    expect(new Set(ids).size).toBe(14);
    for (const entry of inv.corpus) {
      expect(["existing_generator", "existing_fixture", "recipe"]).toContain(entry.source.kind);
      expect(entry.source.reference).not.toBe("");
      if (entry.source.kind === "recipe") {
        expect(entry.source.materialized ?? []).toEqual([]);
      }
      if (entry.covers_scenarios.length === 0) {
        expect(entry.plan_ref ?? "").not.toBe("");
      }
    }
    const mandatory = [
      "corpus_regular_monthly_n150",
      "corpus_irregular_intervals",
      "corpus_missing_gaps",
      "corpus_duplicate_dates",
      "corpus_panel_two_entities",
      "corpus_multi_unit_features",
      "corpus_derived_columns",
      "corpus_constant_series",
      "corpus_negative_zero_crossing",
      "corpus_long_russian_names",
      "corpus_large_volume",
      "corpus_db_truncation",
      "corpus_legacy_v1_snapshot",
      "corpus_timezone_annual",
    ];
    for (const id of mandatory) {
      expect(ids).toContain(id);
    }
  });

  it("каталог §8: ровно sc01…sc23, каждый сценарий покрыт", () => {
    expect(inv.scenario_catalog).toHaveLength(23);
    const ids = inv.scenario_catalog.map((s) => s.scenario_id);
    for (let i = 1; i <= 23; i += 1) {
      expect(ids).toContain(`sc${String(i).padStart(2, "0")}`);
    }
    for (const scenario of inv.scenario_catalog) {
      expect(scenario.covered_by.length).toBeGreaterThanOrEqual(1);
      for (const ref of scenario.covered_by) {
        expect(["corpus", "scene", "passport_matrix", "future_task"]).toContain(ref.kind);
        if (ref.kind === "corpus") {
          expect(inv.corpus.map((c) => c.corpus_id)).toContain(ref.id);
        } else if (ref.kind === "scene") {
          expect(inv.scenes.map((s) => s.scene_id)).toContain(ref.id);
        } else if (ref.kind === "passport_matrix") {
          expect(inv.passport_matrix.map((m) => m.matrix_id)).toContain(ref.id);
        } else {
          expect(SC_FUTURE_TASK_IDS).toContain(ref.id);
        }
      }
    }
  });

  it("критерии сцен и матрицы ссылаются только на существующие сценарии/корпус", () => {
    const knownRefs = new Set([
      ...inv.scenario_catalog.map((s) => s.scenario_id),
      ...inv.corpus.map((c) => c.corpus_id),
    ]);
    for (const scene of inv.scenes) {
      expect(scene.criteria.length).toBeGreaterThanOrEqual(1);
      for (const ref of scene.criteria) {
        expect(knownRefs.has(ref)).toBe(true);
      }
    }
    for (const row of inv.passport_matrix) {
      expect(row.criteria.length).toBeGreaterThanOrEqual(1);
      for (const ref of row.criteria) {
        expect(knownRefs.has(ref)).toBe(true);
      }
    }
  });

  it("паспортная матрица §5.5: обязательные строки присутствуют", () => {
    expect(inv.passport_matrix).toHaveLength(18);
    const requiredIds = [
      "pm-01-p01-single-start",
      "pm-02-p01-single-validation",
      "pm-03-p01-single-exit",
      "pm-04-p01-single-modeling_entry",
      "pm-05-p01-single-panel_entry",
      "pm-06-p01-set-trajectory",
      "pm-07-p01-set-explicit-refs",
      "pm-08-p02-compare-checkpoint",
      "pm-09-p02-compare-two-refs",
      "pm-10-p01-history-version",
      "pm-11-p02-history-pair",
      "pm-12-reused-confirmation",
      "pm-13-unchanged-tristate",
      "pm-14-panel-build-confirm",
      "pm-15-set-partial-gaps",
      "pm-16-metadata-after-reload",
      "pm-17-profile-choice",
      "pm-18-d02-not-p01",
    ];
    const ids = inv.passport_matrix.map((m) => m.matrix_id);
    for (const required of requiredIds) {
      expect(ids).toContain(required);
    }
    const stages = inv.passport_matrix
      .filter((m) => m.stage !== null)
      .map((m) => m.stage);
    for (const stage of ["start", "validation", "exit", "modeling_entry", "panel_entry"]) {
      expect(stages).toContain(stage);
    }
  });

  it("счётчики-знаменатель согласованы с массивами", () => {
    expect(inv.counters.view_scenes).toBe(92);
    expect(inv.counters.subview_scenes).toBe(1);
    expect(inv.counters.mixed_sites).toBe(16);
    expect(inv.counters.mixed_sections).toBe(86);
    expect(inv.counters.corpus_datasets).toBe(14);
    expect(inv.counters.passport_matrix_rows).toBe(18);
    expect(inv.counters.scenarios).toBe(23);
  });
});

describe("SVIS-00 inventory: корпус мутаций (общий с Python)", () => {
  const inv = buildSceneInventory(VISUAL_SITE_REGISTRY);

  it("каждая мутация фикстур отвергается точными кодами", () => {
    const fixtures = loadMutationFixtures();
    expect(fixtures.length).toBeGreaterThanOrEqual(20);
    for (const fixture of fixtures) {
      let mutated: Record<string, unknown> = (inv as unknown) as Record<string, unknown>;
      for (const mutation of fixture.mutations) {
        mutated = applySceneMutation(mutated, mutation as never);
      }
      const codes = [
        ...new Set(
          validateSceneInventory(mutated, VISUAL_SITE_REGISTRY).map((v) => v.code),
        ),
      ].sort();
      expect(codes).toEqual([...fixture.expected_codes].sort());
    }
  });

  it("манифест покрывает все файлы мутаций", () => {
    const manifest = JSON.parse(
      readFileSync(path.join(FIXTURES_DIR, "expected.json"), "utf-8"),
    ) as { mutations: string[] };
    const fsFiles = readdirSync(FIXTURES_DIR) as string[];
    const declared = new Set(manifest.mutations);
    const actual = new Set(fsFiles.filter((f) => f.endsWith(".json") && f !== "expected.json"));
    expect(declared).toEqual(actual);
  });
});

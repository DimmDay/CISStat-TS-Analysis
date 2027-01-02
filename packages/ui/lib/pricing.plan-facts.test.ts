// packages/ui/lib/pricing.plan-facts.test.ts
//
// Task ACCESS-TARIFFS-PAGE — drift-контракт данных страницы
// «Доступ и тарифы» (/pricing).
//
// Строки сравнительной таблицы тарифов ВЫВОДЯТСЯ из PLAN_DEFINITIONS
// (packages/ui/lib/plans.ts → access-contract.generated.ts —
// генерируемое зеркало apps/api/plans.py; паритет Python/TS гоняет
// гейт auth01). Литеральных чисел в pricing.ts нет — этот тест
// пиннирует ЛИТЕРАЛЬНЫЕ строки (прецедент PA-08 baseline): любое
// изменение тарифов в plans.py ломает сгенерированный контракт,
// план строк меняется — тест падает осознанно, и новый состав
// тарифов попадает на страницу только через явное обновление пина.
//
// Конверт личного пробного доступа — точные значения PROFILE
// (apps/api/authentication/personal_demo.py: days=14, micro_cu
// =100_000_000=100 CU, analyses=10, concurrency=1, max_rows=50000;
// max_rows зеркалится из PLAN_DEFINITIONS[starter].max_dataset_rows
// в profile()). Постановка тимлида 02.01.2027: числа на странице
// задаются ЯВНО и точно. Значения пиннируются — изменение профиля
// оператором требует осознанного обновления пина и пересогласования
// текста с /demo.
//
// Коммерческий контакт admin@datasetup.ru — решение тимлида
// 02.01.2027 (дизайн-постановка §7 п.4: альтернатива cisstat@
// cisstat.org отклонена).

import {
  PLAN_COLUMNS,
  planFactsRows,
  PERSONAL_TRIAL_FACTS,
  PERSONAL_TRIAL_ENVELOPE_TEXT,
  PRICING_COMMERCIAL_EMAIL,
} from "./pricing";
import { PLAN_DEFINITIONS } from "./plans";

const UNLIMITED = "Без тарифного ограничения";

describe("pricing.plan-facts (ACCESS-TARIFFS-PAGE): таблица тарифов выводится из PLAN_DEFINITIONS", () => {
  it("столбцы таблицы — порядок и состав планов PLAN_DEFINITIONS", () => {
    expect(PLAN_COLUMNS.map((c) => c.plan)).toEqual([
      "demo",
      "starter",
      "professional",
      "enterprise",
    ]);
    expect(PLAN_COLUMNS.map((c) => c.label)).toEqual([
      "Демо",
      "Starter",
      "Professional",
      "Enterprise",
    ]);
  });

  it("литеральный пин всех 12 строк таблицы (любое изменение тарифов рвётся здесь)", () => {
    expect(planFactsRows().map((row) => [row.id, row.label, row.cells])).toEqual([
      ["baseline-models", "Базовые модели прогнозирования", ["Да", "Да", "Да", "Да"]],
      ["tune-models", "Подбор гиперпараметров моделей", ["—", "—", "Да", "Да"]],
      ["custom-models", "Кастомные (небазовые) модели", ["—", "—", "Да", "Да"]],
      [
        "applied-stages",
        "Прикладные этапы: сценарии, причинность, решения, мониторинг",
        ["Ограничены", "Да", "Да", "Да"],
      ],
      ["own-data", "Загрузка собственных данных", ["Да", "Да", "Да", "Да"]],
      ["history", "Сохранение истории исследований", ["—", "Да", "Да", "Да"]],
      ["api", "Продуктовый API", ["—", "Да", "Да", "Да"]],
      [
        "dataset-rows",
        "Строк в датасете",
        ["5 000", "50 000", UNLIMITED, UNLIMITED],
      ],
      [
        "api-calls",
        "Вызовов API в месяц",
        ["0", "1 000", "50 000", UNLIMITED],
      ],
      [
        "analyses-total",
        "Число анализов за весь срок",
        ["10", UNLIMITED, UNLIMITED, UNLIMITED],
      ],
      ["trial-days", "Срок действия тарифа", ["14 дней", "Бессрочно", "Бессрочно", "Бессрочно"]],
      ["watermark", "Водяной знак на экспортах", ["Да", "—", "—", "—"]],
    ]);
  });

  it("derivation живая: строки выведены из текущего PLAN_DEFINITIONS, а не скопированы", () => {
    const rows = planFactsRows();
    const byId = new Map(rows.map((row) => [row.id, row.cells]));
    const i = (plan: string) => PLAN_COLUMNS.findIndex((c) => c.plan === plan);

    // Проверка связки по всем булевым полям и числовым лимитам:
    expect(byId.get("tune-models")![i("professional")]).toBe(
      PLAN_DEFINITIONS.professional.canTuneModels ? "Да" : "—",
    );
    expect(byId.get("custom-models")![i("starter")]).toBe(
      PLAN_DEFINITIONS.starter.canTrainCustomModels ? "Да" : "—",
    );
    expect(byId.get("dataset-rows")![i("demo")]).toBe(
      String(PLAN_DEFINITIONS.demo.maxDatasetRows).replace(/\B(?=(\d{3})+(?!\d))/g, " "),
    );
    expect(byId.get("api-calls")![i("enterprise")]).toBe(
      PLAN_DEFINITIONS.enterprise.maxApiCallsPerMonth === null
        ? UNLIMITED
        : String(PLAN_DEFINITIONS.enterprise.maxApiCallsPerMonth),
    );
    // Демо-этапы: restricted_stage_ids сценарий/causal/decision/monitoring
    expect(PLAN_DEFINITIONS.demo.restrictedStageIds.length).toBeGreaterThan(0);
    expect(byId.get("applied-stages")![i("demo")]).toBe("Ограничены");
  });
});

describe("pricing.plan-facts (ACCESS-TARIFFS-PAGE): конверт личного пробного доступа — точные значения PROFILE", () => {
  it("пин конверта (apps/api/authentication/personal_demo.py::PROFILE)", () => {
    expect(PERSONAL_TRIAL_FACTS).toEqual({
      days: 14,
      cu: 100,
      analyses: 10,
      concurrency: 1,
      maxRows: 50000,
    });
  });

  it("текст карточки содержит точные числа без «порядка» и «примерно» (постановка тимлида)", () => {
    expect(PERSONAL_TRIAL_ENVELOPE_TEXT).toBe(
      "Конверт пробного доступа: срок 14 дней, баланс 100 CU, 10 исследований, " +
        "1 одновременное вычисление, датасеты до 50 000 строк. Актуальные лимиты " +
        "и доступность показываются на странице демо-режима.",
    );
  });
});

describe("pricing.plan-facts (ACCESS-TARIFFS-PAGE): честные границы и коммерческий контакт", () => {
  it("коммерческий контакт — admin@datasetup.ru (решение тимлида 02.01.2027)", () => {
    expect(PRICING_COMMERCIAL_EMAIL).toBe("admin@datasetup.ru");
  });

  it("на странице нет денежного прайс-листа тарифов: строки не содержат ₽", () => {
    // Честная граница 1: цены планов в коде отсутствуют, публикация
    // изобретённых цен запрещена. Цены пакетов CU (граница 2) — тоже:
    // страница отсылает к кабинету, каталог настраивается оператором.
    for (const row of planFactsRows()) {
      for (const cell of row.cells) {
        expect(cell).not.toContain("₽");
        expect(cell).not.toContain("руб");
      }
    }
  });
});

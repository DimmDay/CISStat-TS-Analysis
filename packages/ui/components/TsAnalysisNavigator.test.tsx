// packages/ui/components/TsAnalysisNavigator.test.tsx
//
// Тесты компонента TsAnalysisNavigator.
//
// ⚠️ Компонент использует хук useAppShell() — оборачиваем в <AppShellProvider>.
// Все тексты берём ровно из navigator-stops.ts (label ЗАГЛАВНЫМИ,
// item.title — точные строки).

import React from "react";
import "@testing-library/jest-dom";
import { render, screen, within, fireEvent, waitFor } from "@testing-library/react";
import { TsAnalysisNavigator } from "./TsAnalysisNavigator";
import { NAVIGATOR_STOPS } from "../lib/navigator-stops";
import { AppShellProvider } from "../context/AppShellContext";

// ─────────────────────────────────────────────────────────────────────────
// helpers
// ─────────────────────────────────────────────────────────────────────────

// Рендер компонента, обёрнутого в AppShellProvider — без этого useAppShell()
// выбрасывает "useAppShell должен вызываться внутри <AppShellProvider>".
function renderNavigator() {
  return render(
    <AppShellProvider>
      <TsAnalysisNavigator />
    </AppShellProvider>
  );
}

// Корневой flex-контейнер 3-колоночной компоновки.
// Берём div с классами .flex .mt-8 (gap-класс намеренно не указываем —
// так тест устойчив и к gap-6, и к gap-[49px]).
function getRootFlexContainer(): HTMLElement {
  const candidates = document.querySelectorAll("div.flex.mt-8");
  if (candidates.length === 0) {
    throw new Error("Root flex container (.flex.mt-8) not found");
  }
  return candidates[0] as HTMLElement;
}

function getColumns(): HTMLElement[] {
  const root = getRootFlexContainer();
  return Array.from(root.children) as HTMLElement[];
}

// ─────────────────────────────────────────────────────────────────────────
// tests
// ─────────────────────────────────────────────────────────────────────────

describe("TsAnalysisNavigator", () => {
  // ── Smoke: рендерится без падения ─────────────────────────────────────

  it("renders without crash", () => {
    renderNavigator();
    expect(getRootFlexContainer()).toBeInTheDocument();
  });

  it("renders all 10 stop labels from navigator-stops.ts", () => {
    renderNavigator();
    expect(NAVIGATOR_STOPS).toHaveLength(10);
    NAVIGATOR_STOPS.forEach((stop) => {
      expect(screen.getByText(stop.label)).toBeInTheDocument();
    });
  });

  it("renders all item titles of the active (upload) stop", () => {
    renderNavigator();
    const uploadStop = NAVIGATOR_STOPS.find((s) => s.id === "upload")!;
    // Task NAVDET-ORDER: первый пункт (source) активен по умолчанию —
    // его заголовок дублируется в H3 окна «Обзор». Ищем карточки только
    // в средней колонке «Этапы модуля».
    const col2 = getColumns()[1];
    uploadStop.items.forEach((item) => {
      expect(within(col2).getByText(item.title)).toBeInTheDocument();
    });
  });

  it("does not render the tariff section in the first column", () => {
    renderNavigator();
    const firstColumn = getColumns()[0];

    expect(within(firstColumn).queryByRole("heading", { name: "Тарифы" })).toBeNull();
    expect(within(firstColumn).queryAllByRole("radio")).toHaveLength(0);
  });

  // ── Task 23 — порядок колонок ──────────────────────────────────────────

  describe("Task 23: column order", () => {
    it("renders 3 top-level columns under the root flex container", () => {
      renderNavigator();
      const cols = getColumns();
      expect(cols).toHaveLength(3);
    });

    it("column 1 contains the upload stop label (stepper)", () => {
      renderNavigator();
      const cols = getColumns();
      const col1 = cols[0];
      expect(within(col1).getByText("ЗАГРУЗКА")).toBeInTheDocument();
    });

    it("column 2 (middle, after Task 23) contains the active stop's items", () => {
      renderNavigator();
      const cols = getColumns();
      const col2 = cols[1];
      const uploadStop = NAVIGATOR_STOPS.find((s) => s.id === "upload")!;
      expect(
        within(col2).getByText(uploadStop.items[0].title)
      ).toBeInTheDocument();
    });

    it("column 3 (right, after Task 23) does NOT contain stop labels from the stepper", () => {
      renderNavigator();
      const cols = getColumns();
      const col3 = cols[2];
      expect(within(col3).queryByText("ЗАГРУЗКА")).toBeNull();
    });

    it("preserves widths: w-60, w-80, flex-1", () => {
      renderNavigator();
      const cols = getColumns();
      expect(cols[0].className).toContain("w-60");
      expect(cols[1].className).toContain("w-80");
      expect(cols[2].className).toContain("flex-1");
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Задача 2026-08-29 — окно «Обзор» остановки «График» (upload+chart)
  // рендерит статичный линейный график demo_finance_ohlcv.csv по volume.
  // Требование тимлида: график СТАТИЧНЫЙ, отображается ПРИ ЛЮБЫХ УСЛОВИЯХ,
  // даже если сам датасет удалён. Значит — НЕ зависит от activeDataset.
  // ─────────────────────────────────────────────────────────────────────
  describe("upload + chart: static line chart in Overview", () => {
    // По умолчанию активна пара upload+preview (первый item), поэтому
    // переключаемся на chart вручную через клик по item-карточке.
    // ВАЖНО: используем fireEvent.click() вместо нативного .click() —
    // React synthetic events в jsdom не всегда срабатывают через
    // нативный Element.click(), особенно на <article> элементах.
    function activateChartItem() {
      const card = screen.getByText("График");
      const article = card.closest("article")!;
      fireEvent.click(article);
    }

    it("renders a recharts chart frame when upload + chart is active", () => {
      renderNavigator();
      activateChartItem();
      const c3 = getColumns()[2];
      // within() возвращает только By* функции, без querySelector —
      // используем нативный querySelector у HTMLElement.
      expect(c3.querySelector(".recharts-responsive-container")).toBeTruthy();
    });

    it("renders the static dataset label demo_finance_ohlcv.csv in Overview", () => {
      renderNavigator();
      activateChartItem();
      // Имя файла встречается в шапке графика и в подписи — минимум 1.
      const matches = screen.getAllByText(/demo_finance_ohlcv\.csv/i);
      expect(matches.length).toBeGreaterThanOrEqual(1);
    });

    it("renders the feature label volume in Overview", () => {
      renderNavigator();
      activateChartItem();
      // SVIS-05: признак легитимно виден в нескольких местах демо-формы
      // FigureFrame (заголовок/subtitle) — getAllByText сохраняет инвариант.
      const matches = screen.getAllByText(/volume/i);
      expect(matches.length).toBeGreaterThanOrEqual(1);
    });

    it("does NOT show the generic placeholder text for chart item", () => {
      renderNavigator();
      activateChartItem();
      // Заглушка «[ область графика/таблицы/блок-схемы для «График» ]»
      // должна быть заменена статичным графиком.
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders the static chart WITHOUT activeDataset (works if dataset is deleted)", () => {
      // AppShellProvider по умолчанию не предоставляет activeDataset —
      // если бы график зависел от сессии, тест бы падал на empty-state.
      renderNavigator();
      activateChartItem();
      expect(screen.getAllByText(/demo_finance_ohlcv\.csv/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });

    it("still shows generic placeholder for items WITHOUT specialized visuals (validation stop)", () => {
      renderNavigator();
      // По умолчанию активен upload + source (первый item) —
      // для source рендерится NavigatorSourceFileDbPreview, не заглушка.
      // После задач 2026-08-30..2026-09-02 специализированный Обзор имеют
      // «Подтверждение автоопределения» (3-й item), «Teaser качества»
      // (4-й item), «Техническая информация» (5-й item), «Превью 5+5
      // строк» (6-й item), «Визуализация распределения» (7-й item);
      // с Task NAVDET-4 (2026-09-17) — «Форматы и объём» (8-й item);
      // с Task NAVDET-5 (2026-09-17) — «Источник: файл или БД» (9-й item);
      // с Task NAVDET-PASSPORT (2026-09-22) — «Паспорт свойств ряда»
      // (10-й, последний item).
      // ИТОГ: все 10 пунктов остановки «Загрузка» имеют специализированный
      // Обзор, поэтому проверка заглушки переносится на пункты ДРУГИХ
      // остановок: переключаемся на «ВАЛИДАЦИЮ» (первые ЧЕТЫРЕ пункта
      // получили схемы: «Типы данных» — NAVDET-DATATYPES 2026-09-22,
      // «Форматы и шаблоны» — NAVDET-FORMATS 2026-09-22,
      // «Диапазоны значений» — NAVDET-RANGES 2026-09-22,
      // «Логика и хронология» — NAVDET-CONSISTENCY 2026-10-08; заглушка
      // осталась у «Уникальности» — пятый пункт).
      fireEvent.click(screen.getByRole("button", { name: "ВАЛИДАЦИЯ" }));
      const col2 = getColumns()[1];
      const card = within(col2).getByText("Уникальность");
      fireEvent.click(card.closest("article")!);
      expect(
        screen.getByText(/область графика\/таблицы\/блок-схемы/)
      ).toBeInTheDocument();
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Задача 2026-08-30 — окно «Обзор» остановки «Teaser качества»
  // (upload+quality_teaser) рендерит статичную блок-схему алгоритма
  // подсчёта 4 счётчиков качества (missing / outliers / rows / duplicates).
  // ─────────────────────────────────────────────────────────────────────
  describe("upload + quality_teaser: static infographic in Overview", () => {
    function activateQualityTeaserItem() {
      const card = screen.getByText("Teaser качества");
      fireEvent.click(card.closest("article")!);
    }

    it("renders the infographic heading when upload + quality_teaser is active", () => {
      renderNavigator();
      activateQualityTeaserItem();
      // H3 «Обзор: Teaser качества» — заголовок окна Обзор из
      // TsAnalysisNavigator. Сама инфографика тоже содержит H3 «Teaser
      // качества». Поэтому минимум 2 совпадения.
      const headings = screen.getAllByRole("heading", {
        level: 3,
        name: /teaser качества/i,
      });
      expect(headings.length).toBeGreaterThanOrEqual(2);
    });

    it("does NOT show the generic placeholder text for quality_teaser item", () => {
      renderNavigator();
      activateQualityTeaserItem();
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders all 4 counter cards (missing / outliers / rows / duplicates)", () => {
      renderNavigator();
      activateQualityTeaserItem();
      expect(screen.getByText(/колонок с пропусками/i)).toBeInTheDocument();
      expect(screen.getByText(/колонок с выбросами/i)).toBeInTheDocument();
      expect(screen.getByText(/всего строк/i)).toBeInTheDocument();
      expect(screen.getByText(/дубликатов/i)).toBeInTheDocument();
    });

    it("renders the infographic WITHOUT activeDataset (works if dataset is deleted)", () => {
      renderNavigator();
      activateQualityTeaserItem();
      expect(screen.getByText(/_compute_quality_teaser/i)).toBeInTheDocument();
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Задача 2026-08-30 — окно «Обзор» остановки «Подтверждение
  // автоопределения» (upload+structure_confirm) рендерит статичную
  // блок-схему алгоритма автоопределения структуры (3 параллельных
  // детектора: date / entity / frequency).
  // ─────────────────────────────────────────────────────────────────────
  describe("upload + structure_confirm: static infographic in Overview", () => {
    function activateStructureConfirmItem() {
      const card = screen.getByText("Подтверждение автоопределения");
      fireEvent.click(card.closest("article")!);
    }

    it("renders the infographic heading when upload + structure_confirm is active", () => {
      renderNavigator();
      activateStructureConfirmItem();
      // H3 «Обзор: Подтверждение автоопределения» — это заголовок окна
      // Обзор из TsAnalysisNavigator. Сама инфографика тоже содержит H3
      // «Подтверждение автоопределения». Поэтому минимум 2 совпадения.
      const headings = screen.getAllByRole("heading", {
        level: 3,
        name: /подтверждение автоопределения/i,
      });
      expect(headings.length).toBeGreaterThanOrEqual(2);
    });

    it("does NOT show the generic placeholder text for structure_confirm item", () => {
      renderNavigator();
      activateStructureConfirmItem();
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders 3 detector lanes (date / entity / frequency)", () => {
      renderNavigator();
      activateStructureConfirmItem();
      // Каждая из 3 дорожек встречается ровно 1 раз (нет совпадений вне
      // инфографики), используем getByText.
      expect(screen.getByText("Временная колонка")).toBeInTheDocument();
      expect(screen.getByText("Группирующая колонка")).toBeInTheDocument();
      expect(screen.getByText("Частота ряда")).toBeInTheDocument();
    });

    it("renders the infographic WITHOUT activeDataset (works if dataset is deleted)", () => {
      renderNavigator();
      activateStructureConfirmItem();
      expect(screen.getByText(/\/dataset\/structure-detection/i)).toBeInTheDocument();
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Задача 2026-08-31 — окно «Обзор» остановки «Техническая информация»
  // (upload+tech_info) рендерит статичную блок-схему алгоритма построения
  // технической информации по каждой колонке (type_icon + 3 метрики).
  // ─────────────────────────────────────────────────────────────────────
  describe("upload + tech_info: static infographic in Overview", () => {
    function activateTechInfoItem() {
      const card = screen.getByText("Техническая информация");
      fireEvent.click(card.closest("article")!);
    }

    it("renders the infographic heading when upload + tech_info is active", () => {
      renderNavigator();
      activateTechInfoItem();
      // H3 «Обзор: Техническая информация» — заголовок окна Обзор из
      // TsAnalysisNavigator. Сама инфографика тоже содержит H3 «Техническая
      // информация». Поэтому минимум 2 совпадения.
      const headings = screen.getAllByRole("heading", {
        level: 3,
        name: /техническая информация/i,
      });
      expect(headings.length).toBeGreaterThanOrEqual(2);
    });

    it("does NOT show the generic placeholder text for tech_info item", () => {
      renderNavigator();
      activateTechInfoItem();
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders all 4 type_icon lanes (datetime / numeric / categorical / text)", () => {
      renderNavigator();
      activateTechInfoItem();
      // Имена type_icon встречаются несколько раз внутри инфографики
      // (лейбл дорожки + финальная подпись if/elif chain) — getAllByText.
      expect(screen.getAllByText(/datetime/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/numeric/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/categorical/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/\btext\b/i).length).toBeGreaterThanOrEqual(1);
    });

    it("renders the infographic WITHOUT activeDataset (works if dataset is deleted)", () => {
      renderNavigator();
      activateTechInfoItem();
      expect(screen.getByText(/_compute_column_info/i)).toBeInTheDocument();
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Задача 2026-09-01 — окно «Обзор» остановки «Превью 5+5 строк»
  // (upload+preview_5_5) рендерит статичную таблицу 5+5 строк
  // синтетического датасета demo_finance_ohlcv.csv.
  // ─────────────────────────────────────────────────────────────────────
  describe("upload + preview_5_5: static dataset preview in Overview", () => {
    function activatePreview55Item() {
      const card = screen.getByText("Превью 5+5 строк");
      fireEvent.click(card.closest("article")!);
    }

    it("renders the preview heading when upload + preview_5_5 is active", () => {
      renderNavigator();
      activatePreview55Item();
      // H3 «Обзор: Превью 5+5 строк» — заголовок окна Обзор из
      // TsAnalysisNavigator. Сама инфографика тоже содержит H3 «Превью
      // 5+5 строк». Поэтому минимум 2 совпадения.
      const headings = screen.getAllByRole("heading", {
        level: 3,
        name: /превью 5\+5 строк/i,
      });
      expect(headings.length).toBeGreaterThanOrEqual(2);
    });

    it("does NOT show the generic placeholder text for preview_5_5 item", () => {
      renderNavigator();
      activatePreview55Item();
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders the static dataset filename demo_finance_ohlcv.csv in Overview", () => {
      renderNavigator();
      activatePreview55Item();
      expect(
        screen.getAllByText(/demo_finance_ohlcv\.csv/i).length
      ).toBeGreaterThanOrEqual(1);
    });

    it("renders all 6 column headers (date/open/high/low/close/volume)", () => {
      renderNavigator();
      activatePreview55Item();
      // Точные строковые совпадения (каждое встречается 1 раз в header).
      expect(screen.getByText("date")).toBeInTheDocument();
      expect(screen.getByText("open")).toBeInTheDocument();
      expect(screen.getByText("high")).toBeInTheDocument();
      expect(screen.getByText("low")).toBeInTheDocument();
      expect(screen.getByText("close")).toBeInTheDocument();
      expect(screen.getByText("volume")).toBeInTheDocument();
    });

    it("renders the preview WITHOUT activeDataset (works if dataset is deleted)", () => {
      renderNavigator();
      activatePreview55Item();
      // AppShellProvider по умолчанию не предоставляет activeDataset —
      // если бы превью зависело от сессии, тест бы падал на empty-state.
      expect(screen.getByText("2022-01-03")).toBeInTheDocument();
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Задача 2026-09-02 — окно «Обзор» остановки «Визуализация
  // распределения» (upload+distribution) рендерит статичные графики
  // распределения (точечный/гистограмма/KDE) + бейджи описательной
  // статистики синтетического датасета demo_energy_consumption.csv.
  // ─────────────────────────────────────────────────────────────────────
  describe("upload + distribution: static distribution preview in Overview", () => {
    function activateDistributionItem() {
      const card = screen.getByText("Визуализация распределения");
      fireEvent.click(card.closest("article")!);
    }

    it("renders the heading when upload + distribution is active", () => {
      renderNavigator();
      activateDistributionItem();
      // H3 «Обзор: Визуализация распределения» — заголовок окна Обзор из
      // TsAnalysisNavigator. Сам компонент NavigatorDistributionPreview НЕ
      // добавляет свой H3 (границы окна Обзор не расширяем) — поэтому ровно
      // 1 совпадение.
      const headings = screen.getAllByRole("heading", {
        level: 3,
        name: /визуализация распределения/i,
      });
      expect(headings).toHaveLength(1);
    });

    it("does NOT show the generic placeholder text for distribution item", () => {
      renderNavigator();
      activateDistributionItem();
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders 3 recharts chart frames (scatter/histogram/kde)", () => {
      renderNavigator();
      activateDistributionItem();
      const c3 = getColumns()[2];
      const containers = c3.querySelectorAll(".recharts-responsive-container");
      expect(containers.length).toBe(3);
    });

    it("renders 8 descriptive statistics Metric badges", () => {
      renderNavigator();
      activateDistributionItem();
      // 8 метрик: Mean, Median, Std, Skewness, Kurtosis, Q1, Q3, IQR.
      expect(screen.getByText(/mean.*среднее/i)).toBeInTheDocument();
      expect(screen.getByText(/median.*медиана/i)).toBeInTheDocument();
      expect(screen.getByText(/std.*стандартное/i)).toBeInTheDocument();
      expect(screen.getByText(/skewness.*асимметрия/i)).toBeInTheDocument();
      expect(screen.getByText(/kurtosis.*эксцесс/i)).toBeInTheDocument();
      expect(screen.getByText(/q1.*1 квартиль/i)).toBeInTheDocument();
      expect(screen.getByText(/q3.*3 квартиль/i)).toBeInTheDocument();
      expect(screen.getByText(/iqr.*межквартильный/i)).toBeInTheDocument();
    });

    it("renders the distribution preview WITHOUT activeDataset (works if dataset is deleted)", () => {
      renderNavigator();
      activateDistributionItem();
      // Компонент НЕ зависит от activeDataset (статичные данные из
      // детерминированного генератора). Проверяем, что 3 графика и 8 Metric
      // рендерятся даже без загруженного датасета.
      const c3 = getColumns()[2];
      expect(c3.querySelectorAll(".recharts-responsive-container")).toHaveLength(3);
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task 23b — gap между колонками увеличен до 49px
  // (+25px к каждому из 2 gap-ов; flex-1-секция сжимается на 50px).
  // ─────────────────────────────────────────────────────────────────────
  describe("Task 23b: column gap = 49px", () => {
    it("root flex container has gap-[49px] class", () => {
      renderNavigator();
      const root = document.querySelector(".flex.gap-\\[49px\\].mt-8");
      expect(root).not.toBeNull();
    });

    it("root flex container does NOT have legacy gap-6 class", () => {
      renderNavigator();
      const root = document.querySelector(".flex.gap-6.mt-8");
      expect(root).toBeNull();
    });

    it("preserves column widths after gap change: w-60, w-80, flex-1", () => {
      renderNavigator();
      const root = document.querySelector(
        ".flex.gap-\\[49px\\].mt-8"
      ) as HTMLElement;
      expect(root).not.toBeNull();

      const children = Array.from(root.children) as HTMLElement[];
      expect(children).toHaveLength(3);

      expect(children[0].className).toContain("w-60");
      expect(children[1].className).toContain("w-80");
      expect(children[2].className).toContain("flex-1");
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task NAVDET-1 — секция 4 «Подробная навигация по платформе»:
  // сжатие компоновки по ширине по паттерну главной страницы —
  // зазоры 24px от границ страницы (px-6 на корне flex). Сжатие
  // производится ТОЛЬКО за счёт ширины колонки «Описание» (flex-1
  // min-w-0 — единственная гибкая): ширины колонок «Маршрут
  // исследования» (w-60) и «Этапы модуля» (w-80) НЕ меняются,
  // shrink-0 запрещает их сжатие механикой flex. Зазоры между
  // колонками (gap-[49px]) правкой не затрагиваются.
  // ─────────────────────────────────────────────────────────────────────
  describe("Task NAVDET-1: 24px page insets, absorbed only by the Description column", () => {
    it("insets the 3-column layout 24px from the page edges (px-6 on the root flex)", () => {
      renderNavigator();
      const root = document.querySelector(
        ".flex.gap-\\[49px\\].mt-8"
      ) as HTMLElement;
      expect(root).not.toBeNull();
      expect(root.className).toContain("px-6");
    });

    it("compression hits ONLY the Description column: Route/Module columns keep w-60/w-80 and are shrink-0", () => {
      renderNavigator();
      const cols = getColumns();
      // «Маршрут исследования»: фиксированная ширина сохранена +
      // запрет flex-сжатия (shrink-0) — колонка НЕ участвует в сжатии.
      expect(cols[0].className).toContain("w-60");
      expect(cols[0].className).toContain("shrink-0");
      // «Этапы модуля»: аналогично — ширина не тронута.
      expect(cols[1].className).toContain("w-80");
      expect(cols[1].className).toContain("shrink-0");
      // «Описание»+«Обзор»: единственная гибкая колонка (flex-1 +
      // min-w-0) — именно она поглощает сжатие от боковых полей 24px.
      expect(cols[2].className).toContain("flex-1");
      expect(cols[2].className).toContain("min-w-0");
    });

    it("keeps the inter-column gap untouched (compression is NOT via gaps)", () => {
      renderNavigator();
      // Зазор между колонками прежний — 49px (присоединение другого
      // gap-класса запрещено): правка не «прячет» сжатие в gap,
      // а отдаёт его целиком колонке «Описание».
      const root = document.querySelector(
        ".flex.gap-\\[49px\\].mt-8"
      ) as HTMLElement;
      expect(root).not.toBeNull();
      const gapClasses = root.className.split(/\s+/).filter((c) => c.startsWith("gap-"));
      expect(gapClasses).toEqual(["gap-[49px]"]);
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task NAVDET-2 — секция 4 «Подробная навигация по платформе»,
  // средняя колонка «Этапы модуля»: заголовок h2 «Этапы модуля: …»
  // и подзаголовок p «Превью всех пунктов модуля.» были ВНУТРИ окна
  // скроллинга (div.max-h-[820px].overflow-y-auto) и уезжали вверх при
  // прокрутке. Правка: вынести их ИЗ окна скроллинга в сам aside —
  // они статичны на странице, как заголовки соседних колонок
  // («Маршрут исследования», «Описание»). Скроллится только список
  // карточек пунктов; окно скроллинга (max-h-[820px], overflow-y-auto,
  // pr-1, space-y-3) не меняется. Зазор h2→подзаголовок сохранён
  // прежним (12px): внутри space-y-3 он складывался из коллапса
  // mb-1 h2 и mt 12px от space-y; вне space-y воспроизведён mb-3.
  // ─────────────────────────────────────────────────────────────────────
  describe("Task NAVDET-2: Module stages header/subtitle are static, OUTSIDE the scrolling window", () => {
    // Окно скроллинга средней колонки (единственное max-h-[820px] в DOM).
    function getScrollWindow(): HTMLElement {
      const el = document.querySelector(
        "div.max-h-\\[820px\\]"
      ) as HTMLElement;
      if (!el) {
        throw new Error("Scroll window (div.max-h-[820px]) not found");
      }
      return el;
    }

    it("renders the header h2 and subtitle p OUTSIDE the scrolling window (static like neighbor column headers)", () => {
      renderNavigator();
      const cols = getColumns();
      const scrollWindow = getScrollWindow();

      const header = within(cols[1]).getByRole("heading", {
        name: /Этапы модуля:/,
      });
      const subtitle = within(cols[1]).getByText("Превью всех пунктов модуля.");

      // Заголовок и подзаголовок НЕ потомки окна скроллинга —
      // при прокрутке списка они остаются на странице.
      expect(scrollWindow.contains(header)).toBe(false);
      expect(scrollWindow.contains(subtitle)).toBe(false);
      // При этом оба принадлежат средней колонке.
      expect(cols[1].contains(header)).toBe(true);
      expect(cols[1].contains(subtitle)).toBe(true);
      // Блок заголовка (с Task NAVDET-3 — обёртка иконки и h2) — первый
      // ребёнок колонки, подзаголовок — сразу за ним, окно скролла —
      // третье (порядок документа: заголовок ВЫШЕ окна скроллинга).
      const headerBlock = header.parentElement as HTMLElement;
      expect(cols[1].contains(headerBlock)).toBe(true);
      expect(cols[1].children[0]).toBe(headerBlock);
      expect(cols[1].children[1]).toBe(subtitle);
      expect(cols[1].children[2]).toBe(scrollWindow);
    });

    it("scrolling window contains ONLY item cards (all direct children are articles)", () => {
      renderNavigator();
      const scrollWindow = getScrollWindow();

      // Поведение скролла сохранено без изменений.
      expect(scrollWindow.className).toContain("max-h-[820px]");
      expect(scrollWindow.className).toContain("overflow-y-auto");
      expect(scrollWindow.className).toContain("pr-1");
      expect(scrollWindow.className).toContain("space-y-3");

      // Внутри окна — только карточки пунктов: каждый прямой ребёнок
      // это <article>; заголовков/подзаголовков среди детей нет.
      const directChildren = Array.from(scrollWindow.children);
      expect(directChildren.length).toBeGreaterThan(0);
      directChildren.forEach((child) => {
        expect(child.tagName).toBe("ARTICLE");
      });

      // Все карточки активной остановки — внутри окна.
      const uploadStop = NAVIGATOR_STOPS.find((s) => s.id === "upload")!;
      const cards = scrollWindow.querySelectorAll("article");
      expect(cards).toHaveLength(uploadStop.items.length);
    });

    it("keeps the header→subtitle visual gap at 12px (mb-3 reproduces the former space-y collapse)", () => {
      renderNavigator();
      const cols = getColumns();
      const header = within(cols[1]).getByRole("heading", {
        name: /Этапы модуля:/,
      });
      const subtitle = within(cols[1]).getByText("Превью всех пунктов модуля.");
      // Раньше (внутри space-y-3) зазор h2→p был 12px (коллапс mb-1 h2
      // и mt 12px от space-y); вне space-y та же геометрия = mb-3.
      // С Task NAVDET-3 mb-3 живёт на обёртке иконки (перенесён с h2,
      // дубля нет) — суммарная геометрия прежняя.
      const headerBlock = header.parentElement as HTMLElement;
      expect(headerBlock.className).toContain("mb-3");
      expect(header.className).not.toContain("mb-3");
      // Подзаголовок→скролл: 12px (mb-3) — как и было.
      expect(subtitle.className).toContain("mb-3");
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task NAVDET-3 — секция 4 «Подробная навигация по платформе»:
  // тематические иконки СПЕРЕДИ заголовков «Этапы модуля», «Описание»
  // и «Обзор» — по паттерну секции 2 «Примеры прикладных задач»
  // (AppliedTasksNavigator): обёртка flex items-center gap-2 [mb-*],
  // lucide-иконка size={16} className="text-brand" aria-hidden="true",
  // отступ mb перенесён с заголовка на обёртку — геометрия прежняя.
  // Словарь иконок секции 2: «Описание» → BriefcaseBusiness,
  // «Обзор» → Eye (те же смысловые заголовки), «Этапы модуля» →
  // ListChecks (списковая тематика, как «Основная задача» в секции 2).
  // Заголовок «Маршрут исследования» уже с иконкой MapPin — не тронут.
  // ─────────────────────────────────────────────────────────────────────
  describe("Task NAVDET-3: thematic icons before Module stages / Description / Overview headers (section-2 pattern)", () => {
    // Обёртка иконки+заголовка по паттерну секции 2.
    function expectIconHeaderPattern(header: HTMLElement, lucideClass: string) {
      const wrapper = header.parentElement as HTMLElement;
      expect(wrapper).not.toBeNull();
      expect(wrapper.tagName).toBe("DIV");
      // Паттерн AppliedTasksNavigator: flex items-center gap-2.
      expect(wrapper.className).toContain("flex");
      expect(wrapper.className).toContain("items-center");
      expect(wrapper.className).toContain("gap-2");
      // Иконка — первый ребёнок (СПЕРЕДИ заголовка), заголовок — второй.
      // У SVG (foreign element) tagName сохраняет нижний регистр.
      expect(wrapper.children[0].tagName.toLowerCase()).toBe("svg");
      expect(wrapper.children[1]).toBe(header);
      // Lucide-иконка: тематическая (lucide-<name>), брендовый цвет
      // (text-brand), декоративная (aria-hidden="true").
      const svg = wrapper.querySelector("svg") as unknown as SVGElement;
      expect(svg).not.toBeNull();
      const svgClass = svg.getAttribute("class") ?? "";
      expect(svgClass).toContain(lucideClass);
      expect(svgClass).toContain("text-brand");
      expect(svg.getAttribute("aria-hidden")).toBe("true");
      return wrapper;
    }

    it("renders a ListChecks icon in front of the Module stages header", () => {
      renderNavigator();
      const cols = getColumns();
      const header = within(cols[1]).getByRole("heading", {
        name: /Этапы модуля:/,
      });
      const wrapper = expectIconHeaderPattern(header, "lucide-list-checks");
      // Отступ блока заголовка (бывший mb-3 h2) — на обёртке.
      expect(wrapper.className).toContain("mb-3");
    });

    it("renders a BriefcaseBusiness icon in front of the Description header (mirrors section 2)", () => {
      renderNavigator();
      const cols = getColumns();
      const header = within(cols[2]).getByRole("heading", {
        name: "Описание",
      });
      const wrapper = expectIconHeaderPattern(
        header,
        "lucide-briefcase-business"
      );
      // Отступ блока заголовка (бывший mb-1 h3) — на обёртке.
      expect(wrapper.className).toContain("mb-1");
    });

    it("renders an Eye icon in front of the Overview header (mirrors section 2)", () => {
      renderNavigator();
      const cols = getColumns();
      const header = within(cols[2]).getByRole("heading", {
        name: /Обзор:/,
      });
      const wrapper = expectIconHeaderPattern(header, "lucide-eye");
      // Отступ блока заголовка (бывший mb-1 h3) — на обёртке.
      expect(wrapper.className).toContain("mb-1");
    });

    it("renders exactly one decorative icon per icon header (no duplicates, headers keep role/name)", () => {
      renderNavigator();
      const cols = getColumns();
      const headers = [
        within(cols[1]).getByRole("heading", { name: /Этапы модуля:/ }),
        within(cols[2]).getByRole("heading", { name: "Описание" }),
        within(cols[2]).getByRole("heading", { name: /Обзор:/ }),
      ];
      headers.forEach((header) => {
        const wrapper = header.parentElement as HTMLElement;
        // Ровно одна svg-иконка на обёртку заголовка.
        expect(wrapper.querySelectorAll("svg")).toHaveLength(1);
        // Роль/имя заголовка не изменились (heading остаётся heading).
        expect(header.tagName).toMatch(/^H[1-6]$/);
      });
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task NAVDET-4 — окно «Обзор» пункта «Форматы и объём»
  // (upload+formats) рендерит статичную блок-схему приёма файла:
  // форматы (.csv/.xls/.xlsx/.json), проверки типа/размера, 3 дорожки
  // парсинга (CSV / Excel / JSON), ошибки, UploadResponse → SessionStore.
  // ─────────────────────────────────────────────────────────────────────
  describe("upload + formats: static infographic in Overview", () => {
    function activateFormatsItem() {
      const card = screen.getByText("Форматы и объём");
      fireEvent.click(card.closest("article")!);
    }

    it("renders the infographic heading when upload + formats is active", () => {
      renderNavigator();
      activateFormatsItem();
      // H3 «Обзор: Форматы и объём» — заголовок окна Обзор из
      // TsAnalysisNavigator. Шапка инфографики тоже H3 «Форматы и
      // объём». Поэтому минимум 2 совпадения (карточка средней колонки —
      // H4, в этот счёт не попадает).
      const headings = screen.getAllByRole("heading", {
        level: 3,
        name: /форматы и объём/i,
      });
      expect(headings.length).toBeGreaterThanOrEqual(2);
    });

    it("does NOT show the generic placeholder text for formats item", () => {
      renderNavigator();
      activateFormatsItem();
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders the 3 parsing lanes (CSV / Excel / JSON)", () => {
      renderNavigator();
      activateFormatsItem();
      // Каждая дорожка парсинга — ровно один раз (используем getByText).
      expect(screen.getByText("CSV")).toBeInTheDocument();
      expect(screen.getByText("Excel")).toBeInTheDocument();
      expect(screen.getByText("JSON")).toBeInTheDocument();
    });

    it("renders the infographic WITHOUT activeDataset (works if dataset is deleted)", () => {
      renderNavigator();
      activateFormatsItem();
      expect(screen.getByText(/\/v1\/internal\/upload/i)).toBeInTheDocument();
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task NAVDET-5 — окно «Обзор» пункта «Источник: файл или БД»
  // (upload+source) рендерит статичную блок-схему источника данных:
  // переключатель «Файл / База данных (SQL)», файловая дорожка
  // (drag-and-drop → POST /v1/internal/upload → read_uploaded_file),
  // дорожка БД (PostgreSQL / ClickHouse, тест подключения, pd.read_sql /
  // query_df), общий результат, ошибки обеих дорожек.
  // ─────────────────────────────────────────────────────────────────────
  describe("upload + source: static infographic in Overview", () => {
    function activateSourceItem() {
      // Task NAVDET-ORDER: source — ПЕРВЫЙ пункт → его карточка активна
      // по умолчанию, заголовок инфографики NavigatorSourceFileDbPreview
      // (H3 «Источник: файл или БД») рендерится сразу. Ищем карточку
      // ТОЛЬКО в средней колонке «Этапы модуля».
      const col2 = getColumns()[1];
      const card = within(col2).getByText("Источник: файл или БД");
      fireEvent.click(card.closest("article")!);
    }

    it("renders the infographic heading when upload + source is active", () => {
      renderNavigator();
      activateSourceItem();
      // H3 «Обзор: Источник: файл или БД» — заголовок окна Обзор из
      // TsAnalysisNavigator. Шапка инфографики тоже H3 «Источник: файл
      // или БД». Поэтому минимум 2 совпадения (карточка средней колонки —
      // H4, в этот счёт не попадает).
      const headings = screen.getAllByRole("heading", {
        level: 3,
        name: /источник: файл или бд/i,
      });
      expect(headings.length).toBeGreaterThanOrEqual(2);
    });

    it("does NOT show the generic placeholder text for source item", () => {
      renderNavigator();
      activateSourceItem();
      // Заглушка «[ область графика/таблицы/блок-схемы для … ]» заменена
      // статичной блок-схемой источника данных.
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders both source lanes (file + SQL DB)", () => {
      renderNavigator();
      activateSourceItem();
      // Файловая дорожка: drag-and-drop, эндпоинт. Нюанс: «drag-and-drop»
      // встречается и в описании карточки «Форматы и объём» средней
      // колонки — поэтому getAllByText.
      expect(screen.getAllByText(/drag-and-drop/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/\/v1\/internal\/upload/i).length).toBeGreaterThanOrEqual(1);
      // UPLOAD-DB-5/6: the infographic matches all six working form sources.
      for (const label of ["PostgreSQL / Postgres Pro", "ClickHouse", "MS SQL Server", "MySQL / MariaDB", "DuckDB (встроенная)", "SQLite (встроенная)"])
        expect(screen.getByText(label)).toBeInTheDocument();
    });

    it("renders the infographic WITHOUT activeDataset (works if dataset is deleted)", () => {
      renderNavigator();
      activateSourceItem();
      expect(screen.getByText(/read_uploaded_file/i)).toBeInTheDocument();
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task NAVDET-PASSPORT — 10-й, последний пункт остановки «Загрузка»:
  // «Паспорт свойств ряда» (upload+passport) рендерит статичную
  // блок-схему фиксации первичного снимка свойств ряда (v1.0):
  // предусловия готовности, пайплайн расчёта (prepare_passport_series →
  // series_fingerprint → calculate_ts_passport → append_passport_snapshot),
  // группы свойств, роль в цепочке паспортов (v1.0 → v1.1 → v1.2 → v1.3),
  // отказы. В «Этапы модуля» пункт идёт ПОСЛЕДНИМ (хронология /upload:
  // DatasetPassportPanel ниже всех остановок; «Источник: файл или БД» —
  // первый пункт, см. Task NAVDET-ORDER) — контракт порядка страхуется ниже.
  // ─────────────────────────────────────────────────────────────────────
  describe("upload + passport: static infographic in Overview", () => {
    function activatePassportItem() {
      const card = screen.getByText("Паспорт свойств ряда");
      fireEvent.click(card.closest("article")!);
    }

    it("renders the infographic heading when upload + passport is active", () => {
      renderNavigator();
      activatePassportItem();
      // H3 «Обзор: Паспорт свойств ряда» — заголовок окна Обзор из
      // TsAnalysisNavigator. Шапка инфографики тоже H3 «Паспорт свойств
      // ряда». Поэтому минимум 2 совпадения (карточка средней колонки —
      // H4, в этот счёт не попадает).
      const headings = screen.getAllByRole("heading", {
        level: 3,
        name: /паспорт свойств ряда/i,
      });
      expect(headings.length).toBeGreaterThanOrEqual(2);
    });

    it("does NOT show the generic placeholder text for passport item", () => {
      renderNavigator();
      activatePassportItem();
      // Заглушка «[ область графика/таблицы/блок-схемы для … ]» заменена
      // статичной блок-схемой фиксации паспорта.
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders the real pipeline (capture endpoint + calculation steps)", () => {
      renderNavigator();
      activatePassportItem();
      // session.py::capture_dataset_passport + app/core/passport.py.
      expect(screen.getAllByText(/dataset\/passport\/start/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText(/prepare_passport_series/i)).toBeInTheDocument();
      expect(screen.getByText(/series_fingerprint/i)).toBeInTheDocument();
      expect(screen.getByText(/calculate_ts_passport/i)).toBeInTheDocument();
    });

    it("renders the infographic WITHOUT activeDataset (works if dataset is deleted)", () => {
      renderNavigator();
      activatePassportItem();
      expect(screen.getByText(/Рассчитать паспорт на загрузке/i)).toBeInTheDocument();
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });

    it("keeps «Паспорт свойств ряда» as the LAST item of the upload stop", () => {
      renderNavigator();
      // Контракт порядка: паспорт — 10-й (последний) пункт «Этапы
      // модуля» остановки «Загрузка». С Task NAVDET-ORDER (2026-09-22)
      // «Источник: файл или БД» — ПЕРВЫЙ пункт (хронология /upload:
      // паспорт рендерится DatasetPassportPanel ниже всех остановок,
      // источник — в верхней полосе до загрузки файла).
      const uploadStop = NAVIGATOR_STOPS.find((s) => s.id === "upload")!;
      expect(uploadStop.items).toHaveLength(10);
      expect(uploadStop.items[9].id).toBe("passport");
      expect(uploadStop.items[9].title).toBe("Паспорт свойств ряда");
      expect(uploadStop.items[0].id).toBe("source");
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task NAVDET-DATATYPES (2026-09-22) — окно «Обзор» остановки
  // «Валидация», пункт «Типы данных» (validation+data_types) рендерит
  // статичную блок-схему алгоритма проверки типов
  // (NavigatorValidationDataTypesPreview) — по паттерну остальных
  // остановок. Схема на основе РЕАЛЬНОЙ логики:
  //   - validation/rule_resolver.py::resolve_validation_rules
  //     (эталон: сессия type_schema > шаблон YAML > система);
  //   - validation/engine.py::infer_system_type_schema (dtype +
  //     приводимость + семантика названия), build_pandera_schema,
  //     validate_dataframe (lazy=True → SchemaErrors → groupby),
  //     _run_all_checks::_data_types (done/warning/pending, scope=dataset);
  //   - фронт: «Мастер исправления типов» (type_schema override, coerce).
  // ВНЕ ЗАВИСИМОСТИ от датасета/сети.
  // ─────────────────────────────────────────────────────────────────────
  describe("validation + data_types: static infographic in Overview", () => {
    function activateDataTypesItem() {
      // Клик по остановке «ВАЛИДАЦИЯ» сбрасывает активный пункт на
      // первый (data_types, см. handleStopClick) — дополнительно кликаем
      // карточку в средней колонке для явности контракта.
      fireEvent.click(screen.getByRole("button", { name: "ВАЛИДАЦИЯ" }));
      const col2 = getColumns()[1];
      const card = within(col2).getByText("Типы данных");
      fireEvent.click(card.closest("article")!);
    }

    it("renders the infographic heading when validation + data_types is active", () => {
      renderNavigator();
      activateDataTypesItem();
      // H3 «Обзор: Типы данных» — заголовок окна Обзор из
      // TsAnalysisNavigator. Шапка инфографики тоже H3 «Типы данных:
      // Валидация». Поэтому минимум 2 совпадения (карточка средней
      // колонки — H4, в этот счёт не попадает).
      const headings = screen.getAllByRole("heading", {
        level: 3,
        name: /типы данных/i,
      });
      expect(headings.length).toBeGreaterThanOrEqual(2);
    });

    it("does NOT show the generic placeholder text for data_types item", () => {
      renderNavigator();
      activateDataTypesItem();
      // Заглушка «[ область графика/таблицы/блок-схемы для … ]» заменена
      // статичной блок-схемой алгоритма проверки типов.
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders the real algorithm (resolver + system inference + pandera + aggregation)", () => {
      renderNavigator();
      activateDataTypesItem();
      // resolve_validation_rules + infer_system_type_schema +
      // build_pandera_schema — реальные функции бэкенда.
      expect(screen.getAllByText(/resolve_validation_rules/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/infer_system_type_schema/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/build_pandera_schema/i).length).toBeGreaterThanOrEqual(1);
    });

    it("renders the infographic WITHOUT activeDataset (works if dataset is deleted)", () => {
      renderNavigator();
      activateDataTypesItem();
      // «Мастер исправления типов» упоминается в двух блоках схемы
      // (источник эталона «сессия» + финальный блок исправления) —
      // getAllByText.
      expect(screen.getAllByText(/Мастер исправления типов/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });

    it("keeps «Типы данных» as the FIRST item of the validation stop", () => {
      renderNavigator();
      // Контракт порядка: data_types — первый пункт остановки
      // «Валидация» (CHECK_META в TsAnalysisValidation.tsx идёт в том же
      // порядке; navigator-stops.ts зеркалит его).
      const validationStop = NAVIGATOR_STOPS.find((s) => s.id === "validation")!;
      expect(validationStop.items[0].id).toBe("data_types");
      expect(validationStop.items[0].title).toBe("Типы данных");
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task NAVDET-FORMATS (2026-09-22): остановка «Валидация», пункт
  // «Форматы и шаблоны» (validation+formats) рендерит статичную
  // блок-схему алгоритма проверки форматов
  // (NavigatorValidationFormatsPreview) — по паттерну data_types.
  // Схема на основе РЕАЛЬНОЙ логики:
  //   - validation/rule_resolver.py::resolve_validation_rules
  //     (_deep_merge(system, template) + overrides: сессия > шаблон
  //     YAML (default_rules.yaml) > система; CHECK_SECTIONS["formats"]);
  //   - validation/engine.py::_system_format_rules (шаблон по семантике
  //     имени: email/phone/date/currency; DEFAULT_FORMAT_PATTERNS);
  //   - format_invalid_mask (re.compile + fullmatch, пропуски не
  //     нарушения), profile_formats (match_pct, invalid_examples,
  //     threshold 95), validate_formats (строка на каждую matched
  //     колонку), _run_all_checks::_formats (items/count, scope="column",
  //     done/warning/pending);
  //   - API: GET /v1/session/dataset/format-profile, POST /v1/session/
  //     dataset/format-corrections (4 стратегии, regex из resolved
  //     rules; apps/api/format_correction.py).
  // ВНЕ ЗАВИСИМОСТИ от датасета/сети.
  // ─────────────────────────────────────────────────────────────────────
  describe("validation + formats: static infographic in Overview", () => {
    function activateFormatsItem() {
      // Клик по остановке «ВАЛИДАЦИЯ» сбрасывает активный пункт на
      // первый (data_types) — дополнительно кликаем карточку «Форматы и
      // шаблоны» в средней колонке для явности контракта.
      fireEvent.click(screen.getByRole("button", { name: "ВАЛИДАЦИЯ" }));
      const col2 = getColumns()[1];
      const card = within(col2).getByText("Форматы и шаблоны");
      fireEvent.click(card.closest("article")!);
    }

    it("renders the infographic heading when validation + formats is active", () => {
      renderNavigator();
      activateFormatsItem();
      // H3 «Обзор: Форматы и шаблоны» — заголовок окна Обзор из
      // TsAnalysisNavigator. Шапка инфографики тоже H3 «Форматы и
      // шаблоны: Валидация». Поэтому минимум 2 совпадения (карточка
      // средней колонки — H4, в этот счёт не попадает).
      const headings = screen.getAllByRole("heading", {
        level: 3,
        name: /форматы и шаблоны/i,
      });
      expect(headings.length).toBeGreaterThanOrEqual(2);
    });

    it("does NOT show the generic placeholder text for formats item", () => {
      renderNavigator();
      activateFormatsItem();
      // Заглушка «[ область графика/таблицы/блок-схемы для … ]» заменена
      // статичной блок-схемой алгоритма проверки форматов.
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders the real algorithm (resolver + name-semantics inference + invalid mask)", () => {
      renderNavigator();
      activateFormatsItem();
      // resolve_validation_rules + _system_format_rules +
      // format_invalid_mask — реальные функции бэкенда.
      expect(screen.getAllByText(/resolve_validation_rules/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/_system_format_rules/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/format_invalid_mask/i).length).toBeGreaterThanOrEqual(1);
    });

    it("renders the correction master and the column scope (differs from data_types)", () => {
      renderNavigator();
      activateFormatsItem();
      // «Мастер исправления форматов» упомянут в схеме; чек форматов
      // скоупится до признака (scope="column") — в отличие от
      // «Типов данных» (scope="dataset").
      expect(screen.getAllByText(/Мастер исправления форматов/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/scope/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });

    it("keeps «Форматы и шаблоны» as the SECOND item of the validation stop", () => {
      renderNavigator();
      // Контракт порядка: formats — второй пункт остановки «Валидация»
      // (CHECK_META в TsAnalysisValidation.tsx идёт в том же порядке;
      // navigator-stops.ts зеркалит его).
      const validationStop = NAVIGATOR_STOPS.find((s) => s.id === "validation")!;
      expect(validationStop.items[1].id).toBe("formats");
      expect(validationStop.items[1].title).toBe("Форматы и шаблоны");
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task NAVDET-RANGES (2026-09-22) — окно «Обзор» пункта «Диапазоны
  // значений» (validation+ranges, третий пункт остановки) рендерит
  // статичную блок-схему алгоритма проверки диапазонов:
  //   - эталон min/max-правил: resolve_validation_rules (сессия >
  //     шаблон YAML default_rules.yaml > системный вывод _deep_merge);
  //   - системный вывод: auto_generate_rules — только числовые колонки,
  //     правило по семантике имени (price ≥ 0, год 1900–2100,
  //     процент 0–100); неизвестной семантике диапазон не назначается
  //     из фактических min/max (честность);
  //   - маска range_invalid_mask (ниже min / выше max, независимые
  //     границы, пропуски отдельно) + профиль profile_ranges (полный,
  //     включая 0 нарушений; actual_min/actual_max; invalid_examples);
  //   - прогон validate_ranges (строки только для нарушающих колонок;
  //     rule_bounds для каждой matched — сигнал применимости) и
  //     агрегация _ranges (scope="column", pending-честность, статусы
  //     done/warning/pending);
  //   - API: GET /v1/session/dataset/range-profile, POST /v1/session/
  //     dataset/range-corrections (5 стратегий clip/median/replace_null/
  //     drop_rows/flag; apps/api/range_correction.py).
  // ВНЕ ЗАВИСИМОСТИ от датасета/сети.
  // ─────────────────────────────────────────────────────────────────────
  describe("validation + ranges: static infographic in Overview", () => {
    function activateRangesItem() {
      // Клик по остановке «ВАЛИДАЦИЯ» сбрасывает активный пункт на
      // первый (data_types) — дополнительно кликаем карточку «Диапазоны
      // значений» в средней колонке для явности контракта.
      fireEvent.click(screen.getByRole("button", { name: "ВАЛИДАЦИЯ" }));
      const col2 = getColumns()[1];
      const card = within(col2).getByText("Диапазоны значений");
      fireEvent.click(card.closest("article")!);
    }

    it("renders the infographic heading when validation + ranges is active", () => {
      renderNavigator();
      activateRangesItem();
      // H3 «Обзор: Диапазоны значений» — заголовок окна Обзор из
      // TsAnalysisNavigator. Шапка инфографики тоже H3 «Диапазоны
      // значений: Валидация». Поэтому минимум 2 совпадения (карточка
      // средней колонки — H4, в этот счёт не попадает).
      const headings = screen.getAllByRole("heading", {
        level: 3,
        name: /диапазоны значений/i,
      });
      expect(headings.length).toBeGreaterThanOrEqual(2);
    });

    it("does NOT show the generic placeholder text for ranges item", () => {
      renderNavigator();
      activateRangesItem();
      // Заглушка «[ область графика/таблицы/блок-схемы для … ]» заменена
      // статичной блок-схемой алгоритма проверки диапазонов.
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders the real algorithm (resolver + name-semantics inference + invalid mask)", () => {
      renderNavigator();
      activateRangesItem();
      // resolve_validation_rules + auto_generate_rules +
      // range_invalid_mask — реальные функции бэкенда.
      expect(screen.getAllByText(/resolve_validation_rules/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/auto_generate_rules/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/range_invalid_mask/i).length).toBeGreaterThanOrEqual(1);
    });

    it("renders the correction master and the column scope (differs from data_types)", () => {
      renderNavigator();
      activateRangesItem();
      // «Мастер исправления диапазонов» упомянут в схеме; чек диапазонов
      // скоупится до признака (scope="column") — в отличие от
      // «Типов данных» (scope="dataset").
      expect(screen.getAllByText(/Мастер исправления диапазонов/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/scope/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });

    it("keeps «Диапазоны значений» as the THIRD item of the validation stop", () => {
      renderNavigator();
      // Контракт порядка: ranges — третий пункт остановки «Валидация»
      // (CHECK_META в TsAnalysisValidation.tsx идёт в том же порядке;
      // navigator-stops.ts зеркалит его).
      const validationStop = NAVIGATOR_STOPS.find((s) => s.id === "validation")!;
      expect(validationStop.items[2].id).toBe("ranges");
      expect(validationStop.items[2].title).toBe("Диапазоны значений");
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task NAVDET-CONSISTENCY (2026-10-08) — окно «Обзор» пункта «Логика
  // и хронология» (validation+consistency, четвёртый пункт остановки)
  // рендерит статичную блок-схему алгоритма проверки согласованности:
  //   - эталон consistency-правил: resolve_validation_rules (сессия >
  //     шаблон YAML default_rules.yaml > системный вывод _deep_merge);
  //   - системный вывод: auto_generate_rules — при наличии date/time-
  //     колонки ОДНО правило «Хронологический порядок» (type="chronology");
  //   - диспетчер _evaluate_consistency_rule по rule_type: chronology
  //     (группы, shift(1), реверс, маска на обе строки пары), comparison
  //     (2 колонки, 6 операторов, condition без eval()), предметные
  //     (negative_price / profit_revenue / steps_distance / temp_precip…);
  //   - единая оценка evaluate_consistency_rules (единый источник масок,
  //     изоляция ошибок «Ошибка правила: …», applicability_message) +
  //     профиль profile_consistency (включая pass и неприменимость);
  //   - прогон validate_consistency (строки только для применимых
  //     правил) и агрегация _consistency (items, count = Σ, scope=
  //     "dataset" — ПРИНЦИПИАЛЬНО не скоупится до колонки, отличие от
  //     ranges/formats; pending-честность; статусы done/warning/pending);
  //   - API: GET /v1/session/dataset/consistency-profile, POST
  //     /v1/session/dataset/consistency-corrections (4 стратегии
  //     sort_chronology/drop_rows/replace_null/flag;
  //     apps/api/consistency_correction.py).
  // ВНЕ ЗАВИСИМОСТИ от датасета/сети.
  // ─────────────────────────────────────────────────────────────────────
  describe("validation + consistency: static infographic in Overview", () => {
    function activateConsistencyItem() {
      // Клик по остановке «ВАЛИДАЦИЯ» сбрасывает активный пункт на
      // первый (data_types) — дополнительно кликаем карточку «Логика и
      // хронология» в средней колонке для явности контракта.
      fireEvent.click(screen.getByRole("button", { name: "ВАЛИДАЦИЯ" }));
      const col2 = getColumns()[1];
      const card = within(col2).getByText("Логика и хронология");
      fireEvent.click(card.closest("article")!);
    }

    it("renders the infographic heading when validation + consistency is active", () => {
      renderNavigator();
      activateConsistencyItem();
      // H3 «Обзор: Логика и хронология» — заголовок окна Обзор из
      // TsAnalysisNavigator. Шапка инфографики тоже H3 «Логика и
      // хронология: Валидация». Поэтому минимум 2 совпадения (карточка
      // средней колонки — H4, в этот счёт не попадает).
      const headings = screen.getAllByRole("heading", {
        level: 3,
        name: /логика и хронология/i,
      });
      expect(headings.length).toBeGreaterThanOrEqual(2);
    });

    it("does NOT show the generic placeholder text for consistency item", () => {
      renderNavigator();
      activateConsistencyItem();
      // Заглушка «[ область графика/таблицы/блок-схемы для … ]» заменена
      // статичной блок-схемой алгоритма проверки согласованности.
      expect(screen.queryByText(/область графика\/таблицы\/блок-схемы/)).toBeNull();
    });

    it("renders the real algorithm (resolver + unified evaluation + chronology inference)", () => {
      renderNavigator();
      activateConsistencyItem();
      // resolve_validation_rules + evaluate_consistency_rules +
      // auto_generate_rules — реальные функции бэкенда.
      expect(screen.getAllByText(/resolve_validation_rules/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/evaluate_consistency_rules/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/auto_generate_rules/i).length).toBeGreaterThanOrEqual(1);
    });

    it("renders the correction master and the dataset scope (differs from ranges/formats)", () => {
      renderNavigator();
      activateConsistencyItem();
      // «Мастер исправления логики и хронологии» упомянут в схеме; чек
      // согласованности scope="dataset" — ПРИНЦИПИАЛЬНО не скоупится до
      // одной колонки, в отличие от ranges/formats (scope="column").
      expect(screen.getAllByText(/Мастер исправления логики и хронологии/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/scope="dataset"/).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/не скоупится/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.queryByText(/нет данных/i)).toBeNull();
    });

    it("keeps «Логика и хронология» as the FOURTH item of the validation stop", () => {
      renderNavigator();
      // Контракт порядка: consistency — четвёртый пункт остановки
      // «Валидация» (CHECK_META в TsAnalysisValidation.tsx идёт в том же
      // порядке; navigator-stops.ts зеркалит его).
      const validationStop = NAVIGATOR_STOPS.find((s) => s.id === "validation")!;
      expect(validationStop.items[3].id).toBe("consistency");
      expect(validationStop.items[3].title).toBe("Логика и хронология");
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task NAVDET-5 — удалены 3 бейджа под окном «Обзор»: «Файл»,
  // «Строк», «Размер» (реальные показатели активного датасета).
  // Бейджи-пример без датасета (OVERVIEW_EXAMPLE_METRICS: Срок /
  // Признаков / H(ряд) / ADF p — решение тимлида, вопрос 4) и
  // опциональные «Частота»/«Рядов» не тронуты.
  // ─────────────────────────────────────────────────────────────────────
  describe("Task NAVDET-5: Overview metric badges Файл/Строк/Размер removed", () => {
    it("still renders the example metric badges when NO dataset is active (unchanged)", () => {
      renderNavigator();
      // Провайдер без сессии (fetch в jsdom падает) → activeDataset null
      // → рендерится статичный пример-иллюстрация. Поведение не менялось.
      expect(screen.getByText("Срок")).toBeInTheDocument();
      expect(screen.getByText("Признаков")).toBeInTheDocument();
      expect(screen.getByText("H(ряд)")).toBeInTheDocument();
      expect(screen.getByText("ADF p")).toBeInTheDocument();
    });

    it("does NOT render Файл/Строк/Размер badges when a dataset IS active", async () => {
      const originalFetch = global.fetch;
      // Мокаем гидрацию провайдера: GET /v1/session/current возвращает
      // активный датасет (без frequency/nSeries — как в реальном ответе
      // applySessionResponse, где эти поля не гидрируются).
      global.fetch = (async () => ({
        ok: true,
        json: async () => ({
          has_active_dataset: true,
          dataset: {
            dataset_id: "ds_navdet5",
            name: "sales_2024.csv",
            rows: 1234,
            columns: 5,
            size_label: "128 KB",
          },
          stages: {},
          last_active_stage: null,
          updated_at: null,
        }),
      })) as unknown as typeof fetch;
      try {
        renderNavigator();
        // Сигнал гидрации: бейдж «пример» показывается только БЕЗ
        // датасета; после гидрации с activeDataset он исчезает.
        await screen.findByText(/Превью пункта активной остановки/);
        await waitFor(() =>
          expect(screen.queryByText("пример")).toBeNull()
        );
        // Удалённые бейджи (Task NAVDET-5) больше не рендерятся.
        // Нюанс: шаг пайплайна автопревью тоже называется «Файл»
        // (UploadAutoPreviewPipeline, title: "Файл") — поэтому ищем
        // точное совпадение только среди МЕТОК БЕЙДЖЕЙ (класс метки
        // text-xs из Metric.tsx; заголовок шага — text-[12px]).
        const findBadgeLabel = (text: string) =>
          screen
            .queryAllByText(text)
            .find((el) => el.className.includes("text-xs"));
        expect(findBadgeLabel("Файл")).toBeUndefined();
        expect(findBadgeLabel("Строк")).toBeUndefined();
        expect(findBadgeLabel("Размер")).toBeUndefined();
      } finally {
        global.fetch = originalFetch;
      }
    });
  });

  // ─────────────────────────────────────────────────────────────────────
  // Task NAVDET-ORDER (2026-09-22) — хронологический порядок пунктов
  // остановки «Загрузка» в средней колонке «Этапы модуля».
  //
  // Проблема: пункты накапливались по мере задач (NAVDET-4, NAVDET-5,
  // NAVDET-PASSPORT) и шли НЕ в том порядке, в котором аналитик реально
  // встречает их на странице /upload: «Источник: файл или БД» и
  // «Форматы и объём» (верхняя полоса ДО загрузки файла) стояли 9-м и
  // 8-м из 10, «Превью 5+5 строк» — после «Технической информации», и
  // т.д.
  //
  // Эталон хронологии — фактический путь аналитика в TsAnalysisUpload.tsx:
  //   1. Верхняя полоса «Источник данных»: переключатель Файл/БД → source
  //   2. Та же полоса: dropzone с форматами и лимитом объёма → formats
  //   3. Сразу после загрузки — автопайплайн бэкенда (детект кодировки,
  //      парсинг, детект типов, классификация, пропуски, уникальные) →
  //      preview («Автопревью и типы колонок»)
  //   4. Остановка «Превью датасета», таб «Превью» по умолчанию
  //      (первые/последние строки) → preview_5_5
  //   5. Таб «Типы колонок» той же остановки (dtype/non-null/уникальные
  //      в отдельной таблице) → tech_info
  //   6. Остановка «График» → chart
  //   7. Остановка «Распределение» → distribution
  //   8. Остановка «Структура» (подтверждение автоопределения) →
  //      structure_confirm
  //   9. Остановка «Качество» (teaser — мостик к Валидации) →
  //      quality_teaser
  //   10. DatasetPassportPanel в самом низу страницы (после всех
  //       остановок) → passport
  //   Контракт NAVDET-PASSPORT «паспорт — 10-й, ПОСЛЕДНИЙ» сохраняется.
  // ─────────────────────────────────────────────────────────────────────
  describe("Task NAVDET-ORDER: chronological order of the upload stop items", () => {
    // Хронология как на /upload: id пунктов в порядке их следования
    // в колонке «Этапы модуля» (обоснование — см. комментарий выше).
    const EXPECTED_CHRONOLOGY = [
      "source",
      "formats",
      "preview",
      "preview_5_5",
      "tech_info",
      "chart",
      "distribution",
      "structure_confirm",
      "quality_teaser",
      "passport",
    ];

    it("upload stop items follow the analyst's chronological path (data level)", () => {
      const uploadStop = NAVIGATOR_STOPS.find((s) => s.id === "upload")!;
      expect(uploadStop.items.map((it) => it.id)).toEqual(EXPECTED_CHRONOLOGY);
    });

    it("upload stop cards are rendered in chronological order (DOM level)", () => {
      renderNavigator();
      const col2 = getColumns()[1];
      // Заголовки карточек пунктов (h4) в порядке документа — это и есть
      // порядок, который видит аналитик в колонке «Этапы модуля».
      const cardTitles = within(col2)
        .getAllByRole("heading", { level: 4 })
        .map((h) => h.textContent);
      const uploadStop = NAVIGATOR_STOPS.find((s) => s.id === "upload")!;
      expect(cardTitles).toEqual(uploadStop.items.map((it) => it.title));
      // Явные якоря хронологии /upload: источник — первым, формат —
      // вторым, паспорт (v1.0) — последним.
      expect(cardTitles[0]).toBe("Источник: файл или БД");
      expect(cardTitles[1]).toBe("Форматы и объём");
      expect(cardTitles[9]).toBe("Паспорт свойств ряда");
    });
  });
});

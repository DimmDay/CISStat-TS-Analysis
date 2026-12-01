// packages/ui/components/scientific/FigureFrame.test.tsx
//
// SVIS-04 — общий FigureFrame экранного научного представления.
//
// Ключевые требования плана (upgrade_science_visual.md §5.4/§6 SVIS-04):
//  - дословный колонтитул platform_notice/1 над КАЖДЫМ самостоятельным
//    научным представлением; составная форма НЕ дублирует его над
//    subplot/рядами (FigureSection без колонтитула);
//  - caption/coverage/warnings видны на экране (Tooltip не единственный
//    источник смысла);
//  - доступность: фокус с клавиатуры, aria-имя, текстовая альтернатива;
//  - long-label и узкий экран: текст не теряется.

import { render, screen } from "@testing-library/react";
import { FigureFrame, FigureSection } from "./FigureFrame";
import { PLATFORM_NOTICE_TEXT } from "../../print/scientificPresentation";

const LONG_TITLE =
  "Длина этого заголовка заметно превышает обычную ширину узкой панели и должна оставаться читаемой целиком без потери текста";

describe("FigureFrame: дословный колонтитул §5.4", () => {
  test("колонтитул присутствует ровно один раз и байт-равен канону platform_notice/1", () => {
    render(<FigureFrame title="Ряд">тело</FigureFrame>);
    const notices = screen.getAllByTestId("platform-notice");
    expect(notices.length).toBe(1);
    expect(notices[0].textContent).toBe(PLATFORM_NOTICE_TEXT);
    expect(notices[0].textContent).toContain("CISStat DataTime Lab");
  });

  test("FigureSection НЕ выводит колонтитул (составная форма — один общий блок)", () => {
    render(
      <FigureFrame title="Составное представление">
        <FigureSection title="Секция 1">первая</FigureSection>
        <FigureSection title="Секция 2">вторая</FigureSection>
      </FigureFrame>,
    );
    expect(screen.getAllByTestId("platform-notice").length).toBe(1);
    expect(screen.getAllByTestId("figure-section").length).toBe(2);
    const frameText = screen.getByTestId("figure-frame").textContent ?? "";
    // колонтитул встречается в DOM составной формы ровно один раз
    expect(frameText.split(PLATFORM_NOTICE_TEXT).length - 1).toBe(1);
  });
});

describe("FigureFrame: заголовок/подзаголовок/caption/coverage/warnings", () => {
  test("заголовок и подзаголовок (признак/единицы) видимы на экране", () => {
    render(
      <FigureFrame title="Линейный ряд" subtitle="Цена, млн руб.">
        тело
      </FigureFrame>,
    );
    expect(screen.getByTestId("figure-title").textContent).toBe("Линейный ряд");
    expect(screen.getByTestId("figure-subtitle").textContent).toBe("Цена, млн руб.");
  });

  test("caption попадает в figcaption, coverage/warnings — в видимые списки", () => {
    render(
      <FigureFrame
        title="Ряд"
        caption="Источник: результат исследования, freeze-снимок"
        coverage={["Исходные строки: 100 → показано: 90", "Исключено: 10 без даты"]}
        warnings={["Серия содержит разрывы"]}
      >
        тело
      </FigureFrame>,
    );
    expect(screen.getByTestId("figure-caption").textContent).toContain("freeze-снимок");
    const coverage = screen.getByTestId("figure-coverage");
    expect(coverage.textContent).toContain("100");
    expect(coverage.textContent).toContain("10 без даты");
    const warnings = screen.getByTestId("figure-warnings");
    expect(warnings.textContent).toContain("разрывы");
  });
});

describe("FigureFrame: доступность и текстовая альтернатива", () => {
  test("фокус с клавиатуры: tabIndex и видимое aria-имя", () => {
    render(<FigureFrame title="Ряд" ariaLabel="Ряд продаж">тело</FigureFrame>);
    const frame = screen.getByTestId("figure-frame");
    expect(frame.getAttribute("tabindex")).toBe("0");
    expect(frame.getAttribute("aria-label")).toBe("Ряд продаж");
    // нативный фокус (без user-event): элемент доступен для клавиатуры
    (frame as HTMLElement).focus();
    expect(frame).toHaveFocus();
  });

  test("текстовая альтернатива — таблица со значениями (не только Tooltip)", () => {
    render(
      <FigureFrame
        title="Ряд"
        alternative={{
          caption: "Данные ряда",
          head: ["Дата", "Значение"],
          rows: [["2020-01-01", "1,5"], ["2020-01-02", "нет данных"]],
        }}
      >
        тело
      </FigureFrame>,
    );
    const alt = screen.getByTestId("figure-alternative");
    expect(alt.textContent).toContain("Данные ряда");
    expect(alt.textContent).toContain("2020-01-01");
    expect(alt.textContent).toContain("нет данных");
    expect(alt.tagName).toBe("TABLE");
  });
});

describe("FigureFrame: long-label и узкий экран", () => {
  test("длинный заголовок сохраняется в DOM целиком (без скрытого усечения)", () => {
    render(<FigureFrame title={LONG_TITLE}>тело</FigureFrame>);
    expect(screen.getByTestId("figure-title").textContent).toBe(LONG_TITLE);
  });

  test("узкий контейнер не удаляет смысловые элементы", () => {
    render(
      <div style={{ width: 200 }}>
        <FigureFrame
          title={LONG_TITLE}
          coverage={["Показано 3 из 3 точек"]}
          warnings={["Узкий экран"]}
        >
          тело
        </FigureFrame>
      </div>,
    );
    expect(screen.getByTestId("figure-coverage").textContent).toContain("3 из 3");
    expect(screen.getByTestId("figure-warnings").textContent).toContain("Узкий экран");
  });
});

// ── SVIS-05: демо-маркировка (§6 SVIS-05: «Демо используют те же
// presenters, маркируются как демо») ─────────────────────────────────

describe("FigureFrame SVIS-05: отдельная демо-маркировка", () => {
  test("demoLabel рендерит видимую демо-метку (не результат исследования)", () => {
    render(
      <FigureFrame title="Линейный график" demoLabel="Демо-данные (синтетический пример)">
        тело
      </FigureFrame>,
    );
    const badge = screen.getByTestId("figure-demo-badge");
    expect(badge.textContent).toBe("Демо-данные (синтетический пример)");
  });

  test("без demoLabel метки нет (экранный источник не помечается демо)", () => {
    render(<FigureFrame title="Ряд">тело</FigureFrame>);
    expect(screen.queryByTestId("figure-demo-badge")).toBeNull();
  });

  test("демо-форма сохраняет колонтитул §5.4 (тот же presenter, §5.4: «Static demo сохраняет отдельную демо-маркировку»)", () => {
    render(
      <FigureFrame title="Демо" demoLabel="Демо-данные">
        тело
      </FigureFrame>,
    );
    expect(screen.getAllByTestId("platform-notice").length).toBe(1);
    expect(screen.getByTestId("figure-demo-badge")).toBeTruthy();
  });
});

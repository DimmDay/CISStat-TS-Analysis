// packages/ui/components/TsAnalysisUpload.test.tsx
//
// Обновлено под редизайн вкладки «Загрузка» на общий 3-колоночный
// паттерн платформы (степпер слева / Описание+Обзор по центру /
// управление справа) -- см. шапку TsAnalysisUpload.tsx. По умолчанию
// после загрузки активна остановка "Превью датасета"; тесты на "Распределение"/
// "Структура"/"Качество" сначала кликают по соответствующей кнопке
// степпера.

import { render, screen, fireEvent, waitFor, within, act } from "@testing-library/react";
import "@testing-library/jest-dom";
import { TsAnalysisUpload } from "./TsAnalysisUpload";
import { AppShellProvider } from "../context/AppShellContext";
import { progressApiUrl } from "../lib/apiClient";
import { toast } from "sonner";

jest.mock("sonner", () => ({
  toast: { success: jest.fn(), error: jest.fn(), warning: jest.fn() },
}));

// Polyfill: ResizeObserver не определён в jsdom, но нужен Recharts
// ResponsiveContainer (DistributionCharts) -- тот же паттерн, что и в
// TsAnalysisModeling.test.tsx.
global.ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
};

// react-dropzone проверяет dataTransfer.items/types, не только files --
// без этого внутренний фильтр падает на "Array.prototype.some called on
// null or undefined".
function dropFiles(input: Element, files: File[]) {
  fireEvent.drop(input, {
    dataTransfer: {
      files,
      items: files.map((file) => ({ kind: "file", type: file.type, getAsFile: () => file })),
      types: ["Files"],
    },
  });
}

const okUploadResponse = {
  dataset_id: "123",
  name: "test.csv",
  rows: 10,
  columns: 2,
  size_label: "0.01 MB",
  parse_warnings: [] as string[],
  // SVIS-05: честное происхождение -- файловая дорожка (SVIS-02 DatasetInfo);
  // зеркалит аддитивные поля нового UploadResponse
  source_kind: "file",
  source_description: "Загружено из файла",
  preview: {
    head: [
      ["date", "value"],
      ["2023-01-01", "10"],
      ["2023-01-02", "20"],
    ],
    tail: [["2023-01-09", "90"], ["2023-01-10", "100"]],
  },
  columns_info: [
    { name: "date", dtype: "object", type_icon: "datetime", non_null: 10, nulls: 0, unique: 10 },
    { name: "value", dtype: "int64", type_icon: "numeric", non_null: 10, nulls: 0, unique: 10 },
  ],
  quality: {
    cols_with_missing: 1,
    cols_with_outliers: 0,
    rows_total: 10,
    duplicates: 0,
    missing_cols: ["value"],
    outlier_cols: [],
  },
};

const okStatsResponse = {
  columns: [
    {
      name: "value",
      non_null_count: 10,
      stats: {
        mean: 55.5,
        median: 54,
        std: 30.1,
        skewness: 0.1,
        kurtosis: -1.2,
        q1: 32.5,
        q3: 77.5,
        iqr: 45,
        distribution_hint: "Близко к нормальному",
      },
    },
  ],
  min_non_null_for_stats: 2,
};

// Реалистичный ответ GET /dataset/distribution (apps/api/chart_data.py) --
// без него ScatterDistributionChart/HistogramDistributionChart раньше
// падали на data.scatter===undefined (generic-фолбэк ниже отдаёт {}).
const okDistributionResponse = {
  column: "value",
  non_null_count: 10,
  min: 10,
  max: 100,
  scatter: Array.from({ length: 10 }, (_, i) => ({ x: i, y: 10 + i * 10 })),
  scatter_sampled: false,
  scatter_sampling_method: null,
  scatter_original_count: 10,
  histogram: [
    { x0: 10, x1: 55, count: 5 },
    { x0: 55, x1: 100, count: 5 },
  ],
  kde: Array.from({ length: 5 }, (_, i) => ({ x: 10 + i * 20, y: 0.01 * (i + 1) })),
};

// Ответ GET /dataset/structure-detection по умолчанию (см. ветку ниже):
// date уверенно детектирована, группирующей колонки нет -- легитимный
// "(нет)" с confidence 0% (односерийный/однорядный датасет).
const defaultStructureDetection = {
  date_col: { selected: "date", confidence: 95, candidates: [{ name: "date", score: 0.95 }, { name: "value", score: 0.0 }] },
  entity_col: { selected: "(нет)", confidence: 0, candidates: [{ name: "date", score: 0.0 }, { name: "value", score: 0.0 }] },
};

// Сценарий структуры для PROGR-14-A: выбранные значения и raw confidence
// авто-детекта (confidence -- статическая оценка бэкенда, НЕ
// пересчитывается при ручном onChange, 2026-08-14).
interface DetectionScenario {
  dateCol: { selected: string; confidence: number };
  entityCol: { selected: string; confidence: number };
}

function detectionPayload(scenario: DetectionScenario) {
  // UPLOAD-SEM-1: реальные "("-маркеры бэкенд сопровождает ПОЛНЫМ
  // списком кандидатов с нулевыми score (session.py::get_structure_detection:
  // selected="(не использовать)", confidence=0, все колонки score 0) --
  // именно эта форма несёт факт "невозможности определения структуры".
  const noneCandidates = [{ name: "value", score: 0 }];
  return {
    date_col: {
      selected: scenario.dateCol.selected,
      confidence: scenario.dateCol.confidence,
      candidates: scenario.dateCol.selected.startsWith("(") ? noneCandidates : [{ name: scenario.dateCol.selected, score: scenario.dateCol.confidence / 100 }],
    },
    entity_col: {
      selected: scenario.entityCol.selected,
      confidence: scenario.entityCol.confidence,
      candidates: scenario.entityCol.selected.startsWith("(") ? noneCandidates : [{ name: scenario.entityCol.selected, score: scenario.entityCol.confidence / 100 }],
    },
  };
}

// AppShellProvider гидрируется с /v1/session/current при монтировании,
// а после успешного upload компонент сам запрашивает /dataset/stats --
// мокаем обе ручки; конкретные тесты переопределяют /upload под свой сценарий.
// detectionOverride (PROGR-14-A) -- свой сценарий structure-detection.
// stopsOkSequence (PROGR-15-A) -- сценарии приёма POST отчёта остановок:
// каждый вызов берёт следующее значение, последнее повторяется (пустой
// список/не задан -- всегда ok). Ветка "upload-stops" объявлена ДО ветки
// "/upload": подстрока "/upload" ловит и "upload-stops", и именно эта
// коллизия маскировала URL-дефект PROGR-15-A (мок обслуживал мусорный URL).
// UPLOAD-RECOMP-2a: тела POST /date-column (подтверждение структуры) --
// контрактные ассерты confirmed=true; очищается при каждой установке мока.
const dateColumnBodies: unknown[] = [];

function mockFetchSequence(
  uploadResult: unknown,
  uploadOk = true,
  detectionOverride?: DetectionScenario,
  stopsOkSequence?: boolean[],
  uploadResultSequence?: unknown[],
  traceResponse?: unknown,
) {
  let stopsCallsMade = 0;
  let uploadCallsMade = 0;
  dateColumnBodies.length = 0;
  global.fetch = jest.fn((url: string, init?: RequestInit) => {
    if (typeof url === "string" && url.includes("/session/current")) {
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            has_active_dataset: false,
            dataset: null,
            stages: {},
            last_active_stage: null,
            updated_at: null,
          }),
      });
    }
    // UPLOAD-SEM-1: гидратация после «Сменить файл» (activeDataset без
    // uploadData) -- в тестах честно not-ok, чтобы generic-фолбэк ({})
    // не воскрешал фиктивный датасет.
    if (typeof url === "string" && url.endsWith("/session/dataset")) {
      return Promise.resolve({ ok: false, json: () => Promise.resolve(null) });
    }
    if (typeof url === "string" && url.includes("/target-column")) {
      // GET и POST -- одинаковый ответ достаточен для теста: значение
      // уже выбрано (value), useTargetColumn не должен пытаться
      // авто-POST-ить suggested_column поверх реального выбора.
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            target_column: "value",
            suggested_column: "value",
            available_columns: ["value"],
            has_dataset: true,
          }),
      });
    }
    if (typeof url === "string" && url.includes("/dataset/structure-detection")) {
      // Реальный контентный скоринг с бэкенда (2026-08-14, заменил
      // клиентскую эвристику buildDetectionFromColumns) -- окружение
      // теста мокает как раз то, что раньше вычислялось синхронно
      // на клиенте: date-колонка "date" (datetime dtype в okUploadResponse).
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve(detectionOverride ? detectionPayload(detectionOverride) : defaultStructureDetection),
      });
    }
    if (typeof url === "string" && url.includes("/dataset/stats")) {
      return Promise.resolve({ ok: true, json: () => Promise.resolve(okStatsResponse) });
    }
    if (typeof url === "string" && url.includes("/dataset/distribution")) {
      return Promise.resolve({ ok: true, json: () => Promise.resolve(okDistributionResponse) });
    }
    if (typeof url === "string" && url.includes("/dataset/panel-balance")) {
      // В тестовых моках нет реальной группирующей колонки -- фиксируем
      // ответ явно, чтобы не зависеть от generic-фолбэка ниже.
      return Promise.resolve({ ok: true, json: () => Promise.resolve({ balanced: false, n_entities: 0, n_distinct_date_sets: 0 }) });
    }
    if (typeof url === "string" && url.includes("upload-stops")) {
      const ok = stopsOkSequence && stopsOkSequence.length > 0
        ? stopsOkSequence[Math.min(stopsCallsMade, stopsOkSequence.length - 1)]
        : true;
      stopsCallsMade += 1;
      return Promise.resolve({ ok, json: () => Promise.resolve({ reported: 5, run_id: null }) });
    }
    if (typeof url === "string" && url.includes("/trace")) {
      return Promise.resolve({ ok: true, json: () => Promise.resolve(traceResponse ?? { nodes: [] }) });
    }
    if (typeof url === "string" && url.includes("/date-column")) {
      // UPLOAD-RECOMP-2a: подтверждение структуры -- POST /date-column;
      // тела записываются для контрактных ассертов (confirmed=true).
      // GET-профиль (панель паспортов грузит текущий выбор) -- мимо
      // записи: у GET нет тела, контракт -- только на POST.
      if ((init?.method ?? "GET").toUpperCase() === "POST") {
        let parsedBody: unknown = {};
        try {
          parsedBody = JSON.parse(String(init?.body ?? "{}"));
        } catch {
          parsedBody = {};
        }
        dateColumnBodies.push(parsedBody);
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({ date_column: "date", has_dataset: true }) });
    }
    if (typeof url === "string" && url.includes("/upload")) {
      const result = uploadResultSequence && uploadResultSequence.length > 0
        ? uploadResultSequence[Math.min(uploadCallsMade, uploadResultSequence.length - 1)]
        : uploadResult;
      uploadCallsMade += 1;
      return Promise.resolve({ ok: uploadOk, json: () => Promise.resolve(result) });
    }
    return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
  }) as jest.Mock;
}

describe("TsAnalysisUpload", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockFetchSequence(okUploadResponse);
  });

  it("should render the upload dropzone before any file is uploaded", () => {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    expect(screen.getByText(/Источник данных/)).toBeInTheDocument();
    expect(screen.getByText(/Перетащите файл сюда/)).toBeInTheDocument();
  });

  it("shows 4 demo datasets below the dropzone; forecast monitor is FIRST (задача 2026-09-16)", () => {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    expect(screen.getByTestId("demo-dataset-forecast_monitor_n150")).toBeInTheDocument();
    expect(screen.getByTestId("demo-dataset-retail_revenue")).toBeInTheDocument();
    expect(screen.getByTestId("demo-dataset-energy_consumption")).toBeInTheDocument();
    expect(screen.getByTestId("demo-dataset-finance_ohlcv")).toBeInTheDocument();

    // Порядок: forecast monitor -- ПЕРВАЯ карточка демо-ряда.
    const demoCards = screen.getAllByTestId(/^demo-dataset-/);
    expect(demoCards[0]).toBe(screen.getByTestId("demo-dataset-forecast_monitor_n150"));

    // Univariate TS теперь у двух датасетов (forecast monitor + retail),
    // panel/multivariate -- по одному.
    expect(screen.getAllByText("Univariate TS")).toHaveLength(2);
    expect(screen.getByText("Panel Data — Balanced")).toBeInTheDocument();
    expect(screen.getByText("Multivariate TS")).toBeInTheDocument();
  });

  it("clicking the forecast monitor demo card uploads forecast_monitor_synthetic_n150.csv through the real doUpload pipeline", async () => {
    mockFetchSequence(okUploadResponse);

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    fireEvent.click(screen.getByTestId("demo-dataset-forecast_monitor_n150"));

    // Тот же индикатор загрузки и та же итоговая карточка, что и при
    // обычной drag-and-drop загрузке -- demo-режим не имитация.
    // SVIS-05: имя датасета теперь легитимно видимо и в caption источника
    // научного FigureFrame -- getAllByText сохраняет инвариант «имя видно».
    await waitFor(() => {
      expect(screen.getAllByText(/test\.csv/).length).toBeGreaterThan(0);
    });

    // Файл, ушедший в POST /upload -- именно forecast_monitor_synthetic_n150.csv.
    const uploadCall = (global.fetch as jest.Mock).mock.calls.find(
      ([url]) => typeof url === "string" && url.includes("/upload")
    );
    expect(uploadCall).toBeTruthy();
    const body = uploadCall![1].body as FormData;
    const sentFile = body.get("file") as File;
    expect(sentFile).toBeTruthy();
    expect(sentFile.name).toBe("forecast_monitor_synthetic_n150.csv");
  });

  it("clicking a demo dataset card uploads it through the real doUpload pipeline", async () => {
    mockFetchSequence(okUploadResponse);

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    fireEvent.click(screen.getByTestId("demo-dataset-retail_revenue"));

    // Тот же индикатор загрузки и та же итоговая карточка, что и при
    // обычной drag-and-drop загрузке -- demo-режим не имитация, а
    // реальный doUpload(file) с сгенерированным CSV.
    // SVIS-05: имя датасета легитимно видно и в caption источника
    // FigureFrame -- getAllByText сохраняет инвариант «имя видно».
    await waitFor(() => {
      expect(screen.getAllByText(/test\.csv/).length).toBeGreaterThan(0);
    });
  });

  it("should show uploaded file name in the success summary", async () => {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    const file = new File(["a,b\n1,2"], "test.csv", { type: "text/csv" });
    dropFiles(screen.getByTestId("dropzone-input"), [file]);

    await waitFor(() => {
      expect(screen.getByText("test.csv")).toBeInTheDocument();
    });
  });

  it("should show the 3-column layout with stepper stops after upload (default: Обзор)", async () => {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => {
      // Степпер: все 4 остановки (labels — см. STOPS в TsAnalysisUpload.tsx)
      expect(screen.getByText("Превью датасета")).toBeInTheDocument();
      expect(screen.getByText("Распределение")).toBeInTheDocument();
      expect(screen.getByText("Структура")).toBeInTheDocument();
      expect(screen.getByText("Качество")).toBeInTheDocument();
      // По умолчанию активна первая остановка -- превью-таблица видна сразу
      expect(screen.getByText("date")).toBeInTheDocument();
      expect(screen.getByRole("heading", { name: "Паспорт свойств ряда: Загрузка" })).toBeInTheDocument();
    });
  });

  it("should show real descriptive statistics on the Распределение stop", async () => {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Распределение")).toBeInTheDocument());

    fireEvent.click(screen.getByText("Распределение"));

    await waitFor(() => {
      expect(screen.getByText("Близко к нормальному")).toBeInTheDocument();
      expect(screen.getByText("55,5")).toBeInTheDocument(); // toLocaleString("ru-RU") -> запятая
    });
  });

  it("should render real Recharts charts (not placeholders) on the Распределение stop", async () => {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Распределение")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Распределение"));

    await waitFor(() => {
      // Плейсхолдер-тексты (см. историю: "[ x=index, y=... ]" и т.п.) не
      // должны присутствовать -- реальные графики их заменили.
      expect(screen.queryByText(/\[ x=index/)).not.toBeInTheDocument();
      expect(screen.queryByText(/nbins=30/)).not.toBeInTheDocument();
      expect(screen.queryByText(/KDE curve/)).not.toBeInTheDocument();
    });
  });

  it("should show structure detection and structural class on the Структура stop", async () => {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Структура")).toBeInTheDocument());

    fireEvent.click(screen.getByText("Структура"));

    await waitFor(() => {
      expect(screen.getByText("Колонка даты")).toBeInTheDocument();
      expect(screen.getByText("Группирующая колонка")).toBeInTheDocument();
      expect(screen.getByText("Структурный класс данных")).toBeInTheDocument();
    });
  });

  it("should show the structural class decision schema (visual reference) on the Структура stop", async () => {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Структура")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Структура"));

    await waitFor(() => {
      // Заголовок и хотя бы несколько правил дерева решений реально в DOM
      expect(screen.getByText("Определение структуры данных")).toBeInTheDocument();
      expect(screen.getByText("Нет даты И нет группировки")).toBeInTheDocument();
      expect(screen.getByText("Cross-Sectional")).toBeInTheDocument();
      expect(screen.getByText("Balanced")).toBeInTheDocument();
      expect(screen.getByText("Unbalanced")).toBeInTheDocument();
      expect(screen.getByText("Spatio-Temporal")).toBeInTheDocument();
      expect(screen.getByText("Event Time Series")).toBeInTheDocument();
    });
  });

  it("should show quality teaser with a one-line summary on the Качество stop", async () => {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Качество")).toBeInTheDocument());

    fireEvent.click(screen.getByText("Качество"));

    await waitFor(() => {
      expect(screen.getByText(/см\. Валидация/)).toBeInTheDocument();
    });
  });

  it("should show the «Перейти к валидации» invitation button at the bottom of the stepper regardless of the active stop", async () => {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Качество")).toBeInTheDocument());

    // Паттерн "Ведём исследователя за руку": кнопка внизу степпера видна
    // сразу после загрузки (остановка по умолчанию "Превью датасета"),
    // не только на последней остановке "Качество".
    const invite = screen.getByRole("link", { name: /Перейти к валидации/ });
    expect(invite).toHaveAttribute("href", "/validation");
  });

  it("should show a technical parse-warning banner when the backend reports one", async () => {
    mockFetchSequence({ ...okUploadResponse, parse_warnings: ["Возможна проблема с кодировкой файла — обнаружены нечитаемые символы (�)"] });

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);

    await waitFor(() => {
      expect(screen.getByText(/проблема с кодировкой/)).toBeInTheDocument();
    });
  });

  it("should reject files > 4MB", async () => {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File([new ArrayBuffer(5 * 1024 * 1024)], "large.csv", { type: "text/csv" })]);
    await waitFor(() => {
      expect(screen.getByText(/Файл слишком большой/)).toBeInTheDocument();
    });
  });

  it("should reject unsupported file formats", async () => {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["plain text"], "test.txt", { type: "text/plain" })]);
    await waitFor(() => {
      expect(screen.getByText(/Неподдерживаемый формат/)).toBeInTheDocument();
    });
  });

  it("should show error toast on upload failure (FastAPI {detail: ...} shape)", async () => {
    mockFetchSequence({ detail: "Ошибка сервера" }, false);

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);

    await waitFor(() => {
      expect(toast.error).toHaveBeenCalledWith(expect.stringContaining("Ошибка сервера"));
    });
  });

  function mockUploadFailure(status: number, payload: unknown, invalidJson = false) {
    const fallback = global.fetch;
    const json = jest.fn(() => invalidJson
      ? Promise.reject(new SyntaxError("Not JSON"))
      : Promise.resolve(payload));
    global.fetch = jest.fn((url: string, init?: RequestInit) =>
      typeof url === "string" && url.endsWith("/upload")
        ? Promise.resolve({ ok: false, status, json })
        : fallback(url, init)) as jest.Mock;
    return json;
  }

  it.each([false, true])("explains HTTP 401 and offers top-level login (invalid JSON: %s)", async (invalidJson) => {
    const json = mockUploadFailure(401, { detail: { code: "authentication_required" } }, invalidJson);
    render(<AppShellProvider><TsAnalysisUpload /></AppShellProvider>);
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    const link = await screen.findByRole("link", { name: "Войти в аккаунт" });
    expect(link).toHaveAttribute("href", "/login?return_to=%2Fupload");
    expect(link).toHaveAttribute("target", "_top");
    expect(screen.getByRole("alert")).toHaveTextContent("Для загрузки датасета необходимо войти в аккаунт");
    expect(screen.getByRole("alert")).toHaveTextContent("После входа выберите файл повторно");
    expect(toast.error).toHaveBeenCalledWith(expect.stringContaining("необходимо войти"));
    expect(json).not.toHaveBeenCalled();
    expect((global.fetch as jest.Mock).mock.calls.filter(([url, init]) =>
      typeof url === "string" && url.endsWith("/upload") && init?.method === "POST")).toHaveLength(1);
  });

  it.each([
    [403, { detail: { code: "forbidden", message: "Недостаточно прав для загрузки" } }, "Недостаточно прав для загрузки"],
    [403, { detail: { code: "csrf_invalid", message: "Запрос отклонён" } }, "Обновите страницу"],
    [403, null, "Недостаточно прав для загрузки датасета"],
    [503, { detail: { code: "auth_authority_unavailable" } }, "Сервис загрузки временно недоступен"],
    [400, { detail: { code: "invalid_file", message: "Некорректный CSV" } }, "Некорректный CSV"],
  ])("explains HTTP %s without proposing login", async (status, payload, message) => {
    mockUploadFailure(status as number, payload);
    render(<AppShellProvider><TsAnalysisUpload /></AppShellProvider>);
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent(message as string));
    expect(screen.queryByRole("link", { name: "Войти в аккаунт" })).not.toBeInTheDocument();
  });

  it("clears a previous login prompt when a later upload fails for another reason", async () => {
    mockUploadFailure(401, null);
    render(<AppShellProvider><TsAnalysisUpload /></AppShellProvider>);
    const file = new File(["a,b\n1,2"], "test.csv", { type: "text/csv" });
    dropFiles(screen.getByTestId("dropzone-input"), [file]);
    await screen.findByRole("link", { name: "Войти в аккаунт" });
    mockUploadFailure(400, { detail: "Проверьте формат файла" });
    dropFiles(screen.getByTestId("dropzone-input"), [file]);
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Проверьте формат файла"));
    expect(screen.queryByRole("link", { name: "Войти в аккаунт" })).not.toBeInTheDocument();
  });

  it("should show a readable message (not [object Object]) on FastAPI 422 structured validation errors", async () => {
    // Регрессия: require_api_key на /v1/public/* отдаёт 422 с detail в
    // виде массива {loc,msg,type}, а не строкой -- раньше это превращалось
    // в "[object Object]" (см. чат: реальный баг на проде).
    mockFetchSequence(
      { detail: [{ loc: ["header", "x-api-key"], msg: "field required", type: "value_error.missing" }] },
      false
    );

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);

    await waitFor(() => {
      expect(toast.error).toHaveBeenCalledWith(expect.stringContaining("field required"));
      expect(toast.error).not.toHaveBeenCalledWith(expect.stringContaining("[object Object]"));
    });
  });

  // ── useTargetColumn: единый "исследуемый признак" (2026-08-14) ──
  // Регрессия на реальный баг: FAO-датасет (Country/Year/Price) показывал
  // Year в селекторе вместо Price при возврате на вкладку.

  // PROGR-25-B (правка R1 акта, spec_progress_target_column.md §4-B):
  // тихий авто-POST хука СНЯТ ПОЛНОСТЬЮ -- авто-фиксация признака стала
  // исключительной компетенцией бэкенда (PROGR-25-A: при загрузке, ровно
  // один кандидат). Рекомендация (suggested_column) остаётся
  // ОТОБРАЖАЕМОЙ в селекторе; фиксация -- только ручной выбор
  // (POST setColumn). История FAO-регрессии (Year vs Price) сохранена
  // в комментарии выше: сегодня «рекомендует Price» -- честная
  // рекомендация бэкенда, отображаемая без персистенции.
  it("displays suggested_column in the selector without persisting when target_column is not set (PROGR-25-B: авто-POST снят, R1)", async () => {
    const targetColumnCalls: string[] = [];
    global.fetch = jest.fn((url: string, init?: RequestInit) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        targetColumnCalls.push(init?.method ?? "GET");
        if (init?.method === "POST") {
          // Сервер ответит, если POST придёт -- тест обязан это поймать:
          // тихой фиксации быть не должно.
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ target_column: "Price", suggested_column: "Price", available_columns: ["Year", "Price"], has_dataset: true }),
          });
        }
        // GET: неоднозначный случай -- target не зафиксирован (две
        // числовых), рекомендация бэкенда: Price.
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: null, suggested_column: "Price", available_columns: ["Year", "Price"], has_dataset: true }),
        });
      }
      if (typeof url === "string" && url.includes("/upload")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              ...okUploadResponse,
              columns_info: [
                { name: "Year", dtype: "int64", type_icon: "numeric", non_null: 10, nulls: 0, unique: 10 },
                { name: "Price", dtype: "float64", type_icon: "numeric", non_null: 10, nulls: 0, unique: 10 },
              ],
            }),
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["Year,Price\n2020,65.9"], "fao.csv", { type: "text/csv" })]);

    await waitFor(() => {
      // Рекомендация бэкенда отображается в селекторе (НЕ Year --
      // первая числовая по порядку датафрейма, а Price --
      // suggested_column), но НЕ персистится.
      expect(screen.getByDisplayValue("Price")).toBeInTheDocument();
    });
    // Тихой фиксации нет: монтирование вкладки и рефетч после загрузки
    // выполняют только GET -- НИ ОДНОГО POST (R1). Число GET не пиним:
    // хук фетчит при маунте + после upload-рефетча (оба легитимны).
    expect(targetColumnCalls.length).toBeGreaterThan(0);
    expect(targetColumnCalls).not.toContain("POST");
    // Бейдж «выбрано автоматически» НЕ показан: ничего не зафиксировано
    // (в отличие от старого авто-POST); отображение -- рекомендация.
    expect(screen.queryByTestId("auto-selected-hint")).toBeNull();
  });

  it("shows the backend auto-fix origin badge when the backend reports source=auto (PROGR-25-A/B)", async () => {
    // Бэкенд авто-фиксировал признак при загрузке (ровно один кандидат):
    // GET возвращает target с source="auto" -- бейдж «выбрано
    // автоматически» честно отражает ФАКТ бэкенда, а не действие хука.
    global.fetch = jest.fn((url: string) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              target_column: "value",
              target_column_source: "auto",
              suggested_column: "value",
              available_columns: ["value"],
              has_dataset: true,
            }),
        });
      }
      if (typeof url === "string" && url.includes("/upload")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              ...okUploadResponse,
              columns_info: [
                { name: "value", dtype: "float64", type_icon: "numeric", non_null: 10, nulls: 0, unique: 10 },
              ],
            }),
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["value\n1"], "n150.csv", { type: "text/csv" })]);

    await waitFor(() => {
      expect(screen.getByDisplayValue("value")).toBeInTheDocument();
    });
    expect(screen.getByTestId("auto-selected-hint")).toBeInTheDocument();
  });

  it("shows a warning toast when a previously selected column is reset by uploading a new dataset", async () => {
    let uploadCount = 0;
    global.fetch = jest.fn((url: string, init?: RequestInit) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        if (init?.method === "POST") {
          const body = JSON.parse((init.body as string) ?? "{}");
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ target_column: body.column, suggested_column: body.column, available_columns: ["Volume"], has_dataset: true }),
          });
        }
        // До первой загрузки -- нет датасета вообще.
        if (uploadCount === 0) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ target_column: null, suggested_column: null, available_columns: [], has_dataset: false }),
          });
        }
        // После первой загрузки -- Price уже выбран (реалистично: POST
        // уже случился при первой загрузке, GET отражает сохранённое состояние).
        if (uploadCount === 1) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ target_column: "Price", suggested_column: "Price", available_columns: ["Year", "Price"], has_dataset: true }),
          });
        }
        // После второй загрузки (другой датасет) -- backend сбросил
        // target_column (Price отсутствует в новом файле).
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: null, suggested_column: "Volume", available_columns: ["Volume"], has_dataset: true }),
        });
      }
      if (typeof url === "string" && url.includes("/upload")) {
        uploadCount += 1;
        const columnsInfo =
          uploadCount === 1
            ? [
                { name: "Year", dtype: "int64", type_icon: "numeric", non_null: 10, nulls: 0, unique: 10 },
                { name: "Price", dtype: "float64", type_icon: "numeric", non_null: 10, nulls: 0, unique: 10 },
              ]
            : [{ name: "Volume", dtype: "float64", type_icon: "numeric", non_null: 10, nulls: 0, unique: 10 }];
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ ...okUploadResponse, name: `dataset-${uploadCount}.csv`, columns_info: columnsInfo }),
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    // Первая загрузка -- Price устанавливается
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a"], "fao.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByDisplayValue("Price")).toBeInTheDocument());

    // Dropzone скрыт после успешной загрузки (3-колоночный layout результата) --
    // "Сменить файл" возвращает к форме загрузки (handleReset).
    fireEvent.click(screen.getAllByText("Сменить файл")[0]);
    await waitFor(() => expect(screen.getByTestId("dropzone-input")).toBeInTheDocument());

    // Вторая загрузка -- другой датасет, Price отсутствует
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a"], "other.csv", { type: "text/csv" })]);

    await waitFor(() => {
      expect(toast.warning).toHaveBeenCalledWith(expect.stringContaining("Price"));
    });
  });

  // ── Остановка «График» (2026-08-14) ──

  it("shows the Chart stop between Превью and Распределение with a real line chart when date column is confident", async () => {
    global.fetch = jest.fn((url: string) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: "value", suggested_column: "value", available_columns: ["value"], has_dataset: true }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/structure-detection")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              date_col: { selected: "date", confidence: 95, candidates: [{ name: "date", score: 0.95 }] },
              entity_col: { selected: "(нет)", confidence: 0, candidates: [] },
            }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/timeseries")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              column: "value",
              date_column: "date",
              points: [
                { x: "2023-01-01T00:00:00", y: 10 },
                { x: "2023-01-02T00:00:00", y: 20 },
              ],
              sampled: false,
              sampling_method: null,
              original_count: 2,
              was_resorted: false,
            }),
        });
      }
      if (typeof url === "string" && url.includes("/upload")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okUploadResponse) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["date,value\n2023-01-01,10"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("График")).toBeInTheDocument());

    // "График" стоит между "Превью датасета" и "Распределение" в степпере
    const stepperButtons = screen.getAllByRole("button").map((b) => b.textContent);
    const chartIdx = stepperButtons.findIndex((t) => t?.includes("График"));
    const overviewIdx = stepperButtons.findIndex((t) => t?.includes("Превью датасета"));
    const distributionIdx = stepperButtons.findIndex((t) => t?.includes("Распределение"));
    expect(chartIdx).toBeGreaterThan(overviewIdx);
    expect(chartIdx).toBeLessThan(distributionIdx);

    fireEvent.click(screen.getByText("График"));

    await waitFor(() => {
      expect(screen.getByText(/2 точек/)).toBeInTheDocument();
    });
    // Плейсхолдер "нет уверенной даты" НЕ должен показываться -- date
    // колонка в okUploadResponse имеет type_icon="datetime" (confidence=80)
    expect(screen.queryByText(/Дата не определена уверенно/)).not.toBeInTheDocument();
  });

  it("shows 'no confident date' message instead of chart when no datetime column detected", async () => {
    global.fetch = jest.fn((url: string) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: "value", suggested_column: "value", available_columns: ["value"], has_dataset: true }),
        });
      }
      if (typeof url === "string" && url.includes("/upload")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              ...okUploadResponse,
              // Ни одной datetime-колонки -- низкая уверенность (25)
              columns_info: [
                { name: "a", dtype: "int64", type_icon: "numeric", non_null: 10, nulls: 0, unique: 10 },
                { name: "value", dtype: "int64", type_icon: "numeric", non_null: 10, nulls: 0, unique: 10 },
              ],
            }),
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,value\n1,10"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("График")).toBeInTheDocument());
    fireEvent.click(screen.getByText("График"));

    await waitFor(() => {
      expect(screen.getByText(/Дата не определена уверенно/)).toBeInTheDocument();
    });
  });

  it("decomposition is lazy: computed only after clicking 'Считать декомпозицию', shows honest applicable=false state", async () => {
    global.fetch = jest.fn((url: string) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: "value", suggested_column: "value", available_columns: ["value"], has_dataset: true }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/structure-detection")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              date_col: { selected: "date", confidence: 95, candidates: [{ name: "date", score: 0.95 }] },
              entity_col: { selected: "(нет)", confidence: 0, candidates: [] },
            }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/timeseries")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({ column: "value", date_column: "date", points: [{ x: "2023-01-01T00:00:00", y: 1 }], sampled: false, sampling_method: null, original_count: 1, was_resorted: false }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/decomposition")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              applicable: false,
              reason: "Частота данных (YS-JAN) не поддерживает внутрипериодную сезонность",
              frequency: "YS-JAN",
              frequency_label: null,
              period_used: null,
              n_points: 0,
              method: null,
              trend_pct: null,
              seasonal_pct: null,
              cyclical_pct: null,
              resid_pct: null,
            }),
        });
      }
      if (typeof url === "string" && url.includes("/upload")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okUploadResponse) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["date,value\n2023-01-01,10"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("График")).toBeInTheDocument());
    fireEvent.click(screen.getByText("График"));

    // До клика -- кнопка есть, бейджей нет (ленивый расчёт)
    const computeBtn = await screen.findByText("Считать декомпозицию");
    expect(screen.queryByText("Тренд")).not.toBeInTheDocument();

    fireEvent.click(computeBtn);

    await waitFor(() => {
      expect(screen.getByText(/Декомпозиция неприменима/)).toBeInTheDocument();
      expect(screen.getByText(/внутрипериодную сезонность/)).toBeInTheDocument();
    });
  });

// Общий мок для тестов, где декомпозиция реально применима (STL,
// оба эндпоинта -- бейджи и график компонент -- возвращают согласованные
// applicable=true данные на 24 месячных точках). Вынесен в helper,
// т.к. используется несколькими тестами (применимая декомпозиция +
// чекбоксы выбора компонент).
function mockApplicableDecompositionFetch() {
  global.fetch = jest.fn((url: string) => {
    if (typeof url === "string" && url.includes("/session/current")) {
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
      });
    }
    if (typeof url === "string" && url.includes("/target-column")) {
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ target_column: "value", suggested_column: "value", available_columns: ["value"], has_dataset: true }),
      });
    }
    if (typeof url === "string" && url.includes("/dataset/structure-detection")) {
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            date_col: { selected: "date", confidence: 95, candidates: [{ name: "date", score: 0.95 }] },
            entity_col: { selected: "(нет)", confidence: 0, candidates: [] },
          }),
      });
    }
    if (typeof url === "string" && url.includes("/dataset/timeseries")) {
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            column: "value", date_column: "date",
            points: [{ x: "2018-01-01T00:00:00", y: 1 }, { x: "2018-02-01T00:00:00", y: 2 }],
            sampled: false, sampling_method: null, original_count: 2, was_resorted: false,
          }),
      });
    }
    // ВАЖНО: /dataset/decomposition-series -- более специфичный путь,
    // должен проверяться ПЕРЕД /dataset/decomposition (иначе includes()
    // ложно поймает series-запрос в ветку бейджей).
    if (typeof url === "string" && url.includes("/dataset/decomposition-series")) {
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            applicable: true,
            reason: null,
            method: "STL",
            sampled: false,
            sampling_method: null,
            original_count: 24,
            points: [
              { x: "2018-01-01T00:00:00", trend: 100.1, seasonal: -0.5, cyclical: 0.0, resid: 0.2 },
              { x: "2018-02-01T00:00:00", trend: 100.6, seasonal: 1.2, cyclical: 0.1, resid: -0.1 },
            ],
          }),
      });
    }
    if (typeof url === "string" && url.includes("/dataset/decomposition")) {
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            applicable: true,
            reason: null,
            frequency: "MS",
            frequency_label: "месячная (годовая сезонность)",
            period_used: 12,
            n_points: 24,
            method: "STL",
            trend_pct: 46.5,
            seasonal_pct: 46.8,
            cyclical_pct: 5.9,
            resid_pct: 0.8,
          }),
      });
    }
    if (typeof url === "string" && url.includes("/upload")) {
      return Promise.resolve({ ok: true, json: () => Promise.resolve(okUploadResponse) });
    }
    return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
  }) as unknown as typeof fetch;
}

  it("clicking 'Считать декомпозицию' shows the additional decomposed-series chart with legend (Тренд/Сезонность/Цикличность/Остаток), original chart untouched", async () => {
    mockApplicableDecompositionFetch();

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["date,value\n2023-01-01,10"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("График")).toBeInTheDocument());
    fireEvent.click(screen.getByText("График"));

    // Исходный линейный график ("2 точек") должен присутствовать И ДО,
    // И ПОСЛЕ клика по декомпозиции -- "исходный график остаётся как есть".
    await waitFor(() => expect(screen.getByText(/2 точек/)).toBeInTheDocument());

    const computeBtn = await screen.findByText("Считать декомпозицию");
    fireEvent.click(computeBtn);

    // Бейджи (уже было) + НОВЫЙ график компонент под ними. "Тренд" теперь
    // легитимно встречается 2 раза (бейдж + подпись чекбокса выбора
    // компонент, без эмодзи-разметки после правки 2026-08-19) --
    // getAllByText, не getByText.
    await waitFor(() => {
      expect(screen.getAllByText("Тренд").length).toBeGreaterThanOrEqual(1);
    });
    // Recharts Legend/оси -- внутренний SVG, зависящий от реального layout
    // контейнера (ResponsiveContainer получает 0x0 в jsdom, см. warning
    // "width(0) and height(0)" -- та же особенность окружения, что и у
    // остальных Recharts-графиков в этом наборе). Проверяем то, что
    // рендерится независимо от layout -- подпись графика (обычный <p>,
    // не SVG) и наличие контейнера графика в DOM.
    expect(screen.getByText(/Цикличность — оценочная эвристика/)).toBeInTheDocument();

    // Исходный график ("2 точек" в его подписи) И новый график компонент
    // (тоже "2 точек" в его подписи, я замокал 2 точки series) -- оба
    // на месте одновременно, исходный график НЕ пропал.
    expect(screen.getAllByText(/2 точек/).length).toBe(2);
  });

  it("component visibility checkboxes default to Trend+Seasonal ON, Cyclical+Residual OFF (same as legacy Streamlit)", async () => {
    mockApplicableDecompositionFetch();

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["date,value\n2023-01-01,10"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("График")).toBeInTheDocument());
    fireEvent.click(screen.getByText("График"));

    const computeBtn = await screen.findByText("Считать декомпозицию");
    fireEvent.click(computeBtn);

    await waitFor(() => expect(screen.getByTestId("decomposition-toggle-trend")).toBeInTheDocument());

    expect(screen.getByTestId("decomposition-toggle-trend")).toBeChecked();
    expect(screen.getByTestId("decomposition-toggle-seasonal")).toBeChecked();
    expect(screen.getByTestId("decomposition-toggle-cyclical")).not.toBeChecked();
    expect(screen.getByTestId("decomposition-toggle-resid")).not.toBeChecked();
  });

  it("unchecking a component checkbox toggles it (user controls which components to compare)", async () => {
    mockApplicableDecompositionFetch();

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["date,value\n2023-01-01,10"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("График")).toBeInTheDocument());
    fireEvent.click(screen.getByText("График"));
    fireEvent.click(await screen.findByText("Считать декомпозицию"));

    const trendToggle = await screen.findByTestId("decomposition-toggle-trend");
    const cyclicalToggle = screen.getByTestId("decomposition-toggle-cyclical");

    expect(trendToggle).toBeChecked();
    fireEvent.click(trendToggle);
    expect(trendToggle).not.toBeChecked();

    expect(cyclicalToggle).not.toBeChecked();
    fireEvent.click(cyclicalToggle);
    expect(cyclicalToggle).toBeChecked();
  });

  it("real FAO-style dataset (Country/Year/Price): Year is auto-detected as date, chart works WITHOUT manual correction on Структура", async () => {
    // Регресс на реальный сценарий из чата: раньше Country/Price
    // получали абсурдные score (0.90/0.50) от позиционной клиентской
    // эвристики, Year не определялся уверенно вообще, и даже после
    // ручной коррекции на «Структуре» остановка «График» не менялась
    // (баг confidence, не пересчитываемого при onChange). Оба бага
    // исправлены -- этот тест проверяет, что теперь ничего чинить
    // руками не нужно: реальный backend-скоринг сразу даёт Year.
    global.fetch = jest.fn((url: string) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: "Price", suggested_column: "Price", available_columns: ["Year", "Price"], has_dataset: true }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/structure-detection")) {
        // Реальный контентный скоринг с бэкенда (app/data/detectors.py::
        // score_all_columns_as_date) -- Country/Price честно 0.0, Year высокий.
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              date_col: {
                selected: "Year",
                confidence: 100,
                candidates: [
                  { name: "Year", score: 1.0 },
                  { name: "Country", score: 0.0 },
                  { name: "Price", score: 0.0 },
                ],
              },
              entity_col: {
                selected: "Country",
                confidence: 100,
                candidates: [
                  { name: "Country", score: 1.0 },
                  { name: "Price", score: 0.0 },
                ],
              },
            }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/timeseries")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              column: "Price", date_column: "Year",
              points: [{ x: "1994-01-01T00:00:00", y: 65.9 }, { x: "1995-01-01T00:00:00", y: 70.1 }],
              sampled: false, sampling_method: null, original_count: 2, was_resorted: false,
            }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/panel-balance")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ balanced: true, n_entities: 3, n_distinct_date_sets: 1 }) });
      }
      if (typeof url === "string" && url.includes("/upload")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              ...okUploadResponse,
              columns_info: [
                { name: "Country", dtype: "object", type_icon: "categorical", non_null: 30, nulls: 0, unique: 3 },
                { name: "Year", dtype: "int64", type_icon: "numeric", non_null: 30, nulls: 0, unique: 30 },
                { name: "Price", dtype: "float64", type_icon: "numeric", non_null: 30, nulls: 0, unique: 30 },
              ],
            }),
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );

    dropFiles(screen.getByTestId("dropzone-input"), [new File(["Country,Year,Price\nRU,1994,65.9"], "fao.csv", { type: "text/csv" })]);

    // Остановка «Структура»: НЕ Country (0.90 в старом баге), НЕ Price
    // (0.50) -- Year с высокой уверенностью, без единого ручного клика.
    await waitFor(() => expect(screen.getByText("Структура")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Структура"));
    await waitFor(() => {
      expect(screen.getByDisplayValue("Year")).toBeInTheDocument();
    });

    // Остановка «График»: работает СРАЗУ, без захода на «Структуру» и
    // ручной коррекции (старый баг: confidence не обновлялся при onChange,
    // "ничего не меняется" после ручного выбора Year).
    fireEvent.click(screen.getByText("График"));
    await waitFor(() => {
      expect(screen.queryByText(/Дата не определена уверенно/)).not.toBeInTheDocument();
      expect(screen.getByText(/2 точек/)).toBeInTheDocument();
    });
  });

  it("shows real frequency from backend on Структура (not hardcoded 'D — ежедневная')", async () => {
    // Регресс на реальный баг: годовой FAO-датасет показывал
    // "D — ежедневная" (захардкоженная заглушка на фронте, убрана
    // 2026-08-14) вместо реальной "Y — годовая".
    global.fetch = jest.fn((url: string) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: "Price", suggested_column: "Price", available_columns: ["Year", "Price"], has_dataset: true }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/structure-detection")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              date_col: { selected: "Year", confidence: 100, candidates: [{ name: "Year", score: 1.0 }] },
              entity_col: { selected: "(нет)", confidence: 0, candidates: [] },
              frequency: { selected: "Y — годовая (начало года)", code: "YS-JAN", confidence: 100 },
            }),
        });
      }
      if (typeof url === "string" && url.includes("/upload")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              ...okUploadResponse,
              columns_info: [
                { name: "Year", dtype: "int64", type_icon: "numeric", non_null: 30, nulls: 0, unique: 30 },
                { name: "Price", dtype: "float64", type_icon: "numeric", non_null: 30, nulls: 0, unique: 30 },
              ],
            }),
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["Year,Price\n1994,65.9"], "fao.csv", { type: "text/csv" })]);

    await waitFor(() => expect(screen.getByText("Структура")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Структура"));

    await waitFor(() => {
      expect(screen.getByDisplayValue(/Y — годовая/)).toBeInTheDocument();
    });
    expect(screen.queryByDisplayValue(/D — ежедневная/)).not.toBeInTheDocument();
  });
});

// ── Зелёная подсветка пройденных остановок степпера (паттерн Моделирования) ──
//
// Фоновый долг: паттерн перенесён с вкладки «Моделирование» (эталон,
// TsAnalysisModeling) и уже применён к «Разведочному EDA» (Task EDA-2),
// «Предобработке» (Task PREPR-1) и «Валидации» (Task VALID-1); «Загрузка»
// оставалась единственной вкладкой 3-колоночного паттерна без него.
// Контракт: «Если остановка степпера пройдена и имеет зелёную галочку
// (status === "done"), кнопка остановки окрашивается в светло-зелёный цвет
// и текст становится зелёным. При других статусах кнопка не окрашивается».
// Ветка done в className степпер-кнопки: bg-green-50 border-green-200
// text-green-800; активная остановка (bg-brand text-white) сохраняет
// приоритет индиго при любом её статусе -- как в эталоне.
//
// Специфика «Загрузки» (UPLOAD-SEM-1, 2026-10-20): остановки модуля
// ознакомительные -- статусы done/pending ПО ФАКТУ ПРОСМОТРА (паттерн
// EDA PROGR-18: «аналитик открыл и результат показан»), и только
// факт-решение «Структуры» несёт warning (PROGR-14-A) и НОВЫЙ error
// (невозможность определения структуры). После загрузки просмотрена
// только дефолтная «Превью датасета»; «График»/«Распределение»/
// «Качество» -- pending до открытия. Кейсы ниже покрывают матрицу
// статус x активность для всех пяти остановок; error-критерий --
// в блоке UPLOAD-SEM-1 «Структуры».

async function renderUploaded(uploadResult: unknown = okUploadResponse) {
  mockFetchSequence(uploadResult);
  render(
    <AppShellProvider>
      <TsAnalysisUpload />
    </AppShellProvider>
  );
  dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
  await waitFor(() => expect(screen.getByText("Превью датасета")).toBeInTheDocument());
}

describe("TsAnalysisUpload — зелёная подсветка пройденных остановок степпера (паттерн Моделирования)", () => {
  it("после загрузки просмотрена только дефолтная «Превью датасета» (активная, индиго); непросмотренные -- белые, «Качество» больше не warning по счётчикам", async () => {
    await renderUploaded();

    const activeButton = screen.getByRole("button", { name: /^Превью датасета/ });
    expect(activeButton).toHaveClass("bg-brand", "text-white", "border-brand");

    for (const label of [/^График/, /^Распределение/, /^Качество/]) {
      const button = screen.getByRole("button", { name: label });
      expect(button).toHaveClass("bg-white", "border-neutral-200", "text-neutral-800");
      expect(button).not.toHaveClass("bg-green-50");
    }

    // «Структура» -- решающе-обусловленная (UPLOAD-RECOMP-2a): уверенная
    // детекция (date@95 + «(нет)») -- pending «ждёт подтверждения», НЕ
    // зелёная до явного действия аналитика (кнопка «Подтвердить»).
    await waitFor(() => expect(screen.getByRole("button", { name: /^Структура/ })).toHaveClass("bg-white"));
    expect(screen.getByRole("button", { name: /^Структура/ })).not.toHaveClass("bg-green-50");
  });

  it("просмотр засчитывается монотонно: открыл «Качество» -- done, ушёл на «Структуру» -- осталось done", async () => {
    await renderUploaded();

    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    fireEvent.click(screen.getByRole("button", { name: /^Структура/ }));

    const qualityButton = screen.getByRole("button", { name: /^Качество/ });
    expect(qualityButton).toHaveClass("bg-green-50", "border-green-200", "text-green-800");
  });

  it("«Распределение» с числовой колонкой становится done от просмотра", async () => {
    await renderUploaded();

    fireEvent.click(screen.getByRole("button", { name: /^Распределение/ }));
    fireEvent.click(screen.getByRole("button", { name: /^Структура/ }));

    const distributionButton = screen.getByRole("button", { name: /^Распределение/ });
    expect(distributionButton).toHaveClass("bg-green-50", "border-green-200", "text-green-800");
  });

  it("«Распределение» без числовых колонок остаётся pending даже после открытия (результат не показан -- EDA-правило)", async () => {
    await renderUploaded({
      ...okUploadResponse,
      columns_info: [
        { name: "date", dtype: "object", type_icon: "datetime", non_null: 10, nulls: 0, unique: 10 },
      ],
    });

    fireEvent.click(screen.getByRole("button", { name: /^Распределение/ }));
    fireEvent.click(screen.getByRole("button", { name: /^Структура/ }));

    const pendingButton = screen.getByRole("button", { name: /^Распределение/ });
    expect(pendingButton).toHaveClass("bg-white", "border-neutral-200", "text-neutral-800");
    expect(pendingButton).not.toHaveClass("bg-green-50");
  });

  it("активная остановка сохраняет индиго при любом статусе (активная ветка приоритетна)", async () => {
    await renderUploaded();

    // «Качество» непросмотренная (pending), после клика активна:
    // индиго, без зелёной окраски и белой фоновой ветки.
    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    const activeButton = screen.getByRole("button", { name: /^Качество/ });
    expect(activeButton).toHaveClass("bg-brand", "text-white", "border-brand");
    expect(activeButton).not.toHaveClass("bg-green-50");
    expect(activeButton).not.toHaveClass("bg-white");
  });

  it("смена датасета -- новая вселенная фактов: просмотры сбрасываются (H28)", async () => {
    mockFetchSequence(okUploadResponse, true, undefined, undefined, [
      { ...okUploadResponse, dataset_id: "ds-1" },
      { ...okUploadResponse, dataset_id: "ds-2" },
    ]);
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Превью датасета")).toBeInTheDocument());

    // Просмотрели «Качество» первого датасета.
    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    fireEvent.click(screen.getByRole("button", { name: /^Структура/ }));
    await waitFor(() => expect(screen.getByRole("button", { name: /^Качество/ })).toHaveClass("bg-green-50"));

    // «Сменить файл» + повторная загрузка -- новый datasetId.
    fireEvent.click(screen.getByText("Сменить файл"));
    await waitFor(() => expect(screen.getByTestId("dropzone-input")).toBeInTheDocument());
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test2.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Превью датасета")).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: /^Структура/ }));

    // Просмотр прежнего датасета не переживает смену вселенной.
    const qualityButton = screen.getByRole("button", { name: /^Качество/ });
    expect(qualityButton).toHaveClass("bg-white", "border-neutral-200");
    expect(qualityButton).not.toHaveClass("bg-green-50");
  });
});

// ── UPLOAD-RECOMP-2a: статус «Структуры» решающе-обусловленный ─────────
//
// Уточнение UPLOAD-SEM-1 постановкой UPLOAD-RECOMP-2 (2026-10-20):
// зелёный done у «Структуры» -- ТОЛЬКО факт явного подтверждения
// аналитика (кнопка «Подтвердить структуру данных» со связкой двух
// фактов: локальный structureConfirmed + POST /date-column
// confirmed=true, бэкенд пишет structure_confirmed), а не факт
// уверенного угадывания детектора. PROGR-14-A сохраняется: явные
// маркеры «(нет)»/«(не использовать)» -- уверенные решения (без raw
// confidence); сомнительное угадывание конкретной колонки --
// warning; невозможность определения структуры (ни одного
// правдоподобного кандидата, аналитик не действовал) -- error.
//
// Новая матрица (spec_upload_recompose_2026-10-20.md §3.1):
//   * уверенная детекция БЕЗ подтверждения   -> pending (ждёт подтверждения);
//   * сомнительное угадывание до подтверждения -> warning;
//   * невозможность до явного выбора          -> error;
//   * после клика «Подтвердить»               -> done (при любой детекции);
//   * смена селекторов после подтверждения    -> сброс в pending/warning.
//
// Классы кнопок степпера: done -> bg-green-50/border-green-200/text-green-800,
// warning/pending -> bg-white/border-neutral-200/text-neutral-800; активная
// остановка всегда индиго (приоритет активной ветки) -- поэтому статус
// утверждается с ЧУЖОЙ активной остановкой («Качество»).
describe("TsAnalysisUpload — UPLOAD-RECOMP-2a: «Структура» подтверждается кнопкой аналитика", () => {
  async function renderStructureStop(detection: DetectionScenario) {
    mockFetchSequence(okUploadResponse, true, detection);
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Превью датасета")).toBeInTheDocument());
    // Открываем остановку и ждём прихода detection (карточка с селекторами)
    // -- до этого «Структура» честно pending, классы ещё не устоялись.
    fireEvent.click(screen.getByText("Структура"));
    await waitFor(() => expect(screen.getByText("Группирующая колонка")).toBeInTheDocument());
  }

  it("уверенная детекция ((нет) у группирующей) НЕ зелёная -- pending «ждёт подтверждения»; клик «Подтвердить структуру данных» -- done", async () => {
    await renderStructureStop({
      dateCol: { selected: "date", confidence: 95 },
      entityCol: { selected: "(нет)", confidence: 0 },
    });

    // До подтверждения: уверенная детекция -- pending (НЕ done, НЕ warning).
    // (Кнопка подтверждения живёт в правой колонке АКТИВНОЙ остановки --
    // проверяем классы степпера с чужой активной остановкой, затем
    // возвращаемся на «Структуру» для подтверждения.)
    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    const before = screen.getByRole("button", { name: /^Структура/ });
    expect(before).toHaveClass("bg-white", "border-neutral-200", "text-neutral-800");
    expect(before).not.toHaveClass("bg-green-50");

    fireEvent.click(screen.getByText("Структура"));
    await waitFor(() => expect(screen.getByText("Группирующая колонка")).toBeInTheDocument());

    // Подтверждение: кнопка в правой колонке «Подтверждение».
    const confirmButton = screen.getByTestId("confirm-structure-button");
    expect(confirmButton).not.toBeDisabled();
    fireEvent.click(confirmButton);

    // Связка двух фактов: POST /date-column с confirmed=true.
    await waitFor(() => expect(dateColumnBodies.length).toBeGreaterThan(0));
    expect(dateColumnBodies[0]).toMatchObject({ column: "date", confirmed: true });

    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    const after = screen.getByRole("button", { name: /^Структура/ });
    expect(after).toHaveClass("bg-green-50", "border-green-200", "text-green-800");
    expect(within(after).queryByRole("img", { name: "Найдены проблемы" })).not.toBeInTheDocument();
  });

  it("кнопка подтверждения заблокирована при «(не использовать)» без явного выбора аналитика (error-ветка UPLOAD-SEM-1 сохранена)", async () => {
    await renderStructureStop({
      dateCol: { selected: "(не использовать)", confidence: 0 },
      entityCol: { selected: "(нет)", confidence: 0 },
    });

    // Кнопка подтверждения честно заблокирована: аналитик ещё не сделал
    // явного выбора в селекторе (правая колонка активной «Структуры»).
    expect(screen.getByTestId("confirm-structure-button")).toBeDisabled();

    // Статус -- error (ни одного кандидата, аналитик не действовал);
    // чужая активная остановка -- чтобы активная ветка не маскировала
    // классы статуса.
    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    const button = screen.getByRole("button", { name: /^Структура/ });
    expect(within(button).getByRole("img", { name: "Ошибка" })).toBeInTheDocument();
  });

  it("явное решение аналитика снимает error -- повторный выбор «(не использовать)» -- pending «ждёт подтверждения»; подтверждение -- done", async () => {
    await renderStructureStop({
      dateCol: { selected: "(не использовать)", confidence: 0 },
      entityCol: { selected: "(нет)", confidence: 0 },
    });

    // Явное действие аналитика (touched): error снимается, решение
    // «временной колонки нет» -- уверенное (PROGR-14-A), но НЕ зелёное
    // до подтверждения.
    fireEvent.change(screen.getByDisplayValue("(не использовать)"), { target: { value: "(не использовать)" } });

    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    const mid = screen.getByRole("button", { name: /^Структура/ });
    expect(mid).toHaveClass("bg-white");
    expect(within(mid).queryByRole("img", { name: "Ошибка" })).not.toBeInTheDocument();

    // Кнопка разблокирована явным выбором -- подтверждаем (возврат на
    // активную «Структуру»: правая колонка -- руль активной остановки).
    fireEvent.click(screen.getByText("Структура"));
    await waitFor(() => expect(screen.getByText("Группирующая колонка")).toBeInTheDocument());
    const confirmButton = screen.getByTestId("confirm-structure-button");
    expect(confirmButton).not.toBeDisabled();
    fireEvent.click(confirmButton);
    await waitFor(() => expect(dateColumnBodies[0]).toMatchObject({ column: "(не использовать)", confirmed: true }));

    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    expect(screen.getByRole("button", { name: /^Структура/ })).toHaveClass("bg-green-50");
  });

  it("UPLOAD-SEM-1: выбор конкретной колонки после error -- честный warning до подтверждения (сомнительное угадывание, PROGR-14-A)", async () => {
    await renderStructureStop({
      dateCol: { selected: "(не использовать)", confidence: 0 },
      entityCol: { selected: "(нет)", confidence: 0 },
    });

    fireEvent.change(screen.getByDisplayValue("(не использовать)"), { target: { value: "value" } });

    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    const button = screen.getByRole("button", { name: /^Структура/ });
    expect(within(button).getByRole("img", { name: "Найдены проблемы" })).toBeInTheDocument();
    expect(within(button).queryByRole("img", { name: "Ошибка" })).not.toBeInTheDocument();
  });

  it("ручной выбор «(нет)» при низком raw confidence -- warning до подтверждения; после клика -- done (решение аналитика)", async () => {
    await renderStructureStop({
      dateCol: { selected: "date", confidence: 95 },
      entityCol: { selected: "Country", confidence: 25 },
    });

    // Решение пользователя -- факт; raw confidence авто-детекта при
    // onChange НЕ пересчитывается (2026-08-14), статус -- сомнительное
    // угадывание до подтверждения.
    fireEvent.change(screen.getByDisplayValue("Country"), { target: { value: "(нет)" } });

    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    const before = screen.getByRole("button", { name: /^Структура/ });
    expect(before).toHaveClass("bg-white");
    expect(before).not.toHaveClass("bg-green-50");

    fireEvent.click(screen.getByText("Структура"));
    await waitFor(() => expect(screen.getByText("Группирующая колонка")).toBeInTheDocument());
    fireEvent.click(screen.getByTestId("confirm-structure-button"));
    await waitFor(() => expect(dateColumnBodies[0]).toMatchObject({ column: "date", confirmed: true }));

    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    expect(screen.getByRole("button", { name: /^Структура/ })).toHaveClass("bg-green-50");
  });

  it("guard: сомнительное угадывание КОНКРЕТНОЙ колонки (confidence<70) честно остаётся warning до подтверждения", async () => {
    await renderStructureStop({
      dateCol: { selected: "Year", confidence: 40 },
      entityCol: { selected: "(нет)", confidence: 0 },
    });

    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    const button = screen.getByRole("button", { name: /^Структура/ });
    expect(button).toHaveClass("bg-white", "border-neutral-200", "text-neutral-800");
    expect(button).not.toHaveClass("bg-green-50");
    expect(button).not.toHaveClass("border-green-200");
    expect(button).not.toHaveClass("text-green-800");
  });

  it("смена селектора после подтверждения сбрасывает done -- повторное подтверждение той же кнопкой", async () => {
    await renderStructureStop({
      dateCol: { selected: "date", confidence: 95 },
      entityCol: { selected: "(нет)", confidence: 0 },
    });

    // Первое подтверждение.
    fireEvent.click(screen.getByTestId("confirm-structure-button"));
    await waitFor(() => expect(dateColumnBodies.length).toBe(1));
    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    expect(screen.getByRole("button", { name: /^Структура/ })).toHaveClass("bg-green-50");

    // Смена селектора частоты -- подтверждение относится к зафиксированной
    // конфигурации, сброс в pending.
    fireEvent.click(screen.getByText("Структура"));
    fireEvent.change(screen.getByDisplayValue("date"), { target: { value: "date" } });
    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    const afterChange = screen.getByRole("button", { name: /^Структура/ });
    expect(afterChange).not.toHaveClass("bg-green-50");

    // Повторное подтверждение той же кнопкой.
    fireEvent.click(screen.getByText("Структура"));
    fireEvent.click(screen.getByTestId("confirm-structure-button"));
    await waitFor(() => expect(dateColumnBodies.length).toBe(2));
    expect(dateColumnBodies[1]).toMatchObject({ column: "date", confirmed: true });
    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    expect(screen.getByRole("button", { name: /^Структура/ })).toHaveClass("bg-green-50");
  });

  it("seed трассы: узел upload/structure=done сеется как structureConfirmed -- после remount остановка зелёная (исключение «Структура не сеется» снято)", async () => {
    mockFetchSequence(okUploadResponse, true, undefined, undefined, undefined, {
      projection_complete: true,
      nodes: [
        { stage: "upload", node_id: "overview", status: "done", validity: "current" },
        { stage: "upload", node_id: "structure", status: "done", validity: "current" },
      ],
    });
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Превью датасета")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Структура"));
    await waitFor(() => expect(screen.getByText("Группирующая колонка")).toBeInTheDocument());

    // Структура зелёная БЕЗ клика подтверждения -- seed из трассы
    // (бэкенд-факт structure_confirmed уже записан ранее). Пока «Структура»
    // активна: кнопки подтверждения больше нет -- есть честная пометка.
    await waitFor(() => expect(screen.getByTestId("structure-confirmed-note")).toBeInTheDocument());
    expect(screen.queryByTestId("confirm-structure-button")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    await waitFor(() => expect(screen.getByRole("button", { name: /^Структура/ })).toHaveClass("bg-green-50"));
  });

  it("смена датасета -- новая вселенная фактов: подтверждение структуры сбрасывается (H28)", async () => {
    mockFetchSequence(okUploadResponse, true, undefined, undefined, [
      { ...okUploadResponse, dataset_id: "ds-1" },
      { ...okUploadResponse, dataset_id: "ds-2" },
    ]);
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Превью датасета")).toBeInTheDocument());

    fireEvent.click(screen.getByText("Структура"));
    await waitFor(() => expect(screen.getByText("Группирующая колонка")).toBeInTheDocument());
    fireEvent.click(screen.getByTestId("confirm-structure-button"));
    await waitFor(() => expect(dateColumnBodies.length).toBe(1));
    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    expect(screen.getByRole("button", { name: /^Структура/ })).toHaveClass("bg-green-50");

    // «Сменить файл» + повторная загрузка -- новый datasetId: подтверждение
    // прежнего датасета не переживает смену вселенной.
    fireEvent.click(screen.getByText("Сменить файл"));
    await waitFor(() => expect(screen.getByTestId("dropzone-input")).toBeInTheDocument());
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test2.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Превью датасета")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Структура"));
    await waitFor(() => expect(screen.getByText("Группирующая колонка")).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: /^Качество/ }));
    expect(screen.getByRole("button", { name: /^Структура/ })).not.toHaveClass("bg-green-50");
  });
});

// ── PROGR-15-A: отчёт остановок «Загрузки» доходит до бэкенда ──────────
//
// Дефект (расследование PROGR-15-REPRO, причина Г-1 подтверждена
// read-only проверками): postStops строил URL через
// sessionApiUrl("/v1/progress/upload-stops"), но sessionApiUrl добавляет
// префикс /v1/session САМ -- итоговый путь был
// /v1/session/v1/progress/upload-stops, гарантированный 404 на любом
// окружении. fetch резолвится и с HTTP-ошибкой: res.ok не проверялся,
// .catch ловил только сеть -- отчёт «успешно» не доходил до единого
// движка ни разу. Панель «Прогресс» оставалась с одними бэкенд-фактами
// (upload_completed/structure_confirmed): сценарий тимлида -- в модуле
// 4 зелёных остановки + жёлтое «Качество», на панели только «Превью» и
// «Структура».
//
// Почему тесты не ловили: ни одного URL-ассерта на upload-stops; мок-
// помощник матчит fetch по подстроке "/upload", под которую попадает и
// "upload-stops" -- мусорный URL обслуживался моком как легитимный
// (коллизия снята веткой "upload-stops" до ветки "/upload").
describe("TsAnalysisUpload — PROGR-15-A: URL-контракт отчёта остановок в «Прогресс»", () => {
  function stopsCalls(): Array<[string, RequestInit?]> {
    return (global.fetch as jest.Mock).mock.calls.filter(
      ([url]: unknown[]) => typeof url === "string" && url.includes("upload-stops"),
    ) as Array<[string, RequestInit?]>;
  }

  function renderAndUpload() {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    return waitFor(() => expect(screen.getByText("Превью датасета")).toBeInTheDocument());
  }

  it("отчёт уходит ровно на progressApiUrl(\"/upload-stops\") -- без двойного префикса /v1/session", async () => {
    mockFetchSequence(okUploadResponse);
    await renderAndUpload();

    await waitFor(() => expect(stopsCalls().length).toBeGreaterThan(0));

    for (const [url] of stopsCalls()) {
      expect(url).toBe(progressApiUrl("/upload-stops"));
      expect(url).not.toContain("/v1/session/");
    }
  });

  it("HTTP-неудача отчёта (!ok) не блокирует последующие: смена решения структуры репортит новый снапшот (UPLOAD-RECOMP-2a: подтверждение кнопкой -- done)", async () => {
    // Первый отчёт принят с ошибкой (ok:false), дальнейшие -- успехом.
    // Сценарий структуры warning: сомнительное угадывание Country (25%).
    mockFetchSequence(
      okUploadResponse,
      true,
      {
        dateCol: { selected: "date", confidence: 95 },
        entityCol: { selected: "Country", confidence: 25 },
      },
      [false, true],
    );
    await renderAndUpload();

    // The first POST can still precede structure detection (pending).
    // Wait for the warning this scenario intends to change, rather than
    // letting the user action race detection/initial delivery.
    await waitFor(() => {
      const last = stopsCalls()[stopsCalls().length - 1];
      expect(String(last?.[1]?.body ?? '')).toContain('"structure":"warning"');
    });

    // Открываем остановку «Структура» и меняем решение пользователя:
    // warning -> pending «ждёт подтверждения» -- новый снапшот, контур
    // обязан повторить отчёт несмотря на неудачу первого отправления.
    fireEvent.click(screen.getByText("Структура"));
    await waitFor(() => expect(screen.getByText("Группирующая колонка")).toBeInTheDocument());
    // This transition triggers async binding/delivery state updates. Flush the
    // React async work before observing the subsequent delivery snapshot.
    await act(async () => {
      fireEvent.change(screen.getByDisplayValue("Country"), { target: { value: "(нет)" } });
    });

    // Последний отчёт -- уже новый снапшот (structure=pending: решение
    // уверенное, но НЕ подтверждено -- UPLOAD-RECOMP-2a), причём по
    // правильному URL: неудача не «заморозила» контур.
    await waitFor(() => {
      expect(stopsCalls().length).toBeGreaterThanOrEqual(2);
      const last = stopsCalls()[stopsCalls().length - 1];
      expect(String(last?.[1]?.body ?? "")).toContain('"structure":"pending"');
    });
    expect(stopsCalls().length).toBeGreaterThanOrEqual(2);
    for (const [url] of stopsCalls()) {
      expect(url).toBe(progressApiUrl("/upload-stops"));
    }

    // Подтверждение кнопкой -- финальный факт: следующий отчёт несёт
    // structure=done (reportUploadStopsNow после POST /date-column).
    fireEvent.click(screen.getByTestId("confirm-structure-button"));
    await waitFor(() => expect(dateColumnBodies.length).toBeGreaterThan(0));
    await waitFor(() => {
      const last = stopsCalls()[stopsCalls().length - 1];
      expect(String(last?.[1]?.body ?? "")).toContain('"structure":"done"');
    });
  });
});

// ── UPLOAD-SEM-1: тело отчёта /upload-stops несёт новую семантику ──────
//
// Решение тимлида (2026-10-20): остановки «Загрузки» ознакомительные --
// done/pending по факту просмотра; warning по фактам входных данных
// (parse_warnings, счётчики качества, confidence графика) в факт-контур
// больше не идёт -- контур зеркалит НОВУЮ семантику модуля. На чистой
// загрузке (качество с пропуском, parse_warnings пуст) просмотрена
// только дефолтная «Превью датасета».
describe("TsAnalysisUpload — UPLOAD-SEM-1: тело отчёта /upload-stops", () => {
  function stopsCalls(): Array<[string, RequestInit?]> {
    return (global.fetch as jest.Mock).mock.calls.filter(
      ([url]: unknown[]) => typeof url === "string" && url.includes("upload-stops"),
    ) as Array<[string, RequestInit?]>;
  }

  it.each([false, true])("чистая загрузка: quality=pending (было warning по счётчикам), overview=done (просмотрена дефолтная), chart=pending; delayed seed=%s", async (delayedSeed) => {
    mockFetchSequence(okUploadResponse);
    const router = global.fetch;
    global.fetch = jest.fn((url: string, init?: RequestInit) => {
      if (delayedSeed && url.includes("/trace")) {
        return new Promise<Response>((resolve) => setTimeout(() => resolve(router(url, init)), 0));
      }
      return router(url, init);
    }) as jest.Mock;
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>
    );
    // A cached trace response can batch seed-ready false -> true with reset.
    // Flush the upload's async React work before examining its delivered facts.
    await act(async () => {
      dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    });
    await waitFor(() => expect(screen.getByText("Превью датасета")).toBeInTheDocument());

    // The first delivery can precede the effect recording the default view.
    // Wait for the complete semantic map, not merely for any request.
    await waitFor(() => {
      const maps = stopsCalls().map(([, init]) => JSON.parse(String(init?.body ?? "{}")));
      expect(maps.some(({ stops }) => stops?.quality === "pending" &&
        stops?.overview === "done" && stops?.chart === "pending")).toBe(true);
    });
    const bodies = stopsCalls().map(([, init]) => String(init?.body ?? ""));
    // Жёлтых отчётов по фактам входных данных быть не должно.
    expect(bodies.some((b) => b.includes('"quality":"warning"'))).toBe(false);
    expect(bodies.some((b) => b.includes('"chart":"warning"'))).toBe(false);
    expect(bodies.some((b) => b.includes('"overview":"warning"'))).toBe(false);
  });
});

// ════════════════════════════════════════════════════════════════════════
// SVIS-05 -- Эталонный источник: «Загрузка» (upgrade_science_visual.md §6
// SVIS-05, этап B). Экранная приёмка SOURCE-вертикали:
//   • новый upload и restore: dataset/source честен в caption каждого
//     научного FigureFrame (source_kind из SVIS-02 DatasetInfo);
//   • до/после подтверждения структуры: без уверенной даты -- честное
//     сообщение, FigureFrame нет; после подтверждения -- форма есть;
//   • единицы признака -- из доверенного слоя (units ответов), честная
//     unknown-метка без выдумки;
//   • служебный subtitle навигации УБРАН (не подменяет научное содержание);
//   • head/tail-превью: явный пропуск середины + исходные имена колонок.
// Демо-маркировка Navigator previews -- в их собственных тестах.
// ════════════════════════════════════════════════════════════════════════

describe("SVIS-05: эталонный источник «Загрузка» (SOURCE-приёмка экрана)", () => {
  const okTimeseriesWithUnits = {
    column: "value",
    date_column: "date",
    points: [
      { x: "2023-01-01T00:00:00", t: Date.UTC(2023, 0, 1), y: 10 },
      { x: "2023-01-02T00:00:00", t: Date.UTC(2023, 0, 2), y: 20 },
    ],
    sampled: false,
    sampling_method: null,
    original_count: 2,
    was_resorted: false,
    time_kind: "date_only",
    render_mode: "line",
    units: { value: "млн руб.", reason: null },
  };

  function mockUploadWithTimeseries(units: { value: string | null; reason: string | null } | null) {
    global.fetch = jest.fn((url: string) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (typeof url === "string" && url.endsWith("/session/dataset")) {
        return Promise.resolve({ ok: false, json: () => Promise.resolve(null) });
      }
      if (typeof url === "string" && url.includes("/dataset/timeseries")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ ...okTimeseriesWithUnits, units }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/structure-detection")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve(defaultStructureDetection),
        });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: "value", suggested_column: "value", available_columns: ["value"], has_dataset: true }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/stats")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okStatsResponse) });
      }
      if (typeof url === "string" && url.includes("/dataset/distribution")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ ...okDistributionResponse, units }),
        });
      }
      if (typeof url === "string" && url.includes("/upload")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okUploadResponse) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;
  }

  async function uploadAndGoToStop(stopLabel: RegExp) {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>,
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["date,value\n2023-01-01,10"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("График")).toBeInTheDocument());
    fireEvent.click(screen.getByText("График"));
    await waitFor(() => expect(screen.getAllByText(stopLabel).length).toBeGreaterThan(0));
  }

  it("chart stop: FigureFrame shows feature title, trusted units, dataset/source caption", async () => {
    mockUploadWithTimeseries({ value: "млн руб.", reason: null });
    await uploadAndGoToStop(/Ряд признака «value»/);

    const frame = screen.getByTestId("figure-upload-chart");
    // §5.4: дословный колонтитул ровно один на составную форму
    expect(frame.textContent?.split("CISStat DataTime Lab").length - 1).toBe(1);
    // признак/единицы из доверенного слоя -- без наведения мыши
    expect(screen.getByTestId("figure-subtitle").textContent).toContain("Признак: value");
    expect(screen.getByTestId("figure-subtitle").textContent).toContain("единицы: млн руб.");
    // dataset/source честен (source_kind="file" из SVIS-02 DatasetInfo)
    expect(screen.getByTestId("figure-caption").textContent).toContain("Датасет «test.csv»");
    expect(screen.getByTestId("figure-caption").textContent).toContain("источник: файл");
    // составная форма: секции Ряд + Декомпозиция, колонтитул не дублируется
    expect(screen.getByTestId("figure-section-series")).toBeTruthy();
    expect(screen.getByTestId("figure-section-decomposition")).toBeTruthy();
  });

  it("chart stop: honest unknown units without analyst declaration (no invention)", async () => {
    mockUploadWithTimeseries({ value: null, reason: "unknown" });
    await uploadAndGoToStop(/Ряд признака «value»/);
    expect(screen.getByTestId("figure-subtitle").textContent).toContain("единицы: единицы неизвестны");
    // caption остаётся честным и без выдуманного источника
    expect(screen.getByTestId("figure-caption").textContent).toContain("источник: файл");
  });

  it("before structure confirmation: honest message, no scientific frame", async () => {
    // честная неуверенная дата (см. detectionPayload сценарии теста выше)
    global.fetch = jest.fn((url: string) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (typeof url === "string" && url.endsWith("/session/dataset")) {
        return Promise.resolve({ ok: false, json: () => Promise.resolve(null) });
      }
      if (typeof url === "string" && url.includes("/dataset/structure-detection")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve(detectionPayload({ dateCol: { selected: "(не использовать)", confidence: 20 }, entityCol: { selected: "(нет)", confidence: 0 } })),
        });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: "value", suggested_column: "value", available_columns: ["value"], has_dataset: true }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/stats")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okStatsResponse) });
      }
      if (typeof url === "string" && url.includes("/upload")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okUploadResponse) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>,
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["date,value\n2023-01-01,10"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("График")).toBeInTheDocument());
    fireEvent.click(screen.getByText("График"));
    await waitFor(() => expect(screen.getByText(/Дата не определена уверенно/)).toBeInTheDocument());
    expect(screen.queryByTestId("figure-upload-chart")).toBeNull();
  });

  it("distribution stop: one FigureFrame, three sections, trusted units subtitle", async () => {
    mockUploadWithTimeseries({ value: "млн руб.", reason: null });
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>,
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["date,value\n2023-01-01,10"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByText("Распределение")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Распределение"));
    await waitFor(() => expect(screen.getByTestId("figure-upload-distribution")).toBeTruthy());

    const frame = screen.getByTestId("figure-upload-distribution");
    expect(within(frame).getAllByRole("button", {name: /Скачать PNG/i})).toHaveLength(1);
    expect(within(frame).getByTestId("visual-export-upload.distribution.scatter")).toHaveAttribute("aria-label", "Скачать PNG: три графика распределения");
    expect(within(frame).getByTestId("visual-export-upload.distribution.scatter")).toHaveTextContent("Скачать PNG");
    expect(within(frame).queryByTestId("visual-export-upload.distribution.histogram")).toBeNull();
    expect(within(frame).queryByTestId("visual-export-upload.distribution.kde")).toBeNull();
    expect(within(frame).getByTestId("visual-export-upload.distribution.scatter")).toBeDisabled(); // No response ref in this fixture.
    // колонтитул §5.4 один раз на составную форму (не копия над ячейкой)
    expect(frame.textContent?.split("CISStat DataTime Lab").length - 1).toBe(1);
    expect(screen.getByTestId("figure-section-scatter")).toBeTruthy();
    expect(screen.getByTestId("figure-section-histogram")).toBeTruthy();
    expect(screen.getByTestId("figure-section-kde")).toBeTruthy();
    expect(screen.getByTestId("figure-subtitle").textContent).toContain("единицы: млн руб.");
  });

  it("distribution one click uses displayed HTTP ref and one SVG-free triptych request", async () => {
    mockUploadWithTimeseries({value:"млн руб.",reason:null});
    const base=global.fetch as jest.Mock;
    global.fetch=jest.fn((input,init)=>{
      const url=String(input);
      if(url.includes("/dataset/distribution"))return Promise.resolve({ok:true,status:200,headers:new Headers({"X-Visual-Result-Ref":"vr-shown","X-Visual-Context-Id":"ctx-shown","X-Visual-Data-Revision":"0"}),json:async()=>({...okDistributionResponse,units:{value:"млн руб.",reason:null}})});
      if(url.includes("/trace"))return Promise.resolve({ok:true,status:200,json:async()=>({run_id:"RUN-SHOWN",context_id:"ctx-current"})});
      if(url.endsWith("/visuals"))return Promise.resolve({ok:true,status:202,json:async()=>({job:{job_id:"job-triptych"}})});
      return base(input,init);
    }) as typeof fetch;
    render(<AppShellProvider><TsAnalysisUpload/></AppShellProvider>);
    dropFiles(screen.getByTestId("dropzone-input"),[new File(["date,value\n2023-01-01,10"],"test.csv",{type:"text/csv"})]);
    fireEvent.click(await screen.findByText("Распределение"));
    const button=await screen.findByTestId("visual-export-upload.distribution.scatter");
    await waitFor(()=>expect(button).toBeEnabled());
    fireEvent.click(button);
    await waitFor(()=>expect((global.fetch as jest.Mock).mock.calls.filter(([url])=>String(url).endsWith("/visuals"))).toHaveLength(1));
    const call=(global.fetch as jest.Mock).mock.calls.find(([url])=>String(url).endsWith("/visuals"));
    const body=JSON.parse(call[1].body);
    expect(body.view_id).toBe("upload.distribution.scatter");expect(body.result_ref).toBe("vr-shown");
    expect(body.expected_context_id).toBe("ctx-shown");expect(body.expected_data_revision).toBe(0);
    expect(body.profile_id).toBe("a4-portrait");expect(body.selection).toEqual({selected_column:"value",composition:"distribution-triptych/1"});
    expect(body.screen_svg).toBeUndefined();
  });

  it("preview tab: explicit middle skip and original column names", async () => {
    mockUploadWithTimeseries(null);
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>,
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["date,value\n2023-01-01,10"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByTestId("figure-upload-preview")).toBeTruthy());

    const skip = screen.getByTestId("figure-coverage").textContent ?? "";
    // okUploadResponse: rows=10, head 2 + tail 2 => ЯВНЫЙ пропуск середины
    expect(skip).toContain("Показаны первые 2 и последние 2 строк");
    expect(skip).toContain("пропущено 6 строк середины");
    // исходные имена колонок -- заголовки из head[0] producer'а
    const headers = Array.from(screen.getAllByTestId("preview-column-name")).map((th) => th.textContent);
    expect(headers).toEqual(["date", "value"]);
  });

  it("preview tab: large dataset reports the skipped middle explicitly", async () => {
    mockUploadWithTimeseries(null);
    global.fetch = jest.fn((url: string) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (typeof url === "string" && url.endsWith("/session/dataset")) {
        return Promise.resolve({ ok: false, json: () => Promise.resolve(null) });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: "value", suggested_column: "value", available_columns: ["value"], has_dataset: true }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/stats")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okStatsResponse) });
      }
      if (typeof url === "string" && url.includes("/upload")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ ...okUploadResponse, rows: 1000 }),
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>,
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["a,b\n1,2"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByTestId("figure-upload-preview")).toBeTruthy());
    const skip = screen.getByTestId("figure-coverage").textContent ?? "";
    // rows=1000, показано 2+2 => явный пропуск 996 строк середины
    expect(skip).toContain("пропущено 996 строк середины");
  });

  it("restore path: hydrate via GET /session/dataset keeps the honest source caption", async () => {
    // Пользователь пришёл с «Продолжить» с Home: uploadData ещё нет,
    // гидратация через GET /session/dataset (restore-путь SVIS-05 DoD).
    global.fetch = jest.fn((url: string) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              has_active_dataset: true,
              dataset: { dataset_id: "123", name: "test.csv", rows: 10, columns: 2, size_label: "1 KB" },
              stages: {},
              last_active_stage: "upload",
              updated_at: null,
            }),
        });
      }
      if (typeof url === "string" && url.endsWith("/session/dataset")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ ...okUploadResponse, source_kind: "file" }),
        });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: "value", suggested_column: "value", available_columns: ["value"], has_dataset: true }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/stats")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okStatsResponse) });
      }
      if (typeof url === "string" && url.includes("/dataset/structure-detection")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(defaultStructureDetection) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>,
    );
    // гидратация -- без нового upload
    await waitFor(() => expect(screen.getByTestId("figure-upload-preview")).toBeTruthy());
    expect(screen.getByTestId("figure-caption").textContent).toContain("источник: файл");
  });

  it("legacy session without source_kind stays honestly unknown (no invented kind)", async () => {
    global.fetch = jest.fn((url: string) => {
      if (typeof url === "string" && url.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              has_active_dataset: true,
              dataset: { dataset_id: "123", name: "legacy.csv", rows: 10, columns: 2, size_label: "1 KB" },
              stages: {},
              last_active_stage: "upload",
              updated_at: null,
            }),
        });
      }
      if (typeof url === "string" && url.endsWith("/session/dataset")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ ...okUploadResponse, source_kind: "", source_description: "" }),
        });
      }
      if (typeof url === "string" && url.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: "value", suggested_column: "value", available_columns: ["value"], has_dataset: true }),
        });
      }
      if (typeof url === "string" && url.includes("/dataset/stats")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okStatsResponse) });
      }
      if (typeof url === "string" && url.includes("/dataset/structure-detection")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(defaultStructureDetection) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>,
    );
    await waitFor(() => expect(screen.getByTestId("figure-upload-preview")).toBeTruthy());
    expect(screen.getByTestId("figure-caption").textContent).toContain("не зафиксирован (legacy-данные)");
  });

  it("service navigation subtitle is removed (scientific content carries the meaning)", async () => {
    mockUploadWithTimeseries(null);
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>,
    );
    dropFiles(screen.getByTestId("dropzone-input"), [new File(["date,value\n2023-01-01,10"], "test.csv", { type: "text/csv" })]);
    await waitFor(() => expect(screen.getByTestId("figure-upload-preview")).toBeTruthy());
    expect(screen.queryByText(/Меняется автоматически под активную остановку слева/)).toBeNull();
  });
});

// ════════════════════════════════════════════════════════════════════════
// Демо demo_finance_ohlcv.csv: остановка «График» при первичной загрузке
// (точечная правка 2026-12-16, отчёт тимлида).
//
// Дефект: у demo_finance_ohlcv.csv ПЯТЬ числовых кандидатов (open/high/
// low/close/volume) -- по ПРОГР-25-A честная неоднозначность: бэкенд НЕ
// фиксирует признак (target_column=null), селектор показывает РЕКОМЕНДАЦИЮ
// «open» (suggested_column, ПРОГР-25-B -- без авто-POST). Остановка
// «График» фетчила ряд только зафиксированного selectedFeature -- при
// видимом «Исследуемый признак: open» график датасета НЕ воспроизводился
// («Нет данных для построения графика»). У остальных трёх демо ровно одна
// числовая колонка -- авто-фиксация скрывала дефект.
//
// Контракт исправления: остановка «График» строит ряд ОТОБРАЖАЕМОГО
// признака селектора (selected ?? suggested), только чтение (GET),
// фиксации/POST нет (ПРОГР-25-B); честная пометка «рекомендация не
// зафиксирована» у селектора; явный выбор пользователя переключает ряд.
// ════════════════════════════════════════════════════════════════════════

describe("Демо demo_finance_ohlcv: остановка «График» при первичной загрузке", () => {
  const FINANCE_NUMERIC = ["open", "high", "low", "close", "volume"];

  // Реалистичный multipart-ответ бэкенда для demo_finance_ohlcv.csv
  // (те же колонки, что в tests/fixtures/svis11_1/demo_finance_ohlcv.csv).
  const financeUploadResponse = {
    ...okUploadResponse,
    name: "demo_finance_ohlcv.csv",
    rows: 500,
    columns: 6,
    columns_info: [
      { name: "date", dtype: "object", type_icon: "datetime", non_null: 500, nulls: 0, unique: 500 },
      ...FINANCE_NUMERIC.map((name) => ({ name, dtype: "float64", type_icon: "numeric", non_null: 500, nulls: 0, unique: 500 })),
    ],
  };

  // Ответ target-column для неоднозначного датасета (ПРОГР-25-A: 2+
  // кандидата -- честное «не выбран», рекомендация open).
  const ambiguousTarget = {
    target_column: null,
    target_column_source: null,
    suggested_column: "open",
    available_columns: FINANCE_NUMERIC,
    has_dataset: true,
  };

  const financeTimeseries = (column: string) => ({
    column,
    date_column: "date",
    display_name: `Признак ${column}`,
    points: [
      { x: "2022-01-03T00:00:00", t: Date.UTC(2022, 0, 3), y: 152.4 },
      { x: "2022-01-04T00:00:00", t: Date.UTC(2022, 0, 4), y: 151.1 },
      { x: "2022-01-05T00:00:00", t: Date.UTC(2022, 0, 5), y: 153.9 },
    ],
    sampled: false,
    sampling_method: null,
    original_count: 3,
    was_resorted: false,
    time_kind: "date_only",
    render_mode: "line",
    units: { value: "усл. ден. ед.", reason: null },
  });

  function mockFinanceDemoFetch(timeseriesUrls: string[]) {
    global.fetch = jest.fn((url: string, init?: RequestInit) => {
      const u = typeof url === "string" ? url : String(url);
      if (u.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (u.endsWith("/session/dataset")) {
        return Promise.resolve({ ok: false, json: () => Promise.resolve(null) });
      }
      if (u.includes("/dataset/structure-detection")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve(defaultStructureDetection),
        });
      }
      if (u.includes("/dataset/timeseries")) {
        timeseriesUrls.push(u);
        const column = new URL(u, "http://test.local").searchParams.get("column") ?? "open";
        return Promise.resolve({
          ok: true,
          headers: new Headers(),
          json: () => Promise.resolve(financeTimeseries(column)),
        });
      }
      if (u.includes("/target-column")) {
        if ((init?.method ?? "GET").toUpperCase() === "POST") {
          let fixed = ambiguousTarget;
          try {
            const body = JSON.parse(String(init?.body ?? "{}"));
            fixed = { ...ambiguousTarget, target_column: body.column, target_column_source: "user" };
          } catch { /* некорректное тело -- честный отказ ниже по статусу */ }
          return Promise.resolve({ ok: true, json: () => Promise.resolve(fixed) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve(ambiguousTarget) });
      }
      if (u.includes("/dataset/stats")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okStatsResponse) });
      }
      if (u.includes("/dataset/distribution")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okDistributionResponse) });
      }
      if (u.includes("/dataset/decomposition")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ applicable: false, reason: "тест" }) });
      }
      if (u.includes("upload-stops")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ reported: 5, run_id: null }) });
      }
      if (u.includes("/trace")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ run_id: null, nodes: [] }) });
      }
      if (u.includes("/date-column")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ date_column: "date", has_dataset: true }) });
      }
      if (u.includes("/upload")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(financeUploadResponse) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;
  }

  async function uploadFinanceDemoViaCard() {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>,
    );
    // Первичная загрузка через карточку демо (SVIS-11.1 путь).
    fireEvent.click(await screen.findByTestId("demo-dataset-finance_ohlcv"));
    await waitFor(() => expect(screen.getByText("График")).toBeInTheDocument());
  }

  it("первичная загрузка: график ряда отображаемого признака open воспроизводится на остановке «График»", async () => {
    const timeseriesUrls: string[] = [];
    mockFinanceDemoFetch(timeseriesUrls);
    await uploadFinanceDemoViaCard();

    fireEvent.click(screen.getByText("График"));

    // Ряд строится ИМЕННО для отображаемого признака open (рекомендация
    // селектора), не «Нет данных для построения графика».
    await waitFor(() => {
      expect(timeseriesUrls.some((u) => u.includes("column=open") && u.includes("date_column=date"))).toBe(true);
    });
    const seriesSection = await screen.findByTestId("figure-section-series");
    expect(seriesSection).toBeTruthy();
    expect(await screen.findByText(/3 точек/)).toBeInTheDocument();
    expect(screen.queryByText("Нет данных для построения графика")).not.toBeInTheDocument();
    // Честный заголовок научной формы -- показанный признак (display_name
    // из ответа бэкенда приоритетнее имени колонки); единицы -- из
    // доверенного слоя ответа.
    const frameText = screen.getByTestId("figure-upload-chart").textContent ?? "";
    expect(frameText).toContain("Ряд признака «Признак open»");
    expect(frameText).toContain("единицы: усл. ден. ед.");
  });

  it("рекомендация без фиксации помечается честно; явный выбор фиксирует признак и переключает ряд", async () => {
    const timeseriesUrls: string[] = [];
    mockFinanceDemoFetch(timeseriesUrls);
    await uploadFinanceDemoViaCard();

    // При незафиксированном признаке селектор отображает рекомендацию --
    // рядом честная пометка (не «выбрано автоматически»: фиксации нет).
    expect(screen.getByTestId("suggested-feature-hint").textContent).toContain("open");
    expect(screen.queryByTestId("auto-selected-hint")).toBeNull();

    // Явный выбор пользователя -- фиксация (POST) и переключение ряда.
    fireEvent.change(screen.getByDisplayValue("open"), { target: { value: "close" } });
    await waitFor(() => {
      const posts = (global.fetch as jest.Mock).mock.calls.filter(
        ([u, init]: unknown[]) => typeof u === "string" && u.includes("/target-column") && (init as RequestInit | undefined)?.method === "POST",
      );
      expect(posts.length).toBeGreaterThan(0);
    });
    await waitFor(() => {
      expect(screen.queryByTestId("suggested-feature-hint")).toBeNull();
    });
    await waitFor(() => {
      expect(timeseriesUrls.some((u) => u.includes("column=close"))).toBe(true);
    });
  });

  it("регрессия: авто-фиксация единственной числовой (forecast_monitor) по-прежнему строит ряд зафиксированного признака", async () => {
    const timeseriesUrls: string[] = [];
    // forecast_monitor_synthetic_n150.csv: ровно одна числовая value --
    // бэкенд авто-фиксирует её (source=auto), селектор показывает value.
    const forecastUpload = {
      ...okUploadResponse,
      name: "forecast_monitor_synthetic_n150.csv",
      columns_info: [
        { name: "date", dtype: "object", type_icon: "datetime", non_null: 147, nulls: 3, unique: 150 },
        { name: "value", dtype: "float64", type_icon: "numeric", non_null: 147, nulls: 3, unique: 147 },
      ],
    };
    global.fetch = jest.fn((url: string, init?: RequestInit) => {
      const u = typeof url === "string" ? url : String(url);
      if (u.includes("/session/current")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }) });
      }
      if (u.endsWith("/session/dataset")) {
        return Promise.resolve({ ok: false, json: () => Promise.resolve(null) });
      }
      if (u.includes("/dataset/structure-detection")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(defaultStructureDetection) });
      }
      if (u.includes("/dataset/timeseries")) {
        timeseriesUrls.push(u);
        const column = new URL(u, "http://test.local").searchParams.get("column") ?? "value";
        return Promise.resolve({ ok: true, headers: new Headers(), json: () => Promise.resolve(financeTimeseries(column)) });
      }
      if (u.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: "value", target_column_source: "auto", suggested_column: "value", available_columns: ["value"], has_dataset: true }),
        });
      }
      if (u.includes("/dataset/stats")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okStatsResponse) });
      }
      if (u.includes("/dataset/distribution")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(okDistributionResponse) });
      }
      if (u.includes("upload-stops")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ reported: 5, run_id: null }) });
      }
      if (u.includes("/trace")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ run_id: null, nodes: [] }) });
      }
      if (u.includes("/upload")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(forecastUpload) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>,
    );
    fireEvent.click(await screen.findByTestId("demo-dataset-forecast_monitor_n150"));
    await waitFor(() => expect(screen.getByText("График")).toBeInTheDocument());
    fireEvent.click(screen.getByText("График"));
    await waitFor(() => {
      expect(timeseriesUrls.some((u) => u.includes("column=value") && u.includes("date_column=date"))).toBe(true);
    });
    // Авто-фиксация -- прежняя честная пометка «выбрано автоматически».
    expect(screen.getByTestId("auto-selected-hint")).toBeInTheDocument();
  });
});

// ════════════════════════════════════════════════════════════════════════
// Демо demo_finance_ohlcv.csv: остановка «Распределение» при первичной
// загрузке (точечная правка 2026-12-16, отчёт тимлида после релиза
// DEMO-UNITS 16d8078).
//
// Дефект: правка DEMO-UNITS перевела остановку «График» на
// displayedFeature (отображаемый признак селектора), но остановка
// «Распределение» осталась на зафиксированном selectedFeature. У
// demo_finance_ohlcv.csv ПЯТЬ числовых кандидатов -- по ПРОГР-25-A
// первичная загрузка НЕ фиксирует признак (target_column=null,
// рекомендация open), selectedFeature=null -- эффект распределения
// молча выходил (setDistribution(null)), запрос
// /dataset/distribution вообще НЕ уходил, и остановка рендерила
// «Распределение признака «—»», «Нет данных» во всех трёх секциях и
// «Статистика недоступна для этой колонки». HTTP-контур (репродуктор
// scripts/repro_finance_distribution.py) подтверждает: бэкенд отдаёт
// распределение по ВСЕМ числовым колонкам (200, 500 точек, units из
// доверенного слоя) -- дефект фронтовый, тот же класс, что был у
// «Графика» до 16d8078 (тогда остановка «Распределение» была вне
// объёма задачи -- теперь закрытый сценарий).
//
// Контракт исправления: остановка «Распределение» читает
// ОТОБРАЖАЕМЫЙ признак селектора (selected ?? suggested), только
// чтение (GET), фиксации/POST нет (ПРОГР-25-B); экспорт привязан к
// показанному ответу; описательная статистика следует тому же
// признаку; честная пометка у селектора называет ОБЕ остановки
// («График» и «Распределение»); явный выбор пользователя
// переключает распределение.
// ════════════════════════════════════════════════════════════════════════

describe("Демо demo_finance_ohlcv: остановка «Распределение» при первичной загрузке", () => {
  const FINANCE_NUMERIC = ["open", "high", "low", "close", "volume"];

  // Реалистичный multipart-ответ бэкенда для demo_finance_ohlcv.csv
  // (те же колонки, что в tests/fixtures/svis11_1/demo_finance_ohlcv.csv).
  const financeUploadResponse = {
    ...okUploadResponse,
    name: "demo_finance_ohlcv.csv",
    rows: 500,
    columns: 6,
    columns_info: [
      { name: "date", dtype: "object", type_icon: "datetime", non_null: 500, nulls: 0, unique: 500 },
      ...FINANCE_NUMERIC.map((name) => ({ name, dtype: "float64", type_icon: "numeric", non_null: 500, nulls: 0, unique: 500 })),
    ],
  };

  // Ответ target-column для неоднозначного датасета (ПРОГР-25-A: 2+
  // кандидата -- честное «не выбран», рекомендация open).
  const ambiguousTarget = {
    target_column: null,
    target_column_source: null,
    suggested_column: "open",
    available_columns: FINANCE_NUMERIC,
    has_dataset: true,
  };

  const financeDistribution = (column: string) => ({
    column,
    non_null_count: 500,
    min: 98.7,
    max: 210.3,
    scatter: Array.from({ length: 20 }, (_, i) => ({ x: i, y: 100 + i * 5 })),
    scatter_sampled: true,
    scatter_sampling_method: "lttb",
    scatter_original_count: 500,
    histogram: [
      { x0: 98.7, x1: 136, count: 160 },
      { x0: 136, x1: 173, count: 190 },
      { x0: 173, x1: 210.3, count: 150 },
    ],
    kde: Array.from({ length: 8 }, (_, i) => ({ x: 100 + i * 14, y: 0.004 * (i + 1) })),
    kde_method: "gaussian_kde",
    kde_bandwidth: 0.31,
    kde_bandwidth_rule: "scott",
    kde_not_applicable_reason: null,
    // SVIS-05: доверенные единицы колонки из каталога демо (DEMO-UNITS).
    units: column === "volume" ? { value: "шт.", reason: null } : { value: "усл. ден. ед.", reason: null },
  });

  // Описательная статистика для ВСЕХ числовых колонок finance-демо:
  // после исправления selectedStats следует отображаемому признаку.
  const financeStatsResponse = {
    columns: FINANCE_NUMERIC.map((name) => ({
      name,
      non_null_count: 500,
      stats: {
        mean: 151.3,
        median: 150.2,
        std: 24.8,
        skewness: 0.35,
        kurtosis: -0.6,
        q1: 134.1,
        q3: 168.4,
        iqr: 34.3,
        distribution_hint: "Лёгкая правая асимметрия",
      },
    })),
    min_non_null_for_stats: 2,
  };

  function mockFinanceDemoFetch(distributionUrls: string[]) {
    global.fetch = jest.fn((url: string, init?: RequestInit) => {
      const u = typeof url === "string" ? url : String(url);
      if (u.includes("/session/current")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }),
        });
      }
      if (u.endsWith("/session/dataset")) {
        return Promise.resolve({ ok: false, json: () => Promise.resolve(null) });
      }
      if (u.includes("/dataset/structure-detection")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve(defaultStructureDetection),
        });
      }
      if (u.includes("/dataset/timeseries")) {
        const column = new URL(u, "http://test.local").searchParams.get("column") ?? "open";
        return Promise.resolve({
          ok: true,
          headers: new Headers(),
          json: () => Promise.resolve({
            column,
            date_column: "date",
            display_name: `Признак ${column}`,
            points: [
              { x: "2022-01-03T00:00:00", t: Date.UTC(2022, 0, 3), y: 152.4 },
              { x: "2022-01-04T00:00:00", t: Date.UTC(2022, 0, 4), y: 151.1 },
            ],
            sampled: false,
            sampling_method: null,
            original_count: 2,
            was_resorted: false,
            time_kind: "date_only",
            render_mode: "line",
            units: { value: "усл. ден. ед.", reason: null },
          }),
        });
      }
      if (u.includes("/target-column")) {
        if ((init?.method ?? "GET").toUpperCase() === "POST") {
          let fixed = ambiguousTarget;
          try {
            const body = JSON.parse(String(init?.body ?? "{}"));
            fixed = { ...ambiguousTarget, target_column: body.column, target_column_source: "user" };
          } catch { /* некорректное тело -- честный отказ ниже по статусу */ }
          return Promise.resolve({ ok: true, json: () => Promise.resolve(fixed) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve(ambiguousTarget) });
      }
      if (u.includes("/dataset/stats")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(financeStatsResponse) });
      }
      if (u.includes("/dataset/distribution")) {
        distributionUrls.push(u);
        const column = new URL(u, "http://test.local").searchParams.get("column") ?? "open";
        // PGV-контур: ответ морозится с identity-заголовками -- экспорт
        // привязывается ИМЕННО к показанному распределению.
        return Promise.resolve({
          ok: true,
          headers: new Headers({ "X-Visual-Result-Ref": "vr-finance-distr", "X-Visual-Context-Id": "ctx-finance", "X-Visual-Data-Revision": "0" }),
          json: () => Promise.resolve(financeDistribution(column)),
        });
      }
      if (u.includes("/dataset/decomposition")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ applicable: false, reason: "тест" }) });
      }
      if (u.includes("upload-stops")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ reported: 5, run_id: null }) });
      }
      if (u.includes("/trace")) {
        // Экспортный поток резолвит run_id исследования через GET /trace
        // (единый источник слоя 1): с run_id=null POST /visuals легитимно
        // не уходит -- в этом корпусе run нужен для контрактного assert
        // привязки экспорта к показанному распределению.
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ run_id: "RUN-FINANCE-DISTR", context_id: "ctx-finance", nodes: [] }) });
      }
      if (u.includes("/date-column")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ date_column: "date", has_dataset: true }) });
      }
      if (u.endsWith("/visuals")) {
        // POST /v1/documentation/runs/{run_id}/visuals -- постановка PNG-
        // экспорта в очередь (202, §11): контракт ответа { job: { job_id } }.
        return Promise.resolve({ ok: true, status: 202, json: () => Promise.resolve({ job: { job_id: "job-finance-distr" } }) });
      }
      if (u.includes("/upload")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(financeUploadResponse) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;
  }

  async function uploadFinanceDemoViaCard() {
    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>,
    );
    // Первичная загрузка через карточку демо (SVIS-11.1 путь).
    fireEvent.click(await screen.findByTestId("demo-dataset-finance_ohlcv"));
    await waitFor(() => expect(screen.getByText("Распределение")).toBeInTheDocument());
  }

  it("первичная загрузка: распределение отображаемого признака open воспроизводится на остановке «Распределение»", async () => {
    const distributionUrls: string[] = [];
    mockFinanceDemoFetch(distributionUrls);
    await uploadFinanceDemoViaCard();

    fireEvent.click(screen.getByText("Распределение"));

    // Запрос уходит ИМЕННО для отображаемого признака open (рекомендация
    // селектора): до исправления эффект молча выходил при
    // selectedFeature=null -- запроса не было вовсе.
    await waitFor(() => {
      expect(distributionUrls.some((u) => u.includes("column=open"))).toBe(true);
    });
    await waitFor(() => {
      expect(screen.getByTestId("figure-upload-distribution")).toBeTruthy();
    });
    // Честный заголовок научной формы -- показанный признак (не «—»).
    const frameText = screen.getByTestId("figure-upload-distribution").textContent ?? "";
    expect(frameText).toContain("Распределение признака «open»");
    // Единицы -- из доверенного слоя ответа (SVIS-05).
    expect(screen.getByTestId("figure-subtitle").textContent).toContain("единицы: усл. ден. ед.");
    // Секции заполнены реальными данными ответа -- не «Нет данных».
    expect(screen.getByTestId("figure-section-scatter").textContent).not.toContain("Нет данных");
    expect(screen.getByTestId("figure-section-histogram").textContent).not.toContain("Нет данных");
    expect(screen.getByTestId("figure-section-kde").textContent).not.toContain("Нет данных");
    // Описательная статистика следует отображаемому признаку (не
    // «Статистика недоступна для этой колонки»).
    expect(frameText).toContain("Тип распределения:");
    expect(frameText).not.toContain("Статистика недоступна для этой колонки.");
    // Экспорт привязан к показанному ответу (identity-заголовки + колонка
    // совпадает с отображаемым признаком) -- кнопка активна без фиксации.
    const exportButton = within(screen.getByTestId("figure-upload-distribution")).getByTestId("visual-export-upload.distribution.scatter");
    await waitFor(() => expect(exportButton).toBeEnabled());
    fireEvent.click(exportButton);
    await waitFor(() => {
      const visuals = (global.fetch as jest.Mock).mock.calls.filter(([u]) => String(u).endsWith("/visuals"));
      expect(visuals.length).toBeGreaterThan(0);
      const body = JSON.parse(String(visuals[0][1].body));
      expect(body.selection).toEqual({ selected_column: "open", composition: "distribution-triptych/1" });
    });
  });

  it("рекомендация без фиксации помечается честно (обе остановки); явный выбор close переключает распределение", async () => {
    const distributionUrls: string[] = [];
    mockFinanceDemoFetch(distributionUrls);
    await uploadFinanceDemoViaCard();

    // При незафиксированном признаке пометка называет ОБЕ остановки,
    // на которых показаны данные рекомендации («График» и «Распределение»).
    expect(screen.getByTestId("suggested-feature-hint").textContent).toContain("open");
    expect(screen.getByTestId("suggested-feature-hint").textContent).toContain("График");
    expect(screen.getByTestId("suggested-feature-hint").textContent).toContain("Распределение");

    fireEvent.click(screen.getByText("Распределение"));
    await waitFor(() => {
      expect(distributionUrls.some((u) => u.includes("column=open"))).toBe(true);
    });

    // Явный выбор пользователя -- фиксация (POST) и переключение
    // распределения на выбранную колонку.
    fireEvent.change(screen.getByDisplayValue("open"), { target: { value: "close" } });
    await waitFor(() => {
      const posts = (global.fetch as jest.Mock).mock.calls.filter(
        ([u, init]: unknown[]) => typeof u === "string" && u.includes("/target-column") && (init as RequestInit | undefined)?.method === "POST",
      );
      expect(posts.length).toBeGreaterThan(0);
    });
    await waitFor(() => {
      expect(screen.queryByTestId("suggested-feature-hint")).toBeNull();
    });
    await waitFor(() => {
      expect(distributionUrls.some((u) => u.includes("column=close"))).toBe(true);
    });
    await waitFor(() => {
      const frameText = screen.getByTestId("figure-upload-distribution").textContent ?? "";
      expect(frameText).toContain("Распределение признака «close»");
    });
  });

  it("регрессия: авто-фиксация единственной числовой (forecast_monitor) -- распределение по-прежнему строится по зафиксированному признаку", async () => {
    const distributionUrls: string[] = [];
    // forecast_monitor_synthetic_n150.csv: ровно одна числовая value --
    // бэкенд авто-фиксирует её (source=auto), селектор показывает value.
    const forecastUpload = {
      ...okUploadResponse,
      name: "forecast_monitor_synthetic_n150.csv",
      columns_info: [
        { name: "date", dtype: "object", type_icon: "datetime", non_null: 147, nulls: 3, unique: 150 },
        { name: "value", dtype: "float64", type_icon: "numeric", non_null: 147, nulls: 3, unique: 147 },
      ],
    };
    global.fetch = jest.fn((url: string) => {
      const u = typeof url === "string" ? url : String(url);
      if (u.includes("/session/current")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ has_active_dataset: false, dataset: null, stages: {}, last_active_stage: null, updated_at: null }) });
      }
      if (u.endsWith("/session/dataset")) {
        return Promise.resolve({ ok: false, json: () => Promise.resolve(null) });
      }
      if (u.includes("/dataset/structure-detection")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(defaultStructureDetection) });
      }
      if (u.includes("/dataset/timeseries")) {
        const column = new URL(u, "http://test.local").searchParams.get("column") ?? "value";
        return Promise.resolve({
          ok: true,
          headers: new Headers(),
          json: () => Promise.resolve({
            column,
            date_column: "date",
            display_name: `Признак ${column}`,
            points: [{ x: "2022-01-03T00:00:00", t: Date.UTC(2022, 0, 3), y: 152.4 }],
            sampled: false,
            sampling_method: null,
            original_count: 1,
            was_resorted: false,
            time_kind: "date_only",
            render_mode: "line",
            units: { value: "усл. ед.", reason: null },
          }),
        });
      }
      if (u.includes("/target-column")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ target_column: "value", target_column_source: "auto", suggested_column: "value", available_columns: ["value"], has_dataset: true }),
        });
      }
      if (u.includes("/dataset/stats")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(financeStatsResponse) });
      }
      if (u.includes("/dataset/distribution")) {
        distributionUrls.push(u);
        const column = new URL(u, "http://test.local").searchParams.get("column") ?? "value";
        return Promise.resolve({
          ok: true,
          headers: new Headers({ "X-Visual-Result-Ref": "vr-fm-distr", "X-Visual-Context-Id": "ctx-fm", "X-Visual-Data-Revision": "0" }),
          json: () => Promise.resolve(financeDistribution(column)),
        });
      }
      if (u.includes("upload-stops")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ reported: 5, run_id: null }) });
      }
      if (u.includes("/trace")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ run_id: null, nodes: [] }) });
      }
      if (u.includes("/upload")) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(forecastUpload) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;

    render(
      <AppShellProvider>
        <TsAnalysisUpload />
      </AppShellProvider>,
    );
    fireEvent.click(await screen.findByTestId("demo-dataset-forecast_monitor_n150"));
    await waitFor(() => expect(screen.getByText("Распределение")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Распределение"));
    await waitFor(() => {
      expect(distributionUrls.some((u) => u.includes("column=value"))).toBe(true);
    });
    // Авто-фиксация -- прежняя честная пометка «выбрано автоматически».
    expect(screen.getByTestId("auto-selected-hint")).toBeInTheDocument();
    const frameText = screen.getByTestId("figure-upload-distribution").textContent ?? "";
    expect(frameText).toContain("Распределение признака «value»");
  });
});

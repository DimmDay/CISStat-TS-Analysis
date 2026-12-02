// packages/ui/components/svis09-export-wiring.test.tsx
//
// SVIS-09 -- экранное подключение response-bound freeze:
//  1. VisualExportButton захватывает identity источника В МОМЕНТ ПОКАЗА
//     (один GET /visual-sources на маунте) и ПОВТОРЯЕТ его при клике --
//     клик не делает свежего «доказательства показа»;
//  2. selection (resolved display selection) передаётся в POST;
//  3. VisualExportChartScope пробрасывает selection вниз;
//  4. честный fallback: без captureIdentity -- прежний legacy-поток.

import "@testing-library/jest-dom";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import { VisualExportButton, VisualExportChartScope } from "./VisualExportButton";

const fetchMock = jest.fn();
jest.mock("../lib/browserTransport", () => ({
  apiFetch: (...args: unknown[]) => fetchMock(...args),
}));
jest.mock("../lib/apiClient", () => ({ getApiBase: () => "/api" }));

const TRACE = {
  run_id: "run-1",
  context_id: "ctx-1",
};
const SOURCES = {
  run_id: "run-1",
  sources: [
    {
      view_id: "upload.distribution.histogram",
      export_ready: true,
      latest_result: {
        artifact_id: "art-9",
        result_ref: "vr-hist-77",
        digest: "dig-77",
        computed_at: "2026-12-02T09:00:00+00:00",
        computed_at_reason: null,
        context_id: "ctx-1",
        data_revision: 7,
      },
      latest_snapshot: null,
      unavailable_reason: null,
    },
  ],
};
const EXPORT_OK = {
  run_id: "run-1",
  view_id: "upload.distribution.histogram",
  result_artifact_id: "art-9",
  result_ref: "vr-hist-77",
  snapshot_artifact_id: "snap-1",
  document_id: "doc-1",
  print_revision_id: "rev-1",
  print_kind: "V01",
  profile_id: "figure-landscape",
  job: { job_id: "job-1", state: "queued", format: "png", attempt: 1 },
  status_url: "/v1/documentation/jobs/job-1",
};

function jsonResponse(status: number, body: unknown) {
  return { ok: status < 400, status, json: async () => body };
}

beforeEach(() => fetchMock.mockReset());

describe("SVIS-09: identity сохраняется в момент показа и переиспользуется", () => {
  test("captureIdentity: один GET на маунт, клик шлёт сохранённый result_ref", async () => {
    fetchMock
      // маунт: /trace (run_id) + /visual-sources (identity)
      .mockImplementationOnce(() => jsonResponse(200, TRACE))
      .mockImplementationOnce(() => jsonResponse(200, SOURCES))
      // клик: /trace повторно (resolveCurrentRun) + POST /visuals
      .mockImplementationOnce(() => jsonResponse(200, TRACE))
      .mockImplementationOnce(() => jsonResponse(202, EXPORT_OK));

    render(
      <VisualExportButton
        viewId="upload.distribution.histogram"
        label="Скачать PNG: гистограмма"
        captureIdentity
        selection={{ selected_column: "Оборот", bins: 12 }}
      />,
    );

    await waitFor(() => {
      // Ровно ОДИН запрос /visual-sources на показ (не на клик).
      const sourcesCalls = fetchMock.mock.calls.filter((call) =>
        String(call[0]).includes("/visual-sources"),
      );
      expect(sourcesCalls.length).toBe(1);
    });

    fireEvent.click(screen.getByTestId("visual-export-upload.distribution.histogram"));

    await waitFor(() => {
      expect(screen.getByTestId("visual-export-status-upload.distribution.histogram"))
        .toHaveTextContent("Задание job-1");
    });
    const sourcesCallsAfterClick = fetchMock.mock.calls.filter((call) =>
      String(call[0]).includes("/visual-sources"),
    );
    // Клик НЕ делает свежего «доказательства показа» (§6 SVIS-09,
    // строка 1): /visual-sources по-прежнему один.
    expect(sourcesCallsAfterClick.length).toBe(1);
    const postCall = fetchMock.mock.calls.find((call) =>
      String(call[0]).includes("/visuals") && !String(call[0]).includes("visual-sources"),
    );
    expect(postCall).toBeDefined();
    const body = JSON.parse(String((postCall![1] as RequestInit).body)) as Record<string, unknown>;
    expect(body["result_ref"]).toBe("vr-hist-77");
    expect(body["expected_data_revision"]).toBe(7);
    expect(body["selection"]).toEqual({ selected_column: "Оборот", bins: 12 });
    expect(body["expected_context_id"]).toBe("ctx-1");
  });

  test("без captureIdentity -- legacy-поток без /visual-sources", async () => {
    fetchMock
      .mockImplementationOnce(() => jsonResponse(200, TRACE))
      .mockImplementationOnce(() => jsonResponse(202, EXPORT_OK));
    render(
      <VisualExportButton
        viewId="upload.overview.tech_table"
        label="Скачать PNG: типы колонок"
      />,
    );
    fireEvent.click(screen.getByTestId("visual-export-upload.overview.tech_table"));
    await waitFor(() => {
      expect(screen.getByTestId("visual-export-status-upload.overview.tech_table"))
        .toHaveTextContent("Задание job-1");
    });
    expect(
      fetchMock.mock.calls.filter((call) => String(call[0]).includes("/visual-sources")).length,
    ).toBe(0);
  });

  test("capture не удался -- клик честно идёт legacy-потоком (без result_ref)", async () => {
    fetchMock
      .mockImplementationOnce(() => jsonResponse(200, TRACE))
      .mockImplementationOnce(() => jsonResponse(500, { detail: { code: "boom" } }))
      .mockImplementationOnce(() => jsonResponse(200, TRACE))
      .mockImplementationOnce(() => jsonResponse(202, EXPORT_OK));
    render(
      <VisualExportButton
        viewId="upload.distribution.histogram"
        captureIdentity
      />,
    );
    await waitFor(() => {
      expect(fetchMock.mock.calls.length).toBeGreaterThanOrEqual(2);
    });
    fireEvent.click(screen.getByTestId("visual-export-upload.distribution.histogram"));
    await waitFor(() => {
      expect(screen.getByTestId("visual-export-status-upload.distribution.histogram"))
        .toHaveTextContent("Задание job-1");
    });
    const postCall = fetchMock.mock.calls.find((call) =>
      String(call[0]).includes("/visuals") && !String(call[0]).includes("visual-sources"),
    );
    const body = JSON.parse(String((postCall![1] as RequestInit).body)) as Record<string, unknown>;
    expect("result_ref" in body).toBe(false);
  });
});

describe("SVIS-09: VisualExportChartScope пробрасывает selection", () => {
  test("scope передаёт selection в кнопку (сериализуется в POST)", async () => {
    fetchMock
      .mockImplementationOnce(() => jsonResponse(200, TRACE))
      .mockImplementationOnce(() => jsonResponse(200, SOURCES))
      .mockImplementationOnce(() => jsonResponse(200, TRACE))
      .mockImplementationOnce(() => jsonResponse(202, EXPORT_OK));
    render(
      <VisualExportChartScope
        viewId="upload.distribution.histogram"
        label="гистограмма"
        captureIdentity
        selection={{ selected_column: "Оборот", bins: 12 }}
      >
        <svg data-testid="fake-chart" width="10" height="10" />
      </VisualExportChartScope>,
    );
    await waitFor(() => {
      expect(
        fetchMock.mock.calls.filter((call) => String(call[0]).includes("/visual-sources")).length,
      ).toBe(1);
    });
    fireEvent.click(screen.getByTestId("visual-export-upload.distribution.histogram"));
    await waitFor(() => {
      expect(screen.getByTestId("visual-export-status-upload.distribution.histogram"))
        .toHaveTextContent("Задание job-1");
    });
    const postCall = fetchMock.mock.calls.find((call) =>
      String(call[0]).includes("/visuals") && !String(call[0]).includes("visual-sources"),
    );
    const body = JSON.parse(String((postCall![1] as RequestInit).body)) as Record<string, unknown>;
    expect(body["selection"]).toEqual({ selected_column: "Оборот", bins: 12 });
  });
});

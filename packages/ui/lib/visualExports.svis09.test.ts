// packages/ui/lib/visualExports.svis09.test.ts
//
// SVIS-09 -- response-bound экспорт на клиенте:
//  1. requestVisualExport сериализует response-bound identity
//     (result_ref/expected_data_revision) и resolved display selection
//     в тело POST /visuals (UI сохраняет идентичность показанного
//     ответа, а не берёт «последнее» на бэкенде);
//  2. captureVisualSourceIdentity -- ОДНОКРАТНЫЙ захват identity
//     источника в момент показа (GET /visual-sources), честное null
//     при отсутствии frozen результата;
//  3. человеческая фраза отказа расширена честно (binding/selection
//     коды сохраняют прежние тексты).

import { captureVisualSourceIdentity, requestVisualExport, visualSourceIdentityFromHeaders } from "./visualExports";

const fetchMock = jest.fn();
jest.mock("./browserTransport", () => ({ apiFetch: (...args: unknown[]) => fetchMock(...args) }));
jest.mock("./apiClient", () => ({ getApiBase: () => "/api" }));

beforeEach(() => fetchMock.mockReset());

test("shown-response headers preserve revision zero and reject incomplete or unsafe identities", () => {
  const headers = (values: Record<string, string>) => ({ get: (key: string) => values[key] ?? null });
  const good = { "X-Visual-Result-Ref": "vr-shown", "X-Visual-Context-Id": "ctx-shown", "X-Visual-Data-Revision": "0" };
  expect(visualSourceIdentityFromHeaders(headers(good))).toEqual({ result_ref: "vr-shown", context_id: "ctx-shown", data_revision: 0, digest: null });
  for (const key of Object.keys(good)) {
    const incomplete: Record<string, string> = { ...good }; delete incomplete[key];
    expect(visualSourceIdentityFromHeaders(headers(incomplete))).toBeNull();
  }
  for (const revision of ["-1", "NaN", "1.5", "9007199254740993"]) {
    expect(visualSourceIdentityFromHeaders(headers({ ...good, "X-Visual-Data-Revision": revision }))).toBeNull();
  }
  expect(visualSourceIdentityFromHeaders(undefined)).toBeNull();
});

describe("SVIS-09: requestVisualExport несёт response-bound identity и selection", () => {
  test("result_ref/expected_data_revision/selection попадают в тело POST", async () => {
    fetchMock.mockResolvedValueOnce({
      ok: true,
      status: 202,
      json: async () => ({
        run_id: "run-1",
        view_id: "upload.distribution.histogram",
        result_artifact_id: "art-1",
        result_ref: "vr-1",
        snapshot_artifact_id: "snap-1",
        document_id: "doc-1",
        print_revision_id: "rev-1",
        print_kind: "V01",
        profile_id: "figure-landscape",
        job: { job_id: "job-1", state: "queued", format: "png", attempt: 1 },
        status_url: "/v1/documentation/jobs/job-1",
      }),
    });
    const outcome = await requestVisualExport({
      runId: "run-1",
      viewId: "upload.distribution.histogram",
      resultRef: "vr-1",
      expectedDataRevision: 7,
      selection: { selected_column: "Оборот", bins: 12 },
    });
    expect(outcome.ok).toBe(true);
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/documentation/runs/run-1/visuals");
    const body = JSON.parse(String(init.body)) as Record<string, unknown>;
    expect(body["result_ref"]).toBe("vr-1");
    expect(body["expected_data_revision"]).toBe(7);
    expect(body["selection"]).toEqual({ selected_column: "Оборот", bins: 12 });
  });

  test("пустые identity/selection не сериализуются (совместимость legacy)", async () => {
    fetchMock.mockResolvedValueOnce({
      ok: true,
      status: 202,
      json: async () => ({ job: { job_id: "job-2" } }),
    });
    await requestVisualExport({ runId: "run-1", viewId: "upload.overview.tech_table" });
    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const body = JSON.parse(String(init.body)) as Record<string, unknown>;
    expect("result_ref" in body).toBe(false);
    expect("expected_data_revision" in body).toBe(false);
    expect("selection" in body).toBe(false);
  });
});

describe("SVIS-09: captureVisualSourceIdentity -- захват в момент показа", () => {
  test("извлекает identity последнего frozen результата view", async () => {
    fetchMock.mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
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
              context_id: "ctx-77",
              data_revision: 7,
            },
            latest_snapshot: null,
            unavailable_reason: null,
          },
        ],
      }),
    });
    const identity = await captureVisualSourceIdentity(
      "run-1",
      "upload.distribution.histogram",
    );
    expect(identity).toEqual({
      result_ref: "vr-hist-77",
      context_id: "ctx-77",
      data_revision: 7,
      digest: "dig-77",
    });
    const [url] = fetchMock.mock.calls[0] as [string];
    expect(url).toBe("/api/v1/documentation/runs/run-1/visual-sources");
  });

  test("view без frozen результата -- честное null (не фабрикация)", async () => {
    fetchMock.mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        run_id: "run-1",
        sources: [
          {
            view_id: "upload.distribution.histogram",
            export_ready: false,
            latest_result: null,
            latest_snapshot: null,
            unavailable_reason: "view_not_opened",
          },
        ],
      }),
    });
    const identity = await captureVisualSourceIdentity(
      "run-1",
      "upload.distribution.histogram",
    );
    expect(identity).toBeNull();
  });

  test("сеть недоступна -- честное null", async () => {
    fetchMock.mockRejectedValueOnce(new Error("offline"));
    const identity = await captureVisualSourceIdentity(
      "run-1",
      "upload.distribution.histogram",
    );
    expect(identity).toBeNull();
  });
});

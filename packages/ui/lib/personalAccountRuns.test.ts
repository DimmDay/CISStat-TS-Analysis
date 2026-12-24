import {
  validateRuns,
  personalAccountRuns,
  workingRun,
  resumePersonalRun,
  researchDestination,
  readRunHistory,
} from "./personalAccountRuns";
import { apiFetch } from "./browserTransport";
import { restoreResearchRun } from "./researchOwnership";
import fixture from "../../../tests/fixtures/pa03/mono.json";
jest.mock("./browserTransport", () => ({ apiFetch: jest.fn() }));
const fetch = apiFetch as jest.Mock;
const session = fixture.session as any;
const row = {
  run_id: "RUN-00000001",
  dataset_name: "saved.csv",
  target_column: null,
  status: "active",
  created_at: "2026-12-24T09:00:00Z",
  last_active_at: "2026-12-24T09:00:00Z",
  availability: [{ action: "open", state: "allowed", reasons: [] }],
  working_data: "session_pointer",
};
const page = () => ({
  schema_version: "personal_account.runs/1",
  account_id: session.account_id,
  tenant_id: fixture.overview.context.tenant_id,
  history_mode: "saved_history",
  filters: { status: null },
  rows: [row],
  next_cursor: null,
  observed_at: row.created_at,
  server_now: row.created_at,
});
const response = (body: any) => ({ ok: true, json: async () => body });
beforeEach(() => jest.resetAllMocks());
test("account tenant filter and row validation fail closed", () => {
  expect(validateRuns(page(), session, null).rows).toHaveLength(1);
  for (const data of [
    { ...page(), account_id: "other" },
    { ...page(), tenant_id: "other" },
    { ...page(), rows: [row, row] },
    { ...page(), rows: [{ ...row, status: "unknown" }] },
    { ...page(), filters: { status: "paused" } },
  ])
    expect(() => validateRuns(data, session, null)).toThrow();
});
test("first-party bounded read encodes cursor and abort signal", async () => {
  fetch.mockResolvedValue(response(page()));
  const controller = new AbortController();
  await personalAccountRuns(
    session,
    { status: null, cursor: "a+/=", limit: 20 },
    controller.signal,
  );
  expect(fetch).toHaveBeenCalledWith(
    "/api/v1/personal-account/runs?limit=20&cursor=a%2B%2F%3D",
    expect.objectContaining({
      cache: "no-store",
      credentials: "same-origin",
      redirect: "error",
      signal: controller.signal,
    }),
  );
});
test("resume and raw restore are single governed POST without chained commands", async () => {
  fetch.mockResolvedValue(response({ run_id: row.run_id, status: "active" }));
  await resumePersonalRun(row.run_id);
  expect(fetch).toHaveBeenCalledWith(
    "/api/v1/progress/runs/RUN-00000001/resume",
    { method: "POST", cache: "no-store" },
  );
  fetch.mockClear();
  await restoreResearchRun(row.run_id);
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(fetch).toHaveBeenCalledWith(
    "/api/v1/progress/runs/RUN-00000001/restore",
    { method: "POST", cache: "no-store" },
  );
  await expect(resumePersonalRun("../../other")).rejects.toThrow();
});
test("working pointer cross-check rejects inconsistent current context", async () => {
  fetch
    .mockResolvedValueOnce(response({ run_id: row.run_id, context_id: "a" }))
    .mockResolvedValueOnce(
      response({ has_active_dataset: true, dataset: {}, context_id: "b" }),
    );
  await expect(workingRun()).rejects.toThrow(/контекст/);
});
test("stage destinations use canonical allowlist and effective restrictions", () => {
  expect(researchDestination("eda", [])).toBe("/eda");
  expect(researchDestination("eda", ["eda"])).toBe("/upload");
  expect(researchDestination("https://evil.invalid", [])).toBe("/upload");
});
test("history only projects safe facts and checks returned run ID", async () => {
  fetch.mockResolvedValue(
    response({
      ...row,
      session_id: "secret",
      dataset_fingerprint: "secret",
      events: [
        {
          type: "run_paused",
          stage: "eda",
          ts: row.created_at,
          payload: { password: "secret" },
        },
      ],
      checkpoints: [],
      context_id: "ctx",
      data_revision: 0,
    }),
  );
  const history = await readRunHistory(row.run_id);
  expect(JSON.stringify(history)).not.toContain("secret");
  fetch.mockResolvedValue(
    response({ ...row, run_id: "RUN-00000002", events: [] }),
  );
  await expect(readRunHistory(row.run_id)).rejects.toThrow();
});

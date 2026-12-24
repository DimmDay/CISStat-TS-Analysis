import { personalAccountOverview, validateOverview } from "./personalAccount";
import { apiFetch } from "./browserTransport";
import type { AuthSession } from "./authClient";
import fixture from "../../../tests/fixtures/pa03/mono.json";
jest.mock("./browserTransport", () => ({ apiFetch: jest.fn() }));
const request = apiFetch as jest.Mock,
  session = fixture.session as AuthSession;
const copy = () => JSON.parse(JSON.stringify(fixture.overview));
beforeEach(() => request.mockReset());
test("same origin no-store transport and abort signal, exact schema/context", async () => {
  const signal = new AbortController().signal;
  request.mockResolvedValue({ ok: true, json: async () => copy() });
  expect(await personalAccountOverview(session, signal)).toEqual(
    fixture.overview,
  );
  expect(request).toHaveBeenCalledWith("/api/v1/personal-account/overview", {
    credentials: "same-origin",
    cache: "no-store",
    redirect: "error",
    signal,
  });
  for (const field of [
    "subject_id",
    "account_id",
    "tenant_id",
    "entitlement_version",
    "account_type",
    "plan",
  ]) {
    const wire = copy();
    wire.context[field] = "foreign";
    expect(() => validateOverview(wire, session)).toThrow();
  }
  const wire = copy();
  wire.session.session_id = "foreign";
  expect(() => validateOverview(wire, session)).toThrow();
});
test("invalid schema, clocks, numeric precision, missing rows fail closed", () => {
  for (const mutate of [
    (x: any) => (x.schema_version = "future/2"),
    (x: any) => (x.server_now = "bad"),
    (x: any) => (x.session.idle_expires_at = "bad"),
    (x: any) => (x.resources[0].available.value = 1),
    (x: any) => (x.resources[1].issued.value = 9007199254740992),
    (x: any) => (x.resources[0].available.state = "unknown"),
    (x: any) => x.resources.shift(),
    (x: any) => (x.capabilities.can_use_api = "yes"),
  ]) {
    const wire = copy();
    mutate(wire);
    expect(() => validateOverview(wire, session)).toThrow();
  }
});
test("503 and access refusals expose safe localized reasons only", async () => {
  for (const [status, code] of [
    [503, "source_unavailable"],
    [403, "account_expired"],
  ] as const) {
    request.mockResolvedValue({
      ok: false,
      status,
      json: async () => ({ detail: { code, message: "PRIVATE SQL" } }),
    });
    await expect(personalAccountOverview(session)).rejects.toMatchObject({
      status,
      code,
    });
    await expect(personalAccountOverview(session)).rejects.not.toThrow(
      "PRIVATE",
    );
  }
});

test("PA04 additive projection rejects unsafe dates/state and never grants another origin", () => {
  for (const demo of [
    {
      personal_trial: {
        state: "again",
        issued_at: "2026-12-01T00:00:00Z",
        expires_at: "2026-12-30T00:00:00Z",
      },
    },
    {
      personal_trial: {
        state: "active",
        issued_at: "bad",
        expires_at: "2026-12-30T00:00:00Z",
      },
    },
    {
      campaign: {
        issued_at: "2026-12-01T00:00:00Z",
        expires_at: "2026-12-30T00:00:00Z",
        campaign_starts_at: "2026-12-01T00:00:00Z",
        campaign_ends_at: "2026-12-31T00:00:00Z",
        retention_hours: 24,
        cleanup_not_before: "2026-12-31T00:00:00Z",
      },
    },
    { email: "private" },
  ]) {
    const wire = { ...copy(), demo };
    expect(() => validateOverview(wire, session)).toThrow();
  }
});

test("PA04 actual reader per-file/per-dataset row semantics stay per item", () => {
  const { formatAvailable } = jest.requireActual("./personalAccount");
  const rows = require("../../../tests/fixtures/pa04/metric_rows.json");
  const wire = copy();
  wire.resources = wire.resources.map(
    (r: any) => rows.find((next: any) => next.metric === r.metric) ?? r,
  );
  expect(() => validateOverview(wire, session)).not.toThrow();
  expect(formatAvailable(rows[0])).toBe("До 4194304 байт на файл");
  expect(formatAvailable(rows[1])).toBe("До 50000 в каждом датасете");
});

export const account = {
  account_id: "00000000-0000-4000-8000-000000000001",
  account_type: "mono",
  plan: "starter",
  status: "active",
  entitlement_version: 3,
  plan_expires_at: null,
  membership_status: "active",
};
export const identity = {
  subject_id: "00000000-0000-4000-8000-000000000002",
  subject_version: 2,
  kind: "person",
  status: "active",
  email_verified: true,
};
export const profile = {
  plan: "starter" as const,
  limits: {
    max_dataset_rows: null,
    max_api_calls_per_month: 0,
    max_analyses_total: 20,
  },
  concurrency: 1,
};
export const context = {
  schema_version: "arp.profile-context/1" as const,
  observed_at: "2026-12-11T12:00:00Z",
  account,
  identity,
  prepared_profile_version: 1,
  prepared_policy: profile,
  initial_policy: profile,
  active_policy: null,
  access_period: null,
  runtime_enabled: true,
  sources: [],
  sources_truncated: false,
  source: {
    scope_id: "00000000-0000-4000-8000-000000000003",
    version: 2,
    starts_at: "2026-12-01T00:00:00Z",
    ends_at: "2027-03-01T00:00:00Z",
    budgets: [
      ...["analysis", "cu", "concurrency"].map((metric) => ({
        metric,
        period: "lifetime",
        version: 4,
        limit_units: "1000000000",
        spent: "10",
        reserved: "2",
        available: "999999988",
      })),
      ...["2026-12", "2027-01", "2027-02"].map((period) => ({
        metric: "api",
        period,
        version: 5,
        limit_units: "10000",
        spent: "1",
        reserved: "0",
        available: "9999",
      })),
    ],
  },
};
export const inputs = {
  ends: "2027-02-01T00:00",
  analyses: "20",
  api: "1000",
  concurrency: "1",
  envelopeCu: "100",
  credit: "100",
  reason: "Explicit support decision",
  shared: true,
  multi: false,
};

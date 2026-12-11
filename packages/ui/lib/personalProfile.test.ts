import {
  policyFromInputs,
  issueFromInputs,
  utcEnd,
  profileSignature,
} from "./personalProfile";
import { account, context, profile, inputs } from "./personalProfile.fixture";

test("nullable full replacement keeps zero distinct, no feature or role override", () => {
  expect(
    policyFromInputs({
      plan: "starter",
      rows: "",
      api: "0",
      analyses: "20",
      concurrency: "1",
    }),
  ).toEqual(profile);
  expect(() =>
    policyFromInputs({
      plan: "internal",
      rows: "",
      api: "",
      analyses: "",
      concurrency: "1",
    }),
  ).toThrow();
  for (const value of ["1.5", "-1", "1e3", "9007199254740993"])
    expect(() =>
      policyFromInputs({
        plan: "starter",
        rows: "1",
        api: value,
        analyses: "20",
        concurrency: "1",
      }),
    ).toThrow();
});
test("funding versions cover exact half-open UTC months and decimal CU stays exact", () => {
  const body = issueFromInputs(
    context as any,
    { ...inputs, credit: "0.000001", envelopeCu: "0.000001" },
    "1234567890123456",
  );
  expect(body.ends_at).toBe("2027-02-01T00:00:00.000Z");
  expect(
    body.funding.budgets.filter((b) => b.metric === "api").map((b) => b.period),
  ).toEqual(["2026-12", "2027-01"]);
  expect(body.credit.micro_cu).toBe(1);
  expect(body).toMatchObject({
    expected_account_version: 3,
    expected_subject_version: 2,
    expected_profile_version: 1,
    expected_access_version: 0,
    expected_current_period_id: null,
    acknowledge_multi_account_id: null,
  });
});
test("invalid time, missing months, nonfinite source, unsafe CAS and unacknowledged MULTI refuse before HTTP", () => {
  expect(() => utcEnd("not-a-date")).toThrow();
  expect(() =>
    issueFromInputs(
      {
        ...context,
        account: {
          ...account,
          entitlement_version: Number.MAX_SAFE_INTEGER + 1,
        },
      } as any,
      inputs,
      "1234567890123456",
    ),
  ).toThrow();
  expect(() =>
    issueFromInputs(
      { ...context, account: { ...account, account_type: "multi" } } as any,
      inputs,
      "1234567890123456",
    ),
  ).toThrow();
  expect(() =>
    issueFromInputs(
      { ...context, source: { ...context.source, budgets: [] } } as any,
      inputs,
      "1234567890123456",
    ),
  ).toThrow();
  expect(() =>
    issueFromInputs(
      {
        ...context,
        source: {
          ...context.source,
          budgets: context.source.budgets.map((b) => ({
            ...b,
            limit_units: null,
          })),
        },
      } as any,
      inputs,
      "1234567890123456",
    ),
  ).toThrow();
  expect(() =>
    issueFromInputs(
      context as any,
      { ...inputs, credit: "100.0000001" },
      "1234567890123456",
    ),
  ).toThrow();
  expect(() =>
    issueFromInputs(
      context as any,
      { ...inputs, shared: false },
      "1234567890123456",
    ),
  ).toThrow();
});
test("policy signatures use values and not object key order", () => {
  expect(profileSignature(profile)).toBe(
    profileSignature({
      ...profile,
      limits: {
        max_analyses_total: 20,
        max_api_calls_per_month: 0,
        max_dataset_rows: null,
      },
    }),
  );
});

test("issue never advances a representable CAS into an unrepresentable receipt", () => {
  for (const changed of [
    {
      ...context,
      account: {
        ...context.account,
        entitlement_version: Number.MAX_SAFE_INTEGER,
      },
    },
    {
      ...context,
      access_period: {
        access_version: Number.MAX_SAFE_INTEGER,
        period_id: "00000000-0000-4000-8000-000000000004",
      },
    },
  ])
    expect(() =>
      issueFromInputs(changed as any, inputs, "1234567890123456"),
    ).toThrow();
});

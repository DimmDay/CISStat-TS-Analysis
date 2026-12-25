/* PA06 reuses real PA04/05 browser oracles with strict whole-document layout. */
const fs = require("node:fs"),
  path = require("node:path"),
  { spawnSync } = require("node:child_process"),
  assert = require("node:assert/strict");
const root = path.resolve(__dirname, "../.."),
  out = path.join(__dirname, "protocols");
assert(/^v22\./.test(process.version), "PA06 requires Node22 like CI");
assert(
  process.env.CISSTAT_TEST_CHROMIUM_PATH,
  "Explicit local Chromium required",
);
const base =
  process.env.CISSTAT_PA_BASE_SHA || "e07750cd85a8c222dfaff5768e16ce79e6ef70fb";
assert(/^[0-9a-f]{40}$/.test(base));
const suites = [];
for (const [task, count] of [
  ["pa04", 78],
  ["pa05", 60],
]) {
  const evidence = path.join(out, task + "-browser.json");
  const env = {
    ...process.env,
    CISSTAT_PA_BASE_SHA: base,
    CISSTAT_PA_EVIDENCE_PATH: evidence,
    CISSTAT_PA_STRICT_LAYOUT: "1",
  };
  const result = spawnSync(
    process.execPath,
    [path.join(root, "scripts", task, "verify_ui.cjs")],
    { cwd: root, env, encoding: "utf8", timeout: 300000 },
  );
  fs.writeFileSync(
    path.join(out, task + "-browser.txt"),
    (result.stdout || "") + (result.stderr || ""),
  );
  assert.equal(result.status, 0, task + " browser failed; inspect protocol");
  const report = JSON.parse(fs.readFileSync(evidence));
  assert.equal(report.base, base);
  assert.equal(report.passed, true);
  assert.equal(report.cases.length, count);
  suites.push({ task, cases: count, evidence: path.relative(root, evidence) });
}
fs.writeFileSync(
  path.join(out, "browser.json"),
  JSON.stringify(
    {
      schema_version: "pa06.browser/1",
      base,
      passed: true,
      whole_document_layout: true,
      suites,
      cases: suites.reduce((n, s) => n + s.cases, 0),
      scope:
        "Real built pages, synthetic first-party replies; SQL authority tested separately; PA05 destination intercepted.",
    },
    null,
    2,
  ) + "\n",
);
console.log(
  JSON.stringify({ passed: true, cases: 138, whole_document_layout: true }),
);

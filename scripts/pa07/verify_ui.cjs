/* Real built pages, synthetic first-party API. Native SQL authority is tested separately. */
const fs = require("node:fs"),
  path = require("node:path"),
  { spawn } = require("node:child_process"),
  assert = require("node:assert/strict");
const { chromium } = require("playwright-core");
const root = path.resolve(__dirname, "../..");
const evidencePath =
  process.env.CISSTAT_PA_EVIDENCE_PATH ||
  path.join(__dirname, "protocols/browser.json");
async function wholePage(page) {
  if (process.env.CISSTAT_PA_STRICT_LAYOUT === "1") {
    const size = await page.evaluate(() => ({
      width: innerWidth,
      scroll: document.documentElement.scrollWidth,
    }));
    assert(size.scroll <= size.width + 1, JSON.stringify(size));
  }
}
const mono = JSON.parse(
    fs.readFileSync(path.join(root, "tests/fixtures/pa03/mono.json")),
  ),
  modes = JSON.parse(
    fs.readFileSync(path.join(root, "tests/fixtures/pa04/browser.json")),
  );
const clone = (x) => JSON.parse(JSON.stringify(x));
const row = (changes = {}) => ({
  run_id: "RUN-00000001",
  dataset_name: "saved-own.csv",
  target_column: "value",
  status: "paused",
  author: "psx-safe",
  created_at: "2026-12-24T09:00:00Z",
  last_active_at: "2026-12-24T09:01:00Z",
  working_data: "raw_available",
  availability: [
    { action: "open", state: "unknown", reasons: ["session_pointer_unknown"] },
    {
      action: "resume",
      state: "unknown",
      reasons: ["session_pointer_unknown"],
    },
    { action: "restore", state: "allowed", reasons: [] },
    { action: "view", state: "allowed", reasons: [] },
  ],
  ...changes,
});
(async () => {
  assert(process.env.CISSTAT_TEST_CHROMIUM_PATH);
  const browser = await chromium.launch({
    executablePath: process.env.CISSTAT_TEST_CHROMIUM_PATH,
    headless: true,
    args: ["--no-sandbox"],
  });
  const servers = [],
    cases = [];
  async function start(app, port) {
    const child = spawn(
      process.execPath,
      [
        require.resolve("next/dist/bin/next"),
        "start",
        path.join(root, "apps", app),
        "--hostname",
        "127.0.0.1",
        "--port",
        String(port),
      ],
      {
        cwd: root,
        env: { ...process.env, NEXT_TELEMETRY_DISABLED: "1" },
        stdio: ["ignore", "pipe", "pipe"],
      },
    );
    servers.push(child);
    await new Promise((resolve, reject) => {
      const timer = setTimeout(
        () => reject(Error("Next readiness " + app)),
        20000,
      );
      child.once("exit", (c) => {
        clearTimeout(timer);
        reject(Error("Next exited " + c));
      });
      child.stdout.on("data", (c) => {
        if (c.toString().includes("Ready in")) {
          clearTimeout(timer);
          resolve();
        }
      });
      child.stderr.on("data", (c) => process.stderr.write(c));
    });
  }
  try {
    await start("standalone", 3200);
    await start("embedded", 3201);
    for (const [shell, port] of [
      ["standalone", 3200],
      ["embedded", 3201],
    ]) {
      for (const width of [320, 768, 1440])
        for (const theme of ["light", "dark"])
          for (const kind of [
            "raw",
            "current",
            "completed",
            "member",
            "demo", "workspace", "delete",
          ]) {
            const context = await browser.newContext({
              viewport: { width, height: 1100 },
              colorScheme: theme,
            });
            await context.addInitScript(
              (t) => localStorage.setItem("cisstat-theme", t),
              theme,
            );
            const page = await context.newPage(),
              errors = [],
              requests = [],
              commands = [];
            page.on("pageerror", (e) => errors.push(e.message));
            const fixture = clone(
              kind === "member"
                ? modes.multi_member
                : kind === "demo"
                  ? modes.campaign
                  : mono,
            );
            let current = kind === "current" || kind === "demo";
            let restored = false, deleted = false,
              resumed = false;
            const r = row(
              kind === "completed"
                ? {
                    status: "completed",
                    working_data: "source_missing",
                    availability: [
                      {
                        action: "restore",
                        state: "blocked",
                        reasons: ["run_completed", "source_missing"],
                      },
                      { action: "view", state: "allowed", reasons: [] },
                    ],
                  }
                : current
                  ? {
                      working_data: "session_pointer",
                      availability: [
                        { action: "resume", state: "allowed", reasons: [] },
                        {
                          action: "restore",
                          state: "blocked",
                          reasons: ["history_not_included"],
                        },
                        { action: "view", state: "allowed", reasons: [] },
                      ],
                    }
                  : {},
            );
            if (kind === "workspace") r.run_id = "legacy-research-001";
            const listed = [r, ...(["workspace", "delete"].includes(kind) ? Array.from({length:14}, (_,i) => ({...r,run_id:`legacy-${i+2}`})) : [])];
            await page.route("**/api/v1/**", async (route) => {
              const req = route.request(),
                url = new URL(req.url()),
                p = url.pathname;
              requests.push([req.method(), p]);
              let body = {},
                status = 200;
              if (["POST", "DELETE"].includes(req.method()) && !req.headers()["x-csrf-token"])
                return route.fulfill({
                  status: 403,
                  headers: { "x-cisstat-csrf": "required" },
                  contentType: "application/json",
                  body: JSON.stringify({ detail: { code: "csrf_invalid" } }),
                });
              if (p === "/api/v1/auth/me") body = fixture.session;
              else if (p === "/api/v1/auth/csrf")
                body = {
                  csrf_token: "c1.1." + "a".repeat(32) + "." + "b".repeat(64),
                };
              else if (p === "/api/v1/personal-account/overview")
                body = fixture.overview;
              else if (p === "/api/v1/personal-account/runs")
                body = {
                  schema_version: "personal_account.runs/1",
                  account_id: fixture.session.account_id,
                  tenant_id: fixture.overview.context.tenant_id,
                  history_mode:
                    kind === "demo" ? "current_session_only" : "saved_history",
                  filters: { status: url.searchParams.get("status") },
                  rows:
                    url.searchParams.has("status") &&
                    url.searchParams.get("status") !== r.status
                      ? []
                      : listed.filter(x => !deleted || x.run_id !== r.run_id),
                  next_cursor: null,
                  observed_at: r.last_active_at,
                  server_now: r.last_active_at,
                };
              else if (p === "/api/v1/progress/trace")
                body = {
                  run_id: current ? r.run_id : null,
                  events: [],
                  nodes: [],
                  stages: [],
                  context_id: current ? "ctx-raw" : null,
                };
              else if (p === "/api/v1/session/current")
                body = {
                  has_active_dataset: current,
                  dataset: current
                    ? {
                        dataset_id: "d",
                        name: r.dataset_name,
                        rows: 2,
                        columns: 1,
                        size_label: "16 B",
                      }
                    : null,
                  stages: {},
                  last_active_stage: current ? "validation" : null,
                  target_column: current ? "value" : null,
                  context_id: current ? "ctx-raw" : null,
                  data_revision: 0,
                  updated_at: null,
                };
              else if (p === `/api/v1/progress/runs/${r.run_id}/workspace/restore`) {
                commands.push(p); current = true; r.status = "active";
                body = {run_id:r.run_id,status:"active",mode:"workspace",last_active_stage:"validation",context_id:"ctx-raw",data_revision:7};
              } else if (p === `/api/v1/progress/runs/${r.run_id}` && req.method() === "DELETE") {
                commands.push(p); deleted = true;
                body = {run_id:r.run_id,deleted:true,quota_refunded:false};
              }
              else if (p === `/api/v1/progress/runs/${r.run_id}/restore`) {
                commands.push(p);
                restored = true;
                current = true;
                r.status = "active";
                body = {
                  run_id: r.run_id,
                  status: "active",
                  mode: "raw",
                  last_active_stage: "validation",
                  context_id: "ctx-raw",
                  data_revision: 0,
                };
              } else if (p === `/api/v1/progress/runs/${r.run_id}/resume`) {
                commands.push(p);
                resumed = true;
                r.status = "active";
                body = { run_id: r.run_id, status: "active" };
              } else if (p === `/api/v1/progress/runs/${r.run_id}`)
                body = {
                  ...r,
                  events_total: 1,
                  events: [
                    {
                      type: "run_paused",
                      stage: "validation",
                      ts: r.last_active_at,
                    },
                  ],
                  checkpoints: [],
                  context_id: "ctx-raw",
                  data_revision: 0,
                };
              else {
                status = 404;
                body = { detail: { code: "source_unavailable" } };
              }
              await route.fulfill({
                status,
                contentType: "application/json",
                body: JSON.stringify(body),
              });
            });
            await page.goto(
              `http://127.0.0.1:${port}/account#${kind === "member" ? "multi" : kind === "demo" ? "demo" : "mono"}`,
            );
            await page
              .getByRole("table", { name: "Исследования", exact: true })
              .waitFor();
            assert.equal(commands.length, 0);
            assert(!requests.some(([m]) => m === "POST"));
            const overflow = await page
              .getByRole("region", { name: "Прокрутка списка исследований" })
              .evaluate((el) => {
                const panel = el.closest("section"),
                  box = panel.getBoundingClientRect();
                const doc = document.documentElement.scrollWidth;
                const display = panel.style.display;
                panel.style.display = "none";
                const baselineDoc = document.documentElement.scrollWidth;
                panel.style.display = display;
                return {
                  client: el.clientWidth,
                  scroll: el.scrollWidth,
                  parent: el.parentElement.clientWidth,
                  doc,
                  baselineDoc,
                  viewport: innerWidth,
                  left: box.left,
                  right: box.right,
                };
              });
            // Existing global header/closed drawers may exceed mobile viewport.
            // PA05 must fit its panel and must not add document overflow.
            assert(overflow.client <= overflow.parent + 1);
            assert(
              overflow.left >= -1 && overflow.right <= overflow.viewport + 1,
              JSON.stringify({ kind, width, overflow }),
            );
            assert(
              overflow.doc <= overflow.baselineDoc + 1,
              JSON.stringify({ kind, width, overflow }),
            );
            // One representative of each action flow per shell, with real controls/CSRF adapter.
            if (width === 320 && theme === "dark") {
              if (kind === "workspace" || kind === "delete") {
                const deleting = kind === "delete";
                const button = page.getByRole("button", {name: deleting ? "Удалить исследование" : "Продолжить исследование", exact:true}).first();
                assert(await button.isEnabled());
                assert(await page.getByRole("button",{name:"Только просмотр",exact:true}).first().isEnabled());
                await button.click();
                const dialog = page.getByRole("dialog", {name: deleting ? "Удаление исследования" : "Продолжение исследования"});
                await dialog.waitFor();
                const box = await dialog.boundingBox();
                assert(box.y >= 0 && box.y + box.height <= 1101);
                assert(await dialog.evaluate(el => el.contains(document.activeElement)));
                assert.equal(commands.length,0);
                await dialog.getByRole("button",{name:deleting ? "Подтвердить удаление" : "Подтвердить продолжение"}).click();
                if (deleting) {
                  await dialog.getByText("Исследование удалено. Список обновлён.",{exact:true}).waitFor();
                  await dialog.getByRole("button",{name:"Закрыть",exact:true}).click();
                  await page.getByText(r.run_id,{exact:true}).waitFor({state:"detached"});
                  assert.equal(commands.length,1);
                } else {
                  await page.getByRole("button",{name:"Перейти к исследованию"}).waitFor();
                  assert.deepEqual(commands,[`/api/v1/progress/runs/${r.run_id}/workspace/restore`]);
                }
              } else if (kind === "raw" || kind === "member") {
                await page
                  .getByRole("button", {
                    name: "Восстановить из исходного файла",
                    exact: true,
                  })
                  .click();
                await page
                  .getByRole("button", { name: "Подтвердить восстановление" })
                  .waitFor();
                assert.equal(commands.length, 0);
                await page
                  .getByRole("button", { name: "Подтвердить восстановление" })
                  .click();
                await page
                  .getByRole("button", { name: "Перейти к исследованию" })
                  .waitFor();
                assert(restored);
                assert.deepEqual(commands, [
                  `/api/v1/progress/runs/${r.run_id}/restore`,
                ]);
                assert(!resumed);
                assert(
                  await page
                    .getByText("Восстановлен исходный файл и история.", {
                      exact: false,
                    })
                    .count(),
                );
              } else if (kind === "current" || kind === "demo") {
                await page
                  .getByRole("button", { name: "Продолжить", exact: true })
                  .click();
                await page
                  .getByRole("button", { name: "Перейти к исследованию" })
                  .waitFor();
                assert(resumed);
                assert(!restored);
                assert.deepEqual(commands, [
                  `/api/v1/progress/runs/${r.run_id}/resume`,
                ]);
              } else {
                assert.equal(
                  await page
                    .getByRole("button", {
                      name: "Восстановить из исходного файла",
                      exact: true,
                    })
                    .count(),
                  0,
                );
                await page
                  .getByRole("button", { name: "Только просмотр", exact: true })
                  .click();
                await page
                  .getByRole("region", {
                    name: "История исследования",
                    exact: true,
                  })
                  .waitFor();
                assert.equal(commands.length, 0);
              }
              if (!["completed", "workspace", "delete"].includes(kind)) {
                // Observe the actual full-document navigation. The destination itself is not a new pipeline run.
                let destination = null;
                await page.route("**/validation", async (route) => {
                  if (route.request().isNavigationRequest()) {
                    destination = new URL(route.request().url()).pathname;
                    await route.fulfill({
                      contentType: "text/html",
                      body: "<main>PA05 destination reached</main>",
                    });
                  } else await route.continue();
                });
                const navigation = page.waitForURL("**/validation");
                await page
                  .getByRole("button", { name: "Перейти к исследованию" })
                  .click();
                await navigation;
                assert.equal(destination, "/validation");
                assert.equal(r.run_id, "RUN-00000001");
                assert.equal(commands.length, 1);
              }
            }
            await wholePage(page);
            assert.deepEqual(errors, []);
            cases.push({
              shell,
              width,
              theme,
              kind,
              commands: commands.length,
              overflow,
            });
            await context.close();
          }
    }
    const result = {
      base:
        process.env.CISSTAT_PA_BASE_SHA ||
        "178f1c3021b6ce0e7ef4ac4a1872eb43e47b106f",
      passed: true,
      cases,
      scope:
        "Real built account page and navigation/CSRF adapter with controlled first-party replies; destination document intercepted. SQL authority, raw restore and claims verified separately.",
    };
    fs.writeFileSync(evidencePath, JSON.stringify(result, null, 2) + "\n");
    console.log(JSON.stringify({ passed: true, cases: cases.length }));
  } finally {
    servers.forEach((s) => s.kill("SIGTERM"));
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});

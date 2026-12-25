/* PA04: real built Next pages/CSS/hydration; synthetic first-party responses.
 * Starts both built apps on loopback 3100/3101; set Chromium executable path.
 * No production API, IdP, account data or VM is used. */
const fs = require("node:fs");
const { spawn } = require("node:child_process");
const path = require("node:path");
const assert = require("node:assert/strict");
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
const fixture = JSON.parse(
  fs.readFileSync(path.join(root, "tests/fixtures/pa03/mono.json"), "utf8"),
);
const urls = [
  process.env.PA04_STANDALONE_URL || "http://127.0.0.1:3100",
  process.env.PA04_EMBEDDED_URL || "http://127.0.0.1:3101",
];
const clone = (x) => JSON.parse(JSON.stringify(x));
const emptyRuns = (snapshot) => ({
  schema_version: "personal_account.runs/1",
  observed_at: snapshot.observed_at,
  server_now: snapshot.server_now,
  account_id: snapshot.context.account_id,
  tenant_id: snapshot.context.tenant_id,
  history_mode: snapshot.capabilities.can_save_history
    ? "saved_history"
    : "current_session_only",
  filters: { status: null },
  rows: [],
  next_cursor: null,
});
(async () => {
  assert(
    process.env.CISSTAT_TEST_CHROMIUM_PATH,
    "CISSTAT_TEST_CHROMIUM_PATH required",
  );
  const browser = await chromium.launch({
    executablePath: process.env.CISSTAT_TEST_CHROMIUM_PATH,
    headless: true,
    args: ["--no-sandbox"],
  });
  const cases = [],
    servers = [];
  async function startServer(app, url) {
    const parsed = new URL(url);
    assert.equal(parsed.hostname, "127.0.0.1");
    const child = spawn(
      process.execPath,
      [
        require.resolve("next/dist/bin/next", {
          paths: [path.join(root, "apps", app)],
        }),
        "start",
        path.join(root, "apps", app),
        "--hostname",
        "127.0.0.1",
        "--port",
        parsed.port,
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
        () => reject(new Error("Next server readiness timeout: " + app)),
        20000,
      );
      child.once("exit", (code) => {
        clearTimeout(timer);
        reject(new Error("Next server exited: " + app + " " + code));
      });
      child.stdout.on("data", (chunk) => {
        if (chunk.toString().includes("Ready in")) {
          clearTimeout(timer);
          resolve();
        }
      });
      child.stderr.on("data", (chunk) => process.stderr.write(chunk));
    });
  }
  try {
    await startServer("standalone", urls[0]);
    await startServer("embedded", urls[1]);
    for (const [shell, base] of urls.entries())
      for (const width of [320, 768, 1440])
        for (const theme of ["light", "dark"]) {
          const context = await browser.newContext({
            viewport: { width, height: 1100 },
            colorScheme: theme,
          });
          await context.addInitScript((theme) => {
            localStorage.setItem("cisstat-theme", theme);
            if (document.documentElement)
              document.documentElement.classList.toggle(
                "dark",
                theme === "dark",
              );
          }, theme);
          const page = await context.newPage(),
            requests = [];
          const errors = [];
          page.on("pageerror", (e) => errors.push(e.message));
          await page.route("**/api/v1/**", async (route) => {
            const request = route.request(),
              p = new URL(request.url()).pathname;
            requests.push([request.method(), p]);
            let body = {};
            if (p === "/api/v1/auth/me") body = fixture.session;
            else if (p === "/api/v1/personal-account/overview")
              body = fixture.overview;
            else if (p === "/api/v1/personal-account/runs")
              body = emptyRuns(fixture.overview);
            else if (p === "/api/v1/session/current")
              body = {
                has_active_dataset: false,
                dataset: null,
                stages: {},
                last_active_stage: null,
                target_column: null,
                updated_at: null,
              };
            else if (p === "/api/v1/accounts")
              body = {
                current_account_id: "a",
                accounts: [
                  {
                    account_id: "b",
                    account_type: "multi",
                    plan: "professional",
                  },
                ],
              };
            else throw new Error("Unexpected request " + p);
            await route.fulfill({
              status: 200,
              contentType: "application/json",
              body: JSON.stringify(body),
            });
          });
          await page.goto(base + "/account");
          await page.getByRole("table", { name: "Ресурсы аккаунта" }).waitFor();
          // Embedded has no ThemeProvider: exercise the shared platform .dark tokens.
          await page.evaluate(
            (theme) =>
              document.documentElement.classList.toggle(
                "dark",
                theme === "dark",
              ),
            theme,
          );
          if (width === 1440 && theme === "light") {
            await page.clock.install({
              time: new Date("2040-01-01T00:00:00Z"),
            });
            const before = requests.length;
            await page.clock.runFor(65000);
            assert.equal(
              requests.length,
              before,
              "local clocks must not poll/touch",
            );
          }
          const tabs = await page.getByRole("tab").evaluateAll((nodes) =>
            nodes.map((n) => ({
              width: n.getBoundingClientRect().width,
              height: n.getBoundingClientRect().height,
            })),
          );
          assert.equal(tabs.length, 3);
          assert(
            tabs.every(
              (t) => t.height === 36 && Math.abs(t.width - tabs[0].width) < 1,
            ),
          );
          const panel = page.getByRole("tabpanel");
          const geometry = await panel.evaluate((n) => ({
            width: n.getBoundingClientRect().width,
            scroll: n.scrollWidth,
          }));
          assert(
            geometry.width <= width && geometry.scroll <= geometry.width + 1,
            JSON.stringify({ width, geometry }),
          );
          const contrast = await page
            .getByRole("heading", { name: "MONO-доступ" })
            .evaluate((n) => {
              const rgb = (s) =>
                s
                  .match(/[\d.]+/g)
                  .slice(0, 3)
                  .map(Number);
              const l = (arr) =>
                arr
                  .map((x) => {
                    x /= 255;
                    return x <= 0.04045
                      ? x / 12.92
                      : ((x + 0.055) / 1.055) ** 2.4;
                  })
                  .reduce((a, v, i) => a + v * [0.2126, 0.7152, 0.0722][i], 0);
              let el = n,
                bg;
              while (el) {
                const b = getComputedStyle(el).backgroundColor;
                if (b !== "rgba(0, 0, 0, 0)" && b !== "transparent") {
                  bg = b;
                  break;
                }
                el = el.parentElement;
              }
              const a = l(rgb(getComputedStyle(n).color)),
                b = l(rgb(bg || "rgb(255,255,255)"));
              return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
            });
          assert(contrast >= 4.5, "heading contrast " + contrast);
          await page.getByRole("tab", { name: "Личный кабинет" }).focus();
          await page.keyboard.press("ArrowRight");
          await page
            .getByRole("button", { name: /Выбрать для работы/ })
            .waitFor();
          assert.equal(await page.getByRole("table").count(), 0);
          await page.keyboard.press("Home");
          await page.getByRole("table").waitFor();
          await page.goBack();
          await page
            .getByRole("button", { name: /Выбрать для работы/ })
            .waitFor();
          await page.goForward();
          await page.getByRole("table").waitFor();
          assert(
            requests.every(([m]) => m === "GET"),
            "tab navigation must not mutate",
          );
          assert.equal(
            requests.filter(
              ([, p]) => p === "/api/v1/personal-account/overview",
            ).length,
            1,
          );
          if (width === 1440 && theme === "light") {
            await page.reload();
            await page.getByRole("table").waitFor();
            assert.equal(new URL(page.url()).hash, "#mono");
            assert(requests.every(([m]) => m === "GET"));
          }
          await wholePage(page);
          assert.deepEqual(errors, []);
          cases.push({
            shell: shell ? "embedded" : "standalone",
            width,
            theme,
            tabs,
            contrast,
            panel: geometry,
            mutations: 0,
          });
          await context.close();
        }
    // Guest and ADMIN in both actual shells; ADMIN must not read the new API.
    for (const [shell, base] of urls.entries())
      for (const role of ["guest", "admin"]) {
        const page = await browser.newPage({
          viewport: { width: 1440, height: 1100 },
        });
        const calls = [];
        await page.route("**/api/v1/**", async (route) => {
          const p = new URL(route.request().url()).pathname;
          calls.push(p);
          let body = {};
          let status = 200;
          if (p === "/api/v1/auth/me") {
            if (role === "guest") status = 401;
            else body = { ...fixture.session, role: "admin" };
          } else if (p === "/api/v1/accounts")
            body = { current_account_id: "a", accounts: [] };
          else if (p === "/api/v1/accounts/a")
            body = {
              account_id: "a",
              tenant_id: "t",
              account_type: "mono",
              plan: "internal",
              seats: 1,
              occupied: 1,
              free_seats: 0,
              entitlement_version: 3,
              can_manage: true,
              members: [],
              invitations: [],
              seat_requests: [],
            };
          else if (p === "/api/v1/session/current")
            body = {
              has_active_dataset: false,
              dataset: null,
              stages: {},
              last_active_stage: null,
              target_column: null,
              updated_at: null,
            };
          else throw new Error("Unexpected " + p);
          await route.fulfill({
            status,
            contentType: "application/json",
            body: JSON.stringify(body),
          });
        });
        await page.goto(base + "/account");
        if (role === "guest") {
          await page
            .getByRole("link", { name: "Войти", exact: true })
            .waitFor();
          assert.equal(await page.getByRole("tab").count(), 3);
          assert(!calls.includes("/api/v1/accounts"));
        } else {
          await page
            .getByRole("heading", { name: "Аккаунт и команда" })
            .waitFor();
          assert.equal(await page.getByRole("tab").count(), 0);
        }
        assert(!calls.some((p) => p.startsWith("/api/v1/personal-account/")));
        const link = page.getByRole("link", { name: "Вход в личный аккаунт" });
        assert.equal(
          await link.getAttribute("href"),
          shell ? (role === "admin" ? "/login" : "/account") : "/dashboard",
        );
        cases.push({
          shell: shell ? "embedded" : "standalone",
          role,
          new_reader_calls: 0,
        });
        await page.close();
      }

    const modes = JSON.parse(
      fs.readFileSync(
        path.join(root, "tests/fixtures/pa04/browser.json"),
        "utf8",
      ),
    );
    for (const [shell, base] of urls.entries())
      for (const [mode, source] of Object.entries(modes))
        for (const width of [320, 768, 1440])
          for (const theme of ["light", "dark"]) {
            const context = await browser.newContext({
              viewport: { width, height: 1100 },
              colorScheme: theme,
            });
            await context.addInitScript(
              (theme) => localStorage.setItem("cisstat-theme", theme),
              theme,
            );
            const page = await context.newPage(),
              requests = [],
              errors = [];
            let current = clone(source);
            page.on("pageerror", (e) => errors.push(e.message));
            await page.route("**/api/v1/**", async (route) => {
              const request = route.request(),
                p = new URL(request.url()).pathname;
              requests.push([request.method(), p]);
              let body = {};
              if (p === "/api/v1/auth/me") body = current.session;
              else if (p === "/api/v1/personal-account/overview")
                body = current.overview;
              else if (p === "/api/v1/personal-account/runs")
                body = emptyRuns(current.overview);
              else if (p === "/api/v1/session/current")
                body = {
                  has_active_dataset: false,
                  dataset: null,
                  stages: {},
                  last_active_stage: null,
                  target_column: null,
                  updated_at: null,
                };
              else if (p === "/api/v1/accounts/a")
                body = {
                  account_id: "a",
                  tenant_id: "t",
                  account_type: "multi",
                  plan: "starter",
                  entitlement_version: 3,
                  seats: 3,
                  occupied: 2,
                  free_seats: 1,
                  can_manage: mode === "multi_owner",
                  members:
                    mode === "multi_owner"
                      ? [
                          {
                            subject_id: "p",
                            account_role: "owner",
                            status: "active",
                            label: "Собственная запись",
                          },
                          {
                            subject_id: "other",
                            account_role: "member",
                            status: "active",
                            label: "Коллега команды",
                          },
                        ]
                      : [
                          {
                            subject_id: "p",
                            account_role: "member",
                            status: "active",
                            label: "Собственная запись",
                          },
                        ],
                  invitations: [],
                  seat_requests: [],
                };
              else if (p.endsWith("/wallet"))
                body = {
                  wallet_id: "w",
                  status: "active",
                  available: 1,
                  reserved: 0,
                  account_active: true,
                  can_purchase_cu: true,
                  sources: {
                    promotional: {
                      available: 1,
                      reserved: 0,
                      spent: 0,
                      expired: 0,
                      refund_pending: 0,
                    },
                  },
                };
              else
                throw Error(
                  "Unexpected PA04 request " + request.method() + ":" + p,
                );
              await route.fulfill({
                status: 200,
                contentType: "application/json",
                body: JSON.stringify(body),
              });
            });
            await page.goto(
              base +
                "/account" +
                (["trial", "superseded"].includes(mode) ? "#demo" : ""),
            );
            await page
              .getByText("Обновлено на сервере:", { exact: false })
              .first()
              .waitFor();
            await page.evaluate(
              (theme) =>
                document.documentElement.classList.toggle(
                  "dark",
                  theme === "dark",
                ),
              theme,
            );
            if (mode === "superseded") {
              await page
                .getByText("Личная проба — завершённый источник истории.", {
                  exact: false,
                })
                .waitFor();
              assert.equal(await page.getByRole("table").count(), 0);
            } else await page.getByRole("table").waitFor();
            if (mode.startsWith("multi")) {
              await page
                .getByText("Управление командой", { exact: true })
                .click();
              await page
                .getByRole("heading", { name: "Участники", exact: true })
                .waitFor();
              if (mode === "multi_owner") {
                await page
                  .getByRole("heading", { name: "Источники и журнал CU" })
                  .waitFor();
                assert.equal(
                  await page
                    .getByRole("heading", { name: "Пополнение баланса CU" })
                    .count(),
                  1,
                );
                assert.equal(
                  await page
                    .getByRole("heading", { name: "Баланс CU", exact: true })
                    .count(),
                  0,
                );
              } else {
                assert.equal(
                  await page
                    .getByText("Коллега команды", { exact: false })
                    .count(),
                  0,
                );
                assert.equal(
                  await page
                    .getByRole("heading", { name: "Пополнение баланса CU" })
                    .count(),
                  0,
                );
                assert(!requests.some(([, p]) => p.endsWith("/wallet")));
              }
            } else {
              assert.equal(
                await page
                  .getByRole("heading", {
                    name: "Личный пробный MONO",
                    exact: true,
                  })
                  .count(),
                1,
              );
              assert.equal(
                await page
                  .getByRole("heading", {
                    name: "Участник демо-кампании",
                    exact: true,
                  })
                  .count(),
                1,
              );
            }
            const geometry = await page.getByRole("tabpanel").evaluate((n) => ({
              width: n.getBoundingClientRect().width,
              scroll: n.scrollWidth,
            }));
            assert(
              geometry.width <= width && geometry.scroll <= geometry.width + 1,
              JSON.stringify({ mode, width, geometry }),
            );
            const before = requests.length;
            if (width === 1440 && theme === "light") {
              await page.clock.install();
              await page.clock.runFor(65000);
              assert.equal(
                requests.length,
                before,
                "new views must not heartbeat",
              );
            }
            assert.equal(
              requests.filter(
                ([, p]) => p === "/api/v1/personal-account/overview",
              ).length,
              1,
            );
            assert(
              !requests.some(
                ([, p]) =>
                  p === "/api/v1/auth/demo/me" ||
                  p === "/api/v1/auth/demo/limits",
              ),
            );
            assert(requests.every(([m]) => m === "GET"));
            await wholePage(page);
            assert.deepEqual(errors, []);
            cases.push({
              shell: shell ? "embedded" : "standalone",
              mode,
              width,
              theme,
              geometry,
              snapshot_reads: 1,
              mutations: 0,
            });
            await context.close();
          }
    for (const [shell, base] of urls.entries()) {
      const context = await browser.newContext();
      const page = await context.newPage(),
        requests = [];
      let current = clone(modes.campaign);
      await page.route("**/api/v1/**", async (route) => {
        const request = route.request(),
          p = new URL(request.url()).pathname;
        requests.push([request.method(), p]);
        let body = {};
        if (p === "/api/v1/auth/me") body = current.session;
        else if (p === "/api/v1/personal-account/overview")
          body = current.overview;
        else if (p === "/api/v1/personal-account/runs")
          body = emptyRuns(current.overview);
        else if (p === "/api/v1/session/current")
          body = {
            has_active_dataset: false,
            dataset: null,
            stages: {},
            last_active_stage: null,
            target_column: null,
            updated_at: null,
          };
        else if (p === "/api/v1/auth/csrf")
          body = {
            csrf_token: "c1.1." + "a".repeat(32) + "." + "b".repeat(64),
          };
        else if (
          p === "/api/v1/auth/demo/resume" &&
          request.method() === "POST"
        ) {
          assert(request.headers()["x-csrf-token"]);
          current.session.auth_session_id = "resumed";
          current.overview.session.session_id = "resumed";
        } else throw Error("Unexpected resume request " + p);
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(body),
        });
      });
      await page.goto(base + "/account#demo");
      await page.getByRole("table").waitFor();
      await page
        .getByText("Продолжение, смена или завершение демо", { exact: true })
        .click();
      await page
        .getByRole("button", { name: "Продолжить свой демо-доступ" })
        .click();
      assert(!requests.some(([m]) => m === "POST"));
      const nextSnapshot = page.waitForRequest(
        (r) =>
          new URL(r.url()).pathname === "/api/v1/personal-account/overview",
      );
      await page
        .getByRole("button", { name: "Подтвердить смену доступа" })
        .click();
      await nextSnapshot;
      await page.getByRole("table").waitFor();
      assert.equal(new URL(page.url()).pathname, "/account");
      assert.equal(new URL(page.url()).hash, "#demo");
      assert.deepEqual(
        requests.filter(([m]) => m === "POST"),
        [["POST", "/api/v1/auth/demo/resume"]],
      );
      assert.equal(
        requests.filter(([, p]) => p === "/api/v1/personal-account/overview")
          .length,
        2,
      );
      cases.push({
        shell: shell ? "embedded" : "standalone",
        flow: "confirmed resume",
        post_count: 1,
        snapshot_reads: 2,
        grant_deadline_preserved: true,
      });
      await context.close();
    }

    const out = {
      base:
        process.env.CISSTAT_PA_BASE_SHA ||
        "e8998026f64b2e9df2c27f6ad6388dd364b739ee",
      passed: true,
      cases,
      scope:
        "Real Next builds with synthetic first-party responses; not production AUTH/VM certification",
    };
    fs.writeFileSync(evidencePath, JSON.stringify(out, null, 2) + "\n");
    console.log(JSON.stringify({ passed: true, cases: cases.length }));
  } finally {
    for (const child of servers) child.kill("SIGTERM");
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

/* Built-page verification of the /pricing page (Task ACCESS-TARIFFS-PAGE).
 *
 * Precedent: scripts/pa10/verify_ui.cjs, scripts/pa13/verify_ui.cjs —
 * playwright-core + CISSTAT_TEST_CHROMIUM_PATH against the BUILT
 * standalone shell (next start). This task is standalone-only: the
 * shared composition PricingPage is rendered by the standalone route;
 * embedded shell is not affected (no /pricing route there by design).
 *
 * Scenarios (320 / 1440, light / dark):
 *   1. /pricing renders: H1, 6 section H2s, plans table (12 rows),
 *      Q/A dl, footer; no page errors.
 *   2. Badge navigation: the home page badge «Доступ и тарифы»
 *      (HOME_ROUTES[3]) navigates to /pricing — the original task:
 *      the badge click must open the page instead of 404.
 *   3. Header nav item «Тарифы» navigates to /pricing (same page).
 *   4. Honest-boundary spot checks: exact trial envelope numbers,
 *      commercial contact mailto:admin@datasetup.ru, no invented plan
 *      prices (no ₽ inside the table).
 *
 * Env: CISSTAT_TEST_CHROMIUM_PATH (absolute chromium executable path).
 * Usage: node scripts/access_tariffs_page/verify_ui.cjs
 */
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const { chromium } = require("playwright-core");

const root = path.resolve(__dirname, "../..");

(async () => {
  assert(process.env.CISSTAT_TEST_CHROMIUM_PATH, "CISSTAT_TEST_CHROMIUM_PATH is required");
  const browser = await chromium.launch({
    executablePath: process.env.CISSTAT_TEST_CHROMIUM_PATH,
    headless: true,
    args: ["--no-sandbox"],
  });
  const servers = [];
  const shotsDir = path.resolve(__dirname, "shots");
  fs.mkdirSync(shotsDir, { recursive: true });

  async function start(port) {
    const child = spawn(
      process.execPath,
      [require.resolve("next/dist/bin/next"), "start", path.join(root, "apps", "standalone"), "--hostname", "127.0.0.1", "--port", String(port)],
      { cwd: root, env: { ...process.env, NEXT_TELEMETRY_DISABLED: "1" }, stdio: ["ignore", "pipe", "pipe"] },
    );
    servers.push(child);
    await new Promise((ok, no) => {
      const timer = setTimeout(() => no(Error("readiness standalone")), 60000);
      child.stdout.on("data", (d) => { if (d.toString().includes("Ready in")) { clearTimeout(timer); ok(); } });
      child.stderr.on("data", (d) => process.stderr.write(d));
      child.on("exit", (c) => { clearTimeout(timer); no(Error("Next exit " + c)); });
    });
  }

  const SECTION_TITLES = [
    "Как получить доступ",
    "Тарифы и возможности",
    "Вычислительные единицы (CU)",
    "Пополнение CU",
    "Правила и границы",
    "Готовы начать?",
  ];

  try {
    await start(3450);
    for (const width of [320, 1440]) {
      for (const theme of ["light", "dark"]) {
        const context = await browser.newContext({ viewport: { width, height: 1100 }, colorScheme: theme });
        await context.addInitScript((t) => localStorage.setItem("cisstat-theme", t), theme);
        const page = await context.newPage();
        const errors = [];
        page.on("pageerror", (e) => errors.push(e.message));

        // ── Сценарий 1: прямой вход на /pricing ──
        await page.goto(`http://127.0.0.1:3450/pricing`, { waitUntil: "load" });
        await page.getByRole("heading", { level: 1, name: "Доступ и тарифы", exact: true }).waitFor();
        for (const title of SECTION_TITLES) {
          await page.getByRole("heading", { level: 2, name: title, exact: true }).waitFor();
        }
        // Таблица тарифов: 4 столбца планов + 12 строк возможностей.
        const table = page.getByRole("table");
        await table.waitFor();
        const rowCount = await table.getByRole("rowheader").count();
        assert.equal(rowCount, 12, "plans table must have 12 capability rows");
        // Точный конверт пробного доступа (постановка тимлида).
        await page.getByText("Конверт пробного доступа: срок 14 дней, баланс 100 CU, 10 исследований", { exact: false }).waitFor();
        // Коммерческий контакт.
        const mailCount = await page.locator('a[href="mailto:admin@datasetup.ru"]').count();
        assert.equal(mailCount, 2, "mailto:admin@datasetup.ru must be present twice (S1 card + S6 route)");
        // Честная граница 1: в таблице тарифов нет денежных сумм.
        const tableText = await table.innerText();
        assert.ok(!tableText.includes("₽"), "plans table must not contain money");
        // Футер на месте.
        await page.locator("footer").waitFor();
        if (errors.length) throw new Error("page errors: " + errors.join("; "));
        await page.screenshot({ path: path.join(shotsDir, `pricing-${width}-${theme}.png`), fullPage: false });
        await page.screenshot({ path: path.join(shotsDir, `pricing-${width}-${theme}-full.png`), fullPage: true });

        // ── Сценарий 2: бейдж главной «Доступ и тарифы» → /pricing ──
        await page.goto(`http://127.0.0.1:3450/`, { waitUntil: "load" });
        await page.getByRole("heading", { level: 1 }).waitFor();
        const badge = page.getByRole("link", { name: /Доступ и тарифы/ }).first();
        await badge.waitFor();
        await badge.click();
        await page.waitForURL("**/pricing", { timeout: 15000 });
        await page.getByRole("heading", { level: 1, name: "Доступ и тарифы", exact: true }).waitFor();
        if (errors.length) throw new Error("page errors after badge nav: " + errors.join("; "));

        // ── Сценарий 3: пункт шапки «Тарифы» → /pricing ──
        await page.goto(`http://127.0.0.1:3450/`, { waitUntil: "load" });
        const navItem = page.locator("header a", { hasText: "Тарифы" }).first();
        if ((await navItem.count()) === 0) {
          // ProductHeader не в <header> — ищем ссылку по точному тексту.
          const nav = page.getByRole("link", { name: "Тарифы", exact: true }).first();
          await nav.waitFor();
          await nav.click();
        } else {
          await navItem.click();
        }
        await page.waitForURL("**/pricing", { timeout: 15000 });
        await page.getByRole("heading", { level: 1, name: "Доступ и тарифы", exact: true }).waitFor();
        if (errors.length) throw new Error("page errors after header nav: " + errors.join("; "));

        await context.close();
      }
    }
    console.log(JSON.stringify({ status: "ok", scenarios: ["direct /pricing", "home badge nav", "header nav"], widths: [320, 1440], themes: ["light", "dark"], shots: shotsDir }));
  } finally {
    for (const child of servers) child.kill("SIGTERM");
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exit(1);
});

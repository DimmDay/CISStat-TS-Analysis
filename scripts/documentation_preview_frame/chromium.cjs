/* Native documentation-preview framing oracle (defect 22.12.2026).
 * Reproduces the production shape end to end: the shell page of
 * datasetup.ru/documentation embeds
 *   <iframe sandbox="" src="/api/v1/documentation/revisions/{id}/preview">
 * and the request is served by the REAL first-party proxy pipeline
 * (packages/ui/server/firstPartyProxy.ts compiled from source, not a
 * reimplementation). Chrome must render the preview; the pre-fix code
 * refuses the frame with net::ERR_BLOCKED_BY_RESPONSE (CSP
 * `frame-ancestors 'none'` on every proxied response).
 *
 * Modes:
 *   --expect-blocked  pre-fix reproduction: the preview frame load MUST
 *                     fail with net::ERR_BLOCKED_BY_RESPONSE (RED evidence)
 *   --expect-allowed  post-fix: the frame loads, the document text is
 *                     visible and the static inline CSS applies
 *                     (style-src 'unsafe-inline'), any other result is FAIL
 *
 * Honest boundaries: transport is http loopback, test-only; CSP/framing
 * mechanics are origin-scheme independent (the CSP is built identically on
 * the success path regardless of NODE_ENV). Missing Chromium is a FAIL --
 * no substitution, no skip. This is a host-level oracle, not a
 * VM/production acceptance act. */
const assert = require("node:assert/strict"),
  fs = require("node:fs"),
  http = require("node:http"),
  os = require("node:os"),
  path = require("node:path");
const root = path.resolve(__dirname, "../.."),
  { chromium } = require(root + "/node_modules/playwright-core"),
  ts = require(root + "/node_modules/typescript");

// Minimal realistic preview HTML -- same construction as the server render
// (apps/api/document_renditions.py render_snapshot_html): static inline CSS,
// escaped text, NO scripts/images/frames.
const PREVIEW_HTML =
  '<!doctype html><html lang="ru"><head><meta charset="utf-8">' +
  "<title>Документ исследования</title>" +
  "<style>body{margin:0;padding:16px;font:14px/1.5 sans-serif;color:#111827}" +
  "h1{color:#1D4ED8;font-size:20px}.meta{color:#6B7280}</style></head>" +
  "<body><h1>Документ исследования</h1>" +
  '<p class="meta">Версия: предпросмотр (нативная проверка фрейма).</p>' +
  "<main><section><h2>Секция А</h2>" +
  "<p>Содержимое предпросмотра документа: текст секции.</p>" +
  "</section></main></body></html>";

async function main() {
  const mode = process.argv[2];
  assert.ok(
    mode === "--expect-blocked" || mode === "--expect-allowed",
    "usage: chromium.cjs --expect-blocked|--expect-allowed",
  );
  // 1) Compile the REAL production proxy source; the generated route map is
  //    copied next to it so the runtime require resolves identically.
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "preview-proxy-"));
  const src = fs.readFileSync(
    root + "/packages/ui/server/firstPartyProxy.ts",
    "utf8",
  );
  fs.writeFileSync(
    path.join(dir, "firstPartyProxy.js"),
    ts.transpileModule(src, {
      compilerOptions: {
        module: ts.ModuleKind.CommonJS,
        target: ts.ScriptTarget.ES2020,
        esModuleInterop: true,
      },
    }).outputText,
  );
  fs.copyFileSync(
    root + "/packages/ui/server/proxy-routes.generated.json",
    path.join(dir, "proxy-routes.generated.json"),
  );
  const { proxyRequest } = require(path.join(dir, "firstPartyProxy.js"));

  // 2) Upstream stub: the API behavior needed by the oracle (§17 preview
  //    HTML; JSON route for a strict-CSP contrast probe).
  const upstream = http.createServer((req, res) => {
    const url = new URL(req.url, "http://upstream");
    if (
      req.method === "GET" &&
      url.pathname.startsWith("/v1/documentation/revisions/") &&
      url.pathname.endsWith("/preview")
    ) {
      res.writeHead(200, { "content-type": "text/html; charset=utf-8" });
      res.end(PREVIEW_HTML);
      return;
    }
    res.writeHead(404, { "content-type": "application/json" });
    res.end('{"detail":{"code":"not_found"}}');
  });
  await new Promise((done) => upstream.listen(0, "127.0.0.1", done));
  const apiUrl = "http://127.0.0.1:" + upstream.address().port;

  // 3) Proxy server: every request goes through the REAL proxyRequest.
  //    Dev-loopback branch allows the http upstream hop (NODE_ENV unset);
  //    the public origin is the production https string exactly as on VM.
  const config = { origin: "https://datasetup.ru", apiUrl };
  const shell = http.createServer(async (req, res) => {
    const url = new URL(req.url, "http://shell");
    if (req.method === "GET" && url.pathname === "/") {
      // Production shape of the documentation page preview panel:
      // sandboxed same-origin iframe (DocumentPreview, sandbox="").
      res.writeHead(200, { "content-type": "text/html; charset=utf-8" });
      res.end(
        '<!doctype html><html lang="ru"><head><meta charset="utf-8">' +
          "<title>Документы исследования</title></head><body>" +
          "<h1>Документы</h1>" +
          '<iframe id="preview" sandbox="" ' +
          'title="Предпросмотр документа (версия rev-1)" ' +
          'src="/api/v1/documentation/revisions/rev-1/preview" ' +
          'style="width:640px;height:420px"></iframe></body></html>',
      );
      return;
    }
    const headers = {};
    for (const [name, value] of Object.entries(req.headers))
      if (!["host", "connection", "content-length"].includes(name))
        headers[name] = Array.isArray(value) ? value.join(", ") : value;
    let response;
    try {
      response = await proxyRequest(
        new Request("https://datasetup.ru" + req.url, {
          method: req.method,
          headers,
        }),
        config,
        fetch,
      );
    } catch (error) {
      res.writeHead(500, { "content-type": "text/plain" });
      res.end("oracle proxy crash: " + String(error));
      return;
    }
    const buffer = Buffer.from(await response.arrayBuffer());
    const out = {};
    response.headers.forEach((value, name) => {
      if (name === "set-cookie") return;
      out[name] = out[name] ? out[name] + ", " + value : value;
    });
    res.writeHead(response.status, out);
    res.end(buffer);
  });
  await new Promise((done) => shell.listen(0, "127.0.0.1", done));
  const shellUrl =
    "http://127.0.0.1:" + shell.address().port + "/";

  // 4) Real Chromium: load the shell page, watch the frame network.
  const executablePath =
    process.env.CISSTAT_TEST_CHROMIUM_PATH ||
    path.join(
      process.env.HOME ?? "",
      ".cache/ms-playwright/chromium-1200/chrome-linux64/chrome",
    );
  assert.ok(
    fs.existsSync(executablePath),
    "installed Chromium required; missing is FAIL (no substitution/skip)",
  );
  const browser = await chromium.launch({
    executablePath,
    chromiumSandbox: false,
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });
  const report = {
    passed: false,
    mode,
    browser: null,
    scope:
      "host framing/CSP oracle over the real proxy pipeline; not a VM/production acceptance act",
    request_failed_error: null,
    preview_response_status: null,
    preview_csp: null,
    frame_text_seen: false,
    styled_color: null,
  };
  try {
    const context = await browser.newContext({ locale: "ru-RU" });
    const page = await context.newPage();
    const failed = [],
      responses = [];
    page.on("requestfailed", (request) =>
      failed.push({
        url: request.url(),
        errorText: request.failure() && request.failure().errorText,
      }),
    );
    page.on("response", (response) =>
      responses.push({ url: response.url(), status: response.status() }),
    );
    await page.goto(shellUrl, { waitUntil: "networkidle" });
    const blocked = failed.find((entry) =>
      (entry.errorText ?? "").includes("ERR_BLOCKED_BY_RESPONSE"),
    );
    const preview = responses.find((entry) =>
      entry.url.includes("/api/v1/documentation/revisions/rev-1/preview"),
    );
    report.request_failed_error = blocked ? blocked.errorText : null;
    report.preview_response_status = preview ? preview.status : null;
    // Frame content/style probes (playwright reaches sandboxed frames via CDP).
    const frame = page
      .frames()
      .find((entry) => entry.url().includes("/revisions/rev-1/preview"));
    if (frame) {
      try {
        const text = await frame.evaluate(() => document.body.innerText);
        report.frame_text_seen = text.includes(
          "Содержимое предпросмотра документа",
        );
        report.styled_color = await frame.evaluate(
          () => getComputedStyle(document.querySelector("h1")).color,
        );
      } catch {
        report.frame_text_seen = false;
      }
    }
    report.browser = browser.version();
    // Strict CSP contrast probe: a JSON route response must keep
    // frame-ancestors 'none' in BOTH modes.
    const cspProbe = await proxyRequest(
      new Request("https://datasetup.ru/api/v1/auth/me", {
        headers: { "sec-fetch-site": "same-origin" },
      }),
      config,
      fetch,
    );
    const strictCsp = cspProbe.headers.get("content-security-policy") ?? "";
    assert.ok(
      strictCsp.includes("frame-ancestors 'none'"),
      "JSON route must keep the strict no-framing CSP in both modes",
    );
    const previewResponse = preview
      ? await proxyRequest(
          new Request(
            "https://datasetup.ru/api/v1/documentation/revisions/rev-1/preview",
            { headers: { "sec-fetch-site": "same-origin" } },
          ),
          config,
          fetch,
        )
      : null;
    report.preview_csp = previewResponse
      ? previewResponse.headers.get("content-security-policy")
      : null;
    if (mode === "--expect-blocked") {
      // Pre-fix reproduction: the frame load is refused by the browser.
      assert.ok(
        blocked,
        "expected net::ERR_BLOCKED_BY_RESPONSE on the preview frame; got none -- defect NOT reproduced on this code",
      );
      assert.equal(
        report.frame_text_seen,
        false,
        "blocked frame must not show the document text",
      );
      report.defect_reproduced = true;
    } else {
      assert.ok(
        !blocked,
        "post-fix: the preview frame must not be refused (got " +
          String(report.request_failed_error) +
          ")",
      );
      assert.equal(
        report.preview_response_status,
        200,
        "post-fix: preview response must be HTTP 200",
      );
      assert.ok(
        report.frame_text_seen,
        "post-fix: the document text must be visible inside the frame",
      );
      assert.ok(
        report.styled_color === "rgb(29, 78, 216)",
        "post-fix: static inline CSS must apply (style-src 'unsafe-inline'); got " +
          String(report.styled_color),
      );
      assert.ok(
        (report.preview_csp ?? "").includes("frame-ancestors 'self'") &&
          (report.preview_csp ?? "").includes("sandbox") &&
          (report.preview_csp ?? "").includes("default-src 'none'"),
        "post-fix: preview CSP must allow same-origin framing only and keep sandbox",
      );
      report.defect_fixed = true;
    }
    report.passed = true;
  } finally {
    await browser.close();
    shell.close();
    upstream.close();
    fs.rmSync(dir, { recursive: true, force: true });
  }
  console.log(JSON.stringify(report, null, 2));
}

main().catch((error) => {
  console.error(String(error));
  process.exit(1);
});

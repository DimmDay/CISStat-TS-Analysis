import { buildPrintHtml } from "../../apps/print-renderer/src/rendererCore";
import { renderCompletion } from "../../apps/print-renderer/src/renderCompletion";
import { createHash } from "node:crypto";
import payload from "../../tests/fixtures/pgv_png_ssr/upload.chart.series.json";
test("frozen SVG uses its existing intrinsic geometry instead of an invented 900px spacer", () => {
  const document = new DOMParser().parseFromString(
    buildPrintHtml(payload as any, 1, 1),
    "text/html",
  );
  const section = document.querySelector(
    '[data-testid="print-chart-section"]',
  )!;
  const box = section.querySelector("svg")!.parentElement!
    .parentElement! as HTMLElement;
  expect(box.style.height).toBe("auto");
  expect(section.querySelector("svg")!.getAttribute("width")).toBe("600");
  expect(section.querySelector("svg")!.getAttribute("height")).toBe("300");
  expect(section.querySelector("path")!.getAttribute("d")).toBe(
    "M0 200 L600 0",
  );
  expect(document.querySelector('[data-testid="print-header"]')).not.toBeNull();
  expect(document.querySelector('[data-testid="print-footer"]')).not.toBeNull();
});
test("an explicit requested fixed section size remains authoritative", () => {
  const input = JSON.parse(JSON.stringify(payload));
  input.sections[0].height_px = 3100;
  expect(buildPrintHtml(input, 1, 1)).toContain("height:3100px");
});
test("remote completion binds raw UTF8 request bytes and exact request identity", () => {
  const raw = Buffer.from('{"request_id":"one","label":"Ряд"}');
  expect(renderCompletion("one", raw, "render_content_overflow")).toEqual({
    schema_version: "pgv.render_completion/1",
    request_id: "one",
    payload_sha256: createHash("sha256").update(raw).digest("hex"),
    stopped: true,
    outcome: "rejected",
    code: "render_content_overflow",
  });
  expect(
    renderCompletion("two", Buffer.from("{}"), "render_content_overflow")
      .payload_sha256,
  ).not.toEqual(
    renderCompletion("one", raw, "render_content_overflow").payload_sha256,
  );
});

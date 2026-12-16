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
  const box = section.querySelector("svg svg")!.parentElement!
    .parentElement! as HTMLElement;
  expect(box.tagName.toLowerCase()).toBe("svg");
  expect(Number(box.getAttribute("height"))).toBeGreaterThan(300);
  expect(section.querySelector("svg svg")!.getAttribute("width")).toBe("600");
  expect(section.querySelector("svg svg")!.getAttribute("height")).toBe("300");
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

test("responsive Recharts viewport stays at frozen926x354 and its XML is unchanged", () => {
  const input = JSON.parse(JSON.stringify(payload));
  const xml = '<svg xmlns="http://www.w3.org/2000/svg" class="recharts-surface" width="926" height="354" viewBox="0 0 926 354" style="width:100%;height:100%"><path d="M20 320 L900 20" stroke="var(--chart-blue)" fill="none"/></svg>';
  input.sections[0].svg_xml = xml;
  const before = JSON.stringify(input);
  const html = buildPrintHtml(input, 1, 1);
  const doc = new DOMParser().parseFromString(html, "text/html");
  const svg = doc.querySelector('svg svg')!;
  const viewport = svg.parentElement!.parentElement! as unknown as SVGElement;
  expect(viewport.getAttribute('viewBox')).toBe('0 0 926 354');
  expect(viewport.style.getPropertyValue('--chart-blue')).toBe('#2563EB');
  expect(svg.getAttribute('style')).toBe('width:100%;height:100%');
  expect(svg.getAttribute('viewBox')).toBe('0 0 926 354');
  expect(svg.querySelector('path')!.getAttribute('d')).toBe('M20 320 L900 20');
  expect(html).toContain(xml);
  expect(JSON.stringify(input)).toBe(before);
});


test("viewport reads only numeric root dimensions and never guesses from descendants", () => {
  const { frozenSvgViewport } = require("../../apps/print-renderer/src/frozenSvgViewport");
  expect(frozenSvgViewport('<svg width="926" height="354"/>')).toEqual({width:926,height:354});
  expect(frozenSvgViewport("<svg height='354px' width='926.5px'/>" )).toEqual({width:926.5,height:354});
  expect(frozenSvgViewport('<svg data-note="quoted > text" width="926" height="354"/>')).toEqual({width:926,height:354});
  for (const xml of ['<svg viewBox="0 0 926 354"/>','<svg><rect width="926" height="354"/></svg>', '<svg width="100%" height="354"/>','<svg width="926" height="0"/>','<svg width="-926" height="354"/>','<svg width="Infinity" height="354"/>','<svg width="1e999" height="354"/>', '<svg width="926mm" height="354"/>']) expect(frozenSvgViewport(xml)).toBeNull();
});

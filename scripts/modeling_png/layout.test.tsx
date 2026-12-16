import {buildPrintHtml, validateRenderPayload} from '../../apps/print-renderer/src/rendererCore';
import payload from '../../tests/fixtures/modeling_png/oof.json';
import legacy from '../../tests/fixtures/pgv_png_ssr/upload.chart.series.json';

// Real synthetic HTTP -> frozen result -> worker payload, science_sheet/1.
test.each(['figure-landscape','a4-portrait','a4-landscape'])('OOF fills %s print width without rewriting frozen geometry', profile=>{
 const p=JSON.parse(JSON.stringify(payload));p.snapshot.print.profile_id=profile;
 const svg='<svg width="926" height="354" viewBox="0 0 926 354" style="width:100%;height:100%"><path d="M20 320 L900 20"/></svg>';
 p.sections[0].svg_xml=svg;const before=JSON.stringify(p);
 expect(validateRenderPayload(p).violations).toEqual([]);
 const doc=new DOMParser().parseFromString(buildPrintHtml(p,1,1),'text/html');
 const frame=doc.querySelector('[data-testid="frozen-svg-print-width"]')!;
 expect(frame).not.toBeNull();
 const printedWidth=Number(frame.getAttribute('width'));
 expect(printedWidth).toBeGreaterThan(1900);
 expect(Number(frame.getAttribute('height'))).toBeCloseTo(354*printedWidth/926);
 expect(frame.getAttribute('viewBox')).toBe('0 0 926 354');
 expect(frame.querySelector('svg')?.getAttribute('width')).toBe('926');
 expect(frame.querySelector('path')?.getAttribute('d')).toBe('M20 320 L900 20');
 expect(JSON.stringify(p)).toBe(before);
});

test.each(['pgv.render_payload/1','pgv.render_payload/2'])('historical %s without science layout keeps its frozen physical size', version=>{
 const p=JSON.parse(JSON.stringify(legacy));p.schema_version=version;
 if(version.endsWith('/2')){
  // Historical shared presenter, before science_sheet/1 was introduced.
  p.snapshot.print.presenter_version='pgv.print_presenter/2';
  p.snapshot.platform_notice=payload.snapshot.platform_notice;
  p.sections[0].spec=JSON.parse(JSON.stringify(p.snapshot.display.sections[0]));
  delete p.sections[0].spec.screen_svg;delete p.sections[0].spec.screen_svg_sha256;
 }
 const before=JSON.stringify(p);
 expect(validateRenderPayload(p).violations).toEqual([]);
 const doc=new DOMParser().parseFromString(buildPrintHtml(p,1,1),'text/html');
 expect(doc.querySelector('[data-testid="frozen-svg-print-width"]')).toBeNull();
 const svg=doc.querySelector('svg')!;const viewport=svg.parentElement as HTMLElement;
 expect(viewport.style.width).toBe('600px');expect(viewport.style.height).toBe('300px');
 expect(svg.getAttribute('width')).toBe('600');expect(svg.getAttribute('height')).toBe('300');
 expect(svg.querySelector('path')?.getAttribute('d')).toBe('M0 200 L600 0');
 expect(JSON.stringify(p)).toBe(before);
});

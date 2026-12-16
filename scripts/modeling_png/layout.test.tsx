import {buildPrintHtml} from '../../apps/print-renderer/src/rendererCore';
import payload from '../../tests/fixtures/pgv_png_ssr/upload.chart.series.json';

test('OOF screen geometry fills print width without rewriting the frozen SVG',()=>{
 const p=JSON.parse(JSON.stringify(payload));
 const svg='<svg width="926" height="354" viewBox="0 0 926 354" style="width:100%;height:100%"><path d="M20 320 L900 20"/></svg>';
 p.sections[0].svg_xml=svg;const before=JSON.stringify(p);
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

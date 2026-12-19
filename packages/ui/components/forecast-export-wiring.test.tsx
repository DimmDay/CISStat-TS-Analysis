import React from 'react';
import {render,screen,fireEvent,waitFor} from '@testing-library/react';
import {readFileSync} from 'node:fs';
import {ForecastExportMenu} from './ForecastExportMenu';
import {requestVisualExport,resolveCurrentRunForExport} from '../lib/visualExports';
import {recordClientExport} from '../lib/forecasting';
jest.mock('../lib/visualExports',()=>({requestVisualExport:jest.fn(),resolveCurrentRunForExport:jest.fn(),visualExportErrorText:jest.fn()}));
jest.mock('../lib/forecasting',()=>({exportUrl:(id:string,format:string)=>id+'.'+format,recordClientExport:jest.fn()}));
jest.mock('../lib/serializeChartSvg',()=>({serializeChartSvgSafe:()=>'<svg/>'}));
const identity={result_ref:'selected-history',context_id:'shown-context',data_revision:7,digest:null};
test('forecast menu exports the displayed historical response with a standard chosen print profile and keeps audit',async()=>{
 (resolveCurrentRunForExport as jest.Mock).mockResolvedValue({ok:true,data:{run_id:'run',context_id:'later-context'}});
 (requestVisualExport as jest.Mock).mockResolvedValue({ok:true,data:{job:{job_id:'job'}}});
 render(<ForecastExportMenu forecastId="forecast" chartContainerId="own-chart" sourceIdentity={identity}/>);
 fireEvent.change(screen.getByLabelText('Формат печати'),{target:{value:'a4-landscape'}});
 fireEvent.click(screen.getByTestId('export-png'));
 await waitFor(()=>expect(requestVisualExport).toHaveBeenCalledWith(expect.objectContaining({resultRef:'selected-history',expectedContextId:'shown-context',expectedDataRevision:7,profileId:'a4-landscape',screenSvg:'<svg/>'})));
 expect(recordClientExport).toHaveBeenCalledWith('forecast','png');
 expect(screen.getByTestId('export-csv').getAttribute('href')).toBe('forecast.csv');
 expect(screen.getByTestId('export-json').getAttribute('href')).toBe('forecast.json');
});
test('forecast menu cannot silently export latest when displayed identity is missing',()=>{
 render(<ForecastExportMenu forecastId="forecast" chartContainerId="own-chart"/>);
 expect((screen.getByTestId('export-png') as HTMLButtonElement).disabled).toBe(true);
});
test('all seven Forecasting scientific controls bind and gate their displayed response',()=>{
 const paths=['TsAnalysisForecasting.tsx','ForecastAccuracyPanel.tsx','MonitoringComparisonPanel.tsx'];
 const buttons=paths.flatMap(p=>readFileSync('packages/ui/components/'+p,'utf8').match(/<VisualExportButton[\s\S]*?\/>/g)||[]).filter(s=>s.includes('viewId="forecasting.'));
 expect(buttons).toHaveLength(7);
 for(const source of buttons){expect(source).toContain('sourceIdentity=');expect(source).toContain('disabled={!');}
});

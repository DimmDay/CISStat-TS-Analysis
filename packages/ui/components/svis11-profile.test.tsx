import {fireEvent,render,screen,waitFor,within} from '@testing-library/react';
import {VisualExportButton} from './VisualExportButton';
import {ForecastExportMenu} from './ForecastExportMenu';
import {PrintProfileSelect} from './PrintProfileSelect';
const mockExport=jest.fn();
jest.mock('../lib/visualExports',()=>({requestVisualExport:(...a:unknown[])=>mockExport(...a),resolveCurrentRunForExport:async()=>({ok:true,data:{run_id:'RUN-SVIS11',context_id:'ctx'}}),visualExportErrorText:()=>''}));
beforeEach(()=>mockExport.mockReset());
test('V01 freezes the explicit selected profile; portrait default and alternative re-export',async()=>{
 mockExport.mockResolvedValue({ok:true,data:{job:{job_id:'j'}}});
 render(<VisualExportButton viewId="upload.overview.tech_table" />);
 const select=screen.getByLabelText('Формат печати');expect(select).toHaveValue('a4-portrait');
 fireEvent.change(select,{target:{value:'a4-landscape'}});
 fireEvent.click(screen.getByTestId('visual-export-upload.overview.tech_table'));
 await waitFor(()=>expect(mockExport).toHaveBeenCalledWith(expect.objectContaining({profileId:'a4-landscape'})));
 await screen.findByRole('status');
 fireEvent.change(select,{target:{value:'a4-portrait'}});
 fireEvent.click(screen.getByTestId('visual-export-upload.overview.tech_table'));
 await waitFor(()=>expect(mockExport).toHaveBeenLastCalledWith(expect.objectContaining({profileId:'a4-portrait'})));
});

const expectedProfiles=['a4-portrait','a4-landscape'];
function expectA4Only(select:HTMLElement){
 expect(within(select).getAllByRole('option').map(option=>(option as HTMLOptionElement).value)).toEqual(expectedProfiles);
 expect(within(select).queryByRole('option',{name:'Рисунок (альбомная)'})).not.toBeInTheDocument();
}
function expectPrintRow(select:HTMLElement,button:HTMLElement){
 const label=select.closest('label')!;
 expect(label.parentElement).toBe(button.parentElement);
 expect(label.nextElementSibling).toBe(button);
}
test('shared profile selector exposes exactly the two A4 choices',()=>{
 const onChange=jest.fn();
 const {rerender}=render(<PrintProfileSelect value="a4-portrait" onChange={onChange}/>);
 const select=screen.getByRole('combobox',{name:'Формат печати'});
 expectA4Only(select);
 fireEvent.change(select,{target:{value:'a4-landscape'}});
 expect(onChange).toHaveBeenLastCalledWith('a4-landscape');
 rerender(<PrintProfileSelect value="a4-landscape" onChange={onChange} disabled/>);
 expect(select).toHaveValue('a4-landscape');expect(select).toBeDisabled();
});
test.each([
 ['upload.overview.tech_table',false,false],
 ['validation.ranges.overview',true,true],
 ['preprocessing.missing.overview',true,false],
 ['eda.summary.overview',false,false],
 ['modeling.backtest.comparison',false,false],
 ['forecasting.forecast.table',false,false],
] as const)('one print action row for %s (compact=%s, disabled=%s)',(viewId,compact,disabled)=>{
 render(<VisualExportButton viewId={viewId} compact={compact} disabled={disabled}/>);
 const select=screen.getByRole('combobox',{name:'Формат печати'});
 const button=screen.getByTestId(`visual-export-${viewId}`);
 expectA4Only(select);expectPrintRow(select,button);
 if(disabled){expect(select).toBeDisabled();expect(button).toBeDisabled();}
});
test('modeling content switch keeps PDF controls and data action independent',()=>{
 render(<VisualExportButton viewId="modeling.backtest.comparison"/>);
 const contents=screen.getByRole('combobox',{name:'Содержимое экспорта'});
 fireEvent.change(contents,{target:{value:'pdf'}});
 const select=screen.getByRole('combobox',{name:'Формат печати'});
 expectA4Only(select);expectPrintRow(select,screen.getByRole('button',{name:/Скачать PDF/}));
 fireEvent.change(contents,{target:{value:'data'}});
 expect(screen.queryByRole('combobox',{name:'Формат печати'})).not.toBeInTheDocument();
 expect(screen.getByRole('button',{name:'Скачать CSV/JSON'})).toBeEnabled();
 fireEvent.change(contents,{target:{value:'png'}});
 expectA4Only(screen.getByRole('combobox',{name:'Формат печати'}));
});
test('forecast uses the same A4 row and preserves CSV/JSON links',()=>{
 render(<ForecastExportMenu forecastId="forecast-1" chartContainerId="chart"/>);
 const select=screen.getByRole('combobox',{name:'Формат печати'});
 const button=screen.getByTestId('export-png');
 expectA4Only(select);expectPrintRow(select,button);
 expect(button).toHaveTextContent('Скачать PNG');
 expect(button).toBeDisabled();
 expect(screen.getByTestId('export-csv')).toHaveAttribute('href',expect.stringContaining('/export.csv'));
 expect(screen.getByTestId('export-json')).toHaveAttribute('href',expect.stringContaining('/export.json'));
});

import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {VisualExportButton} from './VisualExportButton';
import {apiFetch} from '../lib/browserTransport';
jest.mock('../lib/browserTransport',()=>({apiFetch:jest.fn()}));
test('one modeling action downloads frozen data without SVG capture or a PNG job',async()=>{
 const svg=jest.fn(()=>null);const click=jest.spyOn(HTMLAnchorElement.prototype,'click').mockImplementation(()=>{});
 URL.createObjectURL=jest.fn(()=> 'blob:test');URL.revokeObjectURL=jest.fn();
 (apiFetch as jest.Mock).mockImplementation(async(url:string,init:any)=>url.includes('/trace')?{ok:true,status:200,json:async()=>({run_id:'run'})}:{ok:true,status:200,headers:{get:()=> 'application/zip'},blob:async()=>new Blob(['zip'])});
 render(<VisualExportButton viewId="modeling.backtest.oof" selection={{model:'m'}} sourceIdentity={{result_ref:'shown',context_id:'ctx',data_revision:7,digest:null}} getScreenSvg={svg}/>);
 fireEvent.change(screen.getByLabelText('Содержимое экспорта'),{target:{value:'data'}});
 fireEvent.click(screen.getByRole('button',{name:'Скачать CSV/JSON'}));
 await waitFor(()=>expect(click).toHaveBeenCalled());expect(svg).not.toHaveBeenCalled();
 const [,init]=(apiFetch as jest.Mock).mock.calls.find(([u])=>u.includes('/visuals'));
 expect(JSON.parse(init.body)).toMatchObject({format:'data',result_ref:'shown',expected_context_id:'ctx',expected_data_revision:7,selection:{model:'m'}});
 expect(JSON.parse(init.body).screen_svg).toBeUndefined();expect(screen.queryByText('PNG в очереди')).toBeNull();
 click.mockRestore();
});
test('data controls do not appear for other modules',()=>{
 render(<VisualExportButton viewId="upload.chart.series"/>);
 expect(screen.queryByLabelText('Содержимое экспорта')).toBeNull();
});

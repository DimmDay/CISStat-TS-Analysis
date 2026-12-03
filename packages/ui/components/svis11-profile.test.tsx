import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {VisualExportButton} from './VisualExportButton';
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
 fireEvent.change(select,{target:{value:'figure-landscape'}});
 fireEvent.click(screen.getByTestId('visual-export-upload.overview.tech_table'));
 await waitFor(()=>expect(mockExport).toHaveBeenLastCalledWith(expect.objectContaining({profileId:'figure-landscape'})));
});

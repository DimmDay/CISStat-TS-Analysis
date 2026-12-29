import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { AdminOperationList } from './AdminOperationList';
import { resourcesRequest, ResourceFailure, type ResourceView } from '../lib/adminResources';
jest.mock('../lib/adminResources',()=>({...jest.requireActual('../lib/adminResources'),resourcesRequest:jest.fn()}));
const request=resourcesRequest as jest.Mock;
const job={worker_id:'worker-1',external_id:'document-1',kind:'render',state:'uncertain',fence:3,run_id:'RUN-1',error_code:null,can_delete:true};
const view={account:{account_id:'account-1'},jobs:[job],operation_deletion_ready:true,deleted_operations:[],jobs_total:1} as unknown as ResourceView;
beforeEach(()=>request.mockReset());
function open(){fireEvent.click(screen.getByRole('button',{name:'Удалить операцию'}));fireEvent.change(screen.getByLabelText('Основание удаления операции'),{target:{value:'Больше не нужна'}});}
it('requires confirmation, keeps receipt visible when refresh fails, sends DELETE once',async()=>{
 request.mockResolvedValue({deleted:true,hold_retained:true});const refresh=jest.fn().mockRejectedValue(new Error('offline'));
 render(<AdminOperationList view={view} refresh={refresh}/>);open();
 const confirm=screen.getByRole('button',{name:'Подтвердить удаление операции'});fireEvent.click(confirm);fireEvent.click(confirm);
 await screen.findByText(/Операция удалена из рабочего контура/);
 expect(request).toHaveBeenCalledTimes(1);expect(request.mock.calls[0][2]).toBe('DELETE');
 expect(screen.getByRole('dialog')).toBeInTheDocument();expect(screen.getByRole('alert')).toHaveTextContent('список не обновился');
 expect(screen.queryByRole('button',{name:'Подтвердить удаление операции'})).not.toBeInTheDocument();
});
it('shows 409 inside the open dialog',async()=>{
 request.mockRejectedValue(new ResourceFailure('operation_changed','Операция изменилась.',409));render(<AdminOperationList view={view} refresh={jest.fn()}/>);open();
 fireEvent.click(screen.getByRole('button',{name:'Подтвердить удаление операции'}));await screen.findByRole('alert');expect(screen.getByRole('dialog')).toHaveTextContent('Операция изменилась.');
});
it('reconciles an unknown outcome with GET and never repeats DELETE automatically',async()=>{
 request.mockRejectedValueOnce(new ResourceFailure('network','network')).mockResolvedValueOnce({deleted:true,hold_retained:true});
 render(<AdminOperationList view={view} refresh={jest.fn()}/>);open();fireEvent.click(screen.getByRole('button',{name:'Подтвердить удаление операции'}));
 fireEvent.click(await screen.findByRole('button',{name:'Проверить результат удаления'}));
 await screen.findByText(/Операция удалена из рабочего контура/);expect(request).toHaveBeenCalledTimes(2);expect(request.mock.calls[1][1]).toBeUndefined();
});
it('does not present durable delivery as a deletable computation',()=>{
 render(<AdminOperationList view={{...view,jobs:[{...job,kind:'delivery',can_delete:false}]}} refresh={jest.fn()}/>);
 expect(screen.queryByRole('button',{name:'Удалить операцию'})).not.toBeInTheDocument();expect(screen.getByText(/Служебная доставка/)).toBeInTheDocument();
});
it('keeps the run filter and shows a read failure outside a dialog',async()=>{
 window.history.replaceState(null,'','/?run_id=RUN-1');
 const refresh=jest.fn().mockRejectedValue(new Error('offline'));
 render(<AdminOperationList view={view} refresh={refresh}/>);
 fireEvent.click(await screen.findByRole('button',{name:'Показать все операции'}));
 expect(await screen.findByRole('alert')).toHaveTextContent('Фильтр сохранён');expect(window.location.search).toBe('?run_id=RUN-1');
 window.history.replaceState(null,'','/');
});
it('shows a definite schema refusal instead of hiding the migration message',async()=>{
 request.mockRejectedValue(new ResourceFailure('operation_schema_not_ready','Требуется миграция 0042.',503));
 render(<AdminOperationList view={view} refresh={jest.fn()}/>);open();fireEvent.click(screen.getByRole('button',{name:'Подтвердить удаление операции'}));
 expect(await screen.findByRole('alert')).toHaveTextContent('Требуется миграция 0042');
 expect(screen.queryByRole('button',{name:'Проверить результат удаления'})).not.toBeInTheDocument();
});

it('does not restore an old URL after the operations section unmounts',async()=>{
 window.history.replaceState(null,'','/?run_id=RUN-1');
 let reject!: (e:Error)=>void;
 const refresh=jest.fn(()=>new Promise((_,no)=>{reject=no;}));
 const rendered=render(<AdminOperationList view={view} refresh={refresh}/>);
 fireEvent.click(await screen.findByRole('button',{name:'Показать все операции'}));
 rendered.unmount();window.history.replaceState(null,'','/another-page');
 await act(async()=>{reject(new Error('offline'));});
 expect(window.location.pathname).toBe('/another-page');window.history.replaceState(null,'','/');
});

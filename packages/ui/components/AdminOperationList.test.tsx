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
 expect(screen.queryByRole('button',{name:'Удалить операцию'})).not.toBeInTheDocument();expect(screen.getByText(/Служебная доставка.*управляется автоматически/)).toBeInTheDocument();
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
it('identifies an operation by purpose, dataset and creation time even before migration',async()=>{
 const described={...view,operation_deletion_ready:false,operation_schema:{ready:false,code:'migration_not_applied',contract:'admin.operation-removal/1'},jobs:[{...job,can_delete:false,created_at:'2026-12-30T09:00:00Z',deadline:'2026-12-30T09:15:00Z',lease_until:null,retained_slots:1,research:{run_id:'RUN-1',dataset_name:'sales-2026.csv',target_column:'revenue',status:'paused',deleted:false},operation:{title:'Формирование документа PNG · Техническая информация',format:'png',view_id:'upload.overview.tech_table',model_id:null,stage:'Загрузка',profile:'a4-portrait',document_version:2}}]} as unknown as ResourceView;
 render(<AdminOperationList view={described} refresh={jest.fn()}/>);
 expect(screen.getByText('sales-2026.csv')).toBeInTheDocument();expect(screen.getByText(/Формирование документа PNG/)).toBeInTheDocument();
 expect(screen.getAllByText(/30.12.2026/).length).toBeGreaterThan(0);expect(screen.getByRole('alert')).toHaveTextContent('не применена');
 expect(screen.getByRole('button',{name:'Удалить операцию'})).toBeDisabled();
});
it('distinguishes a disabled guard from an unapplied migration',()=>{
 render(<AdminOperationList view={{...view,operation_deletion_ready:false,operation_schema:{ready:false,code:'guard_disabled',contract:'admin.operation-removal/1'}} as ResourceView} refresh={jest.fn()}/>);
 expect(screen.getByRole('alert')).toHaveTextContent('Защитный триггер');expect(screen.getByRole('alert')).not.toHaveTextContent('не применена');
});
it('offers a separate decision for an archived uncertain hold',()=>{
 const retained={...job,deleted:true,can_delete:false,can_close_hold:true,hold_retained:true,retained_slots:1,retained_micro_cu:'0',reservation_version:2};
 render(<AdminOperationList view={{...view,jobs:[],deleted_operations:[retained],retained_operations:[retained],retained_operations_total:1,hold_schema:{ready:true,code:'ready'}} as unknown as ResourceView} refresh={jest.fn()}/>);
 expect(screen.getByRole('button',{name:'Закрыть удержание'})).toBeEnabled();
});

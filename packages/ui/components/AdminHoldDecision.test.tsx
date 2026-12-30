import {act,fireEvent,render,screen} from '@testing-library/react';
import {AdminHoldDecision} from './AdminHoldDecision';
import {resourcesRequest,ResourceFailure,type ResourceView} from '../lib/adminResources';
jest.mock('../lib/adminResources',()=>({...jest.requireActual('../lib/adminResources'),resourcesRequest:jest.fn()}));
const request=resourcesRequest as jest.Mock;
const job={worker_id:'worker-1',external_id:'document-1',kind:'render',state:'uncertain',fence:3,error_code:null,retained_micro_cu:'1000000',accrued_micro_cu:'250000',retained_slots:1,reservation_version:2,can_close_hold:true} as ResourceView['jobs'][number];
const receipt={hold_closed:true,worker_id:'worker-1',account_id:'account-1',command_id:'command-1',decision:'release',charged_micro_cu:'250000',released_micro_cu:'750000',released_slots:1,closed_at:'2026-12-30T12:00:00Z',reason:'Ненужное задание',execution_stop_confirmed:false};
beforeEach(()=>request.mockReset());
function show(j=job,refresh=jest.fn().mockResolvedValue(null)){return render(<AdminHoldDecision job={j} accountId="account-1" refresh={refresh} onClose={jest.fn()}><p>forecast.csv</p></AdminHoldDecision>);}
function fill(){fireEvent.click(screen.getByLabelText(/Вернуть неиспользованный резерв/));fireEvent.change(screen.getByLabelText('Основание решения'),{target:{value:'Ненужное задание'}});fireEvent.click(screen.getByRole('checkbox'));}
it('requires a financial choice, reason and explicit risk acceptance; changing choice clears consent',()=>{
 show();const confirm=screen.getByRole('button',{name:'Подтвердить закрытие удержания'});expect(confirm).toBeDisabled();fill();expect(confirm).toBeEnabled();
 fireEvent.click(screen.getByLabelText(/Учесть весь резерв/));expect(confirm).toBeDisabled();expect(screen.getByRole('checkbox')).not.toBeChecked();expect(request).not.toHaveBeenCalled();
});
it('zero CU requires no financial choice and explains slot-only outcome',()=>{
 show({...job,retained_micro_cu:'0',accrued_micro_cu:'0'});expect(screen.queryByRole('radio')).not.toBeInTheDocument();expect(screen.getByText(/расхода CU при закрытии нет/)).toBeInTheDocument();
 fireEvent.change(screen.getByLabelText('Основание решения'),{target:{value:'Ненужно'}});fireEvent.click(screen.getByRole('checkbox'));expect(screen.getByRole('button',{name:'Подтвердить закрытие удержания'})).toBeEnabled();
});
it('posts exact versions once and keeps the receipt when refresh fails',async()=>{
 request.mockResolvedValue(receipt);show(job,jest.fn().mockRejectedValue(new Error('offline')));fill();const button=screen.getByRole('button',{name:'Подтвердить закрытие удержания'});fireEvent.click(button);fireEvent.click(button);
 expect(await screen.findByRole('status')).toHaveTextContent('Удержание закрыто');expect(await screen.findByRole('alert')).toHaveTextContent('Решение сохранено');expect(request).toHaveBeenCalledTimes(1);
 expect(request.mock.calls[0][0]).toBe('/accounts/account-1/operations/worker-1/hold-decision');expect(request.mock.calls[0][1]).toMatchObject({expected_fence:3,expected_reservation_version:2,decision:'release',accept_risk:true,reason:'Ненужное задание'});
 expect(screen.queryByRole('button',{name:'Подтвердить закрытие удержания'})).not.toBeInTheDocument();
});
it('reconciles an unknown outcome only through GET; no automatic second financial command',async()=>{
 request.mockRejectedValueOnce(new ResourceFailure('network','offline')).mockResolvedValueOnce({hold_decision:receipt});show();fill();fireEvent.click(screen.getByRole('button',{name:'Подтвердить закрытие удержания'}));
 fireEvent.click(await screen.findByRole('button',{name:'Проверить решение по удержанию'}));expect(await screen.findByRole('status')).toHaveTextContent('Удержание закрыто');expect(request).toHaveBeenCalledTimes(2);expect(request.mock.calls[1]).toEqual(['/accounts/account-1/operations/worker-1']);
});
it('keeps definite conflicts and schema refusals in the dialog',async()=>{
 request.mockRejectedValue(new ResourceFailure('hold_changed','Состояние изменилось',409));show();fill();fireEvent.click(screen.getByRole('button',{name:'Подтвердить закрытие удержания'}));expect(await screen.findByRole('alert')).toHaveTextContent('Состояние изменилось');expect(screen.queryByRole('button',{name:'Проверить решение по удержанию'})).not.toBeInTheDocument();
});
it('ignores a late response after the account section unmounts',async()=>{
 let done!:(x:unknown)=>void;request.mockImplementation(()=>new Promise(ok=>{done=ok;}));const refresh=jest.fn();const result=show(job,refresh);fill();fireEvent.click(screen.getByRole('button',{name:'Подтвердить закрытие удержания'}));result.unmount();await act(async()=>done(receipt));expect(refresh).not.toHaveBeenCalled();
});

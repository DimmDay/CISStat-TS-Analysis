"use client";
import {useEffect,useRef,useState,type ReactNode} from 'react';
import {ResearchActionDialog} from './ResearchActionDialog';
import {resourcesRequest,ResourceFailure,cu,diagnosticTime,type ResourceView,type HoldReceipt} from '../lib/adminResources';
import {commandKey} from '../lib/team';

type Job=ResourceView['jobs'][number];
export function AdminHoldDecision({job,accountId,children,onClose,refresh}:{job:Job;accountId:string;children:ReactNode;onClose:()=>void;refresh:()=>Promise<unknown>}){
 const [decision,setDecision]=useState<'release'|'charge'|''>(job.retained_micro_cu==='0'?'release':''),[reason,setReason]=useState(''),[accepted,setAccepted]=useState(false),[busy,setBusy]=useState(false),[unknown,setUnknown]=useState(false),[receipt,setReceipt]=useState<HoldReceipt|null>(null),[error,setError]=useState(''),[relogin,setRelogin]=useState(false);
 const lock=useRef(false),live=useRef(true);
 useEffect(()=>{live.current=true;return()=>{live.current=false;};},[]);
 const path=`/accounts/${encodeURIComponent(accountId)}/operations/${encodeURIComponent(job.worker_id)}`;
 const accrued=job.accrued_micro_cu??'0';
 async function reload(){try{await refresh();}catch{if(live.current)setError('Решение сохранено, но список не обновился. Обновите список.');}}
 function valid(r:HoldReceipt){return r?.hold_closed===true&&r.worker_id===job.worker_id&&r.account_id===accountId&&typeof r.command_id==='string'&&typeof r.charged_micro_cu==='string'&&typeof r.released_micro_cu==='string'&&Number.isSafeInteger(r.released_slots);}
 async function submit(){
  if(lock.current||receipt||unknown||!decision||!accepted||!reason.trim())return;
  lock.current=true;setBusy(true);setError('');setRelogin(false);
  try{
   const r=await resourcesRequest<HoldReceipt>(path+'/hold-decision',{expected_fence:job.fence,expected_reservation_version:job.reservation_version,decision,accept_risk:true,reason:reason.trim(),idempotency_key:commandKey()});
   if(!live.current)return;if(!valid(r))throw new Error('protocol');setReceipt(r);await reload();
  }catch(e){if(live.current){const definite=e instanceof ResourceFailure&&((e.status>=400&&e.status<500)||e.code==='hold_schema_not_ready');setUnknown(!definite);setRelogin(e instanceof ResourceFailure&&e.relogin);setError(definite&&e instanceof Error?e.message:'Результат решения неизвестен. Проверьте состояние; повторная команда заблокирована.');}}
  finally{lock.current=false;if(live.current)setBusy(false);}
 }
 async function check(){
  if(lock.current)return;lock.current=true;setBusy(true);setError('');
  try{const j=await resourcesRequest<Job>(path);if(!live.current)return;if(j.hold_decision&&valid(j.hold_decision)){setReceipt(j.hold_decision);setUnknown(false);await reload();}else setError('Сохранённое решение пока не найдено. Закройте диалог и обновите состояние перед новой попыткой.');}
  catch(e){if(live.current){setError('Не удалось проверить результат. Повторите проверку состояния.');setRelogin(e instanceof ResourceFailure&&e.relogin);}}
  finally{lock.current=false;if(live.current)setBusy(false);}
 }
 return <ResearchActionDialog title="Закрыть удержание" onCancel={()=>{if(!lock.current)onClose();}}>
  {children}
  <p>Операция уже удалена из рабочего контура. Подтверждения физической остановки исполнителя нет. Закрытие освободит логический слот; если исполнитель ещё работает, возможна дополнительная нагрузка. Его поздний результат останется заблокированным.</p>
  <p>Будет освобождено слотов: {job.retained_slots??0}. Резерв: {cu(job.retained_micro_cu??'0')} CU. Уже начислено в этом задании: {cu(accrued)} CU.</p>
  {!receipt&&!unknown&&<div className="space-y-3">
   {job.retained_micro_cu!=='0'?<fieldset disabled={busy}><legend>Решение по CU</legend>
    <label className="block"><input type="radio" name="hold-cu" checked={decision==='release'} onChange={()=>{setDecision('release');setAccepted(false);}}/> Вернуть неиспользованный резерв; учесть уже начисленные {cu(accrued)} CU</label>
    <label className="block"><input type="radio" name="hold-cu" checked={decision==='charge'} onChange={()=>{setDecision('charge');setAccepted(false);}}/> Учесть весь резерв как расход: {cu(job.retained_micro_cu??'0')} CU</label>
   </fieldset>:<p>Резерв CU равен нулю: расхода CU при закрытии нет.</p>}
   <p>Возврат идёт в исходные источники CU. Просроченный остаток не становится доступным снова. Решение не подтверждает фактическую стоимость исполнения.</p>
   <label className="block">Основание решения<input aria-label="Основание решения" maxLength={256} disabled={busy} value={reason} onChange={e=>setReason(e.target.value)} className="block w-full rounded border p-2"/></label>
   <label className="block"><input type="checkbox" disabled={busy} checked={accepted} onChange={e=>setAccepted(e.target.checked)}/> Принимаю риск неподтверждённой остановки и выбранное решение по CU</label>
  </div>}
  {receipt&&<div role="status"><p>Удержание закрыто по решению администратора. Освобождено слотов: {receipt.released_slots}; учтено как расход: {cu(receipt.charged_micro_cu)} CU; снято с резерва: {cu(receipt.released_micro_cu)} CU.</p><p>{diagnosticTime(receipt.closed_at)} · {receipt.reason}</p><p>Аудит сохранён. Физическая остановка этим решением не подтверждается.</p></div>}
  {error&&<p role="alert">{error}</p>}
  {relogin&&<a href="/login?return_to=%2Fadmin%2Fresources">Подтвердить вход заново</a>}
  <div className="mt-3 flex flex-wrap gap-3">
   <button disabled={busy} onClick={onClose}>{receipt?'Закрыть':unknown?'Закрыть диалог':'Оставить удержание'}</button>
   {!receipt&&!unknown&&<button disabled={busy||!decision||!reason.trim()||!accepted} onClick={()=>void submit()}>Подтвердить закрытие удержания</button>}
   {unknown&&!receipt&&<button disabled={busy} onClick={()=>void check()}>Проверить решение по удержанию</button>}
   {receipt&&<button disabled={busy} onClick={()=>void reload()}>Обновить список</button>}
  </div>
 </ResearchActionDialog>;
}

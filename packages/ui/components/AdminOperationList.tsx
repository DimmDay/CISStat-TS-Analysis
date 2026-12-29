"use client";
import { useEffect, useRef, useState } from 'react';
import { ResourceFailure, resourcesRequest, cu, diagnosticTime, type ResourceView } from '../lib/adminResources';
import { commandKey } from '../lib/team';
import { ResearchActionDialog } from './ResearchActionDialog';
type Job=ResourceView['jobs'][number];
type Receipt={deleted:boolean;hold_retained:boolean};
export function AdminOperationList({view,refresh}:{view:ResourceView;refresh:()=>Promise<unknown>}) {
 const [selected,setSelected]=useState<Job|null>(null),[reason,setReason]=useState(''),[error,setError]=useState(''),[receipt,setReceipt]=useState<Receipt|null>(null),[unknown,setUnknown]=useState(false),[busy,setBusy]=useState(false),[relogin,setRelogin]=useState(false);
 const locked=useRef(false),live=useRef(true);
 useEffect(()=>{live.current=true;return()=>{live.current=false;};},[]);
 const path=(j:Job)=>`/accounts/${encodeURIComponent(view.account.account_id)}/operations/${encodeURIComponent(j.worker_id)}`;
 function open(j:Job){setSelected(j);setReason('');setError('');setReceipt(null);setUnknown(false);setRelogin(false);}
 async function reload(){try{await refresh();}catch{if(live.current)setError('Операция удалена, но список не обновился. Обновите состояние.');}}
 async function remove(){
  if(!selected||locked.current||!reason.trim()||receipt||unknown)return;
  locked.current=true;setBusy(true);setError('');setRelogin(false);
  try{
   const result=await resourcesRequest<Receipt>(path(selected),{expected_fence:selected.fence,idempotency_key:commandKey(),reason:reason.trim()},'DELETE');
   if(!live.current)return;
   if(result.deleted!==true)throw new ResourceFailure('protocol','Неизвестный результат');
   setReceipt(result);await reload();
  }catch(e){if(live.current){
   const definite=e instanceof ResourceFailure&&((e.status>=400&&e.status<500)||e.code==='operation_schema_not_ready');
   setUnknown(!definite);setRelogin(e instanceof ResourceFailure&&e.relogin);
   setError(definite&&e instanceof Error?e.message:'Результат удаления не подтверждён. Проверьте состояние операции перед новой командой.');
  }}finally{locked.current=false;if(live.current)setBusy(false);}
 }
 async function reconcile(){
  if(!selected||locked.current)return;locked.current=true;setBusy(true);setError('');
  try{
   const result=await resourcesRequest<Job&Receipt>(path(selected));
   if(!live.current)return;
   if(result.deleted===true){setReceipt(result);setUnknown(false);await reload();}
   else if(result.deleted===false){setError('Удаление пока не подтверждено. Закройте диалог и обновите состояние перед новой попыткой.');}
   else throw new Error('protocol');
  }catch(e){if(live.current){setError('Не удалось проверить результат. Повторите проверку состояния.');setRelogin(e instanceof ResourceFailure&&e.relogin);}}
  finally{locked.current=false;if(live.current)setBusy(false);}
 }
 async function clearFilter(){
  if(locked.current)return;locked.current=true;setBusy(true);setError('');
  const previous=window.location.href,url=new URL(previous);url.searchParams.delete('run_id');window.history.replaceState(null,'',url);
  try{await refresh();if(live.current)setFilter('');}
  catch{if(live.current){window.history.replaceState(null,'',previous);setError('Не удалось обновить список операций. Фильтр сохранён.');}}
  finally{locked.current=false;if(live.current)setBusy(false);}
 }
 const [filter,setFilter]=useState('');
 useEffect(()=>{setFilter(new URLSearchParams(window.location.search).get('run_id')??'');},[]);
 const jobs=view.jobs.filter(j=>!filter||j.run_id===filter);
 return <section className="space-y-3 min-w-0" aria-label="Операции аккаунта">
  <h2 className="text-lg font-semibold">Незавершённые операции</h2>
  {error&&!selected&&<p role="alert">{error}</p>}
  <p>Показано {jobs.length} из {view.jobs_total??view.jobs.length} операций{filter?" этого исследования":" аккаунта"}. Максимум 50 операций за один запрос. Исследование блокируют его расчётные операции.</p>
  <p>Удаление снимает операцию из рабочего контура и запрещает публикацию её результата. Неподтверждённые удержания и аудит сохраняются до подтверждения остановки исполнителя.</p>
  {filter&&<p className="break-all">Фильтр исследования: {filter}. <button disabled={busy} onClick={()=>void clearFilter()}>Показать все операции</button></p>}
  {view.operation_deletion_ready===false&&<p role="alert">Для удаления операций требуется миграция 0042.</p>}
  {!jobs.length&&<p>Незавершённых операций в показанном списке нет.</p>}
  <ul className="space-y-3">{jobs.map(j=><li className="rounded border p-3 break-all" key={j.worker_id}>
   <p>{j.kind} · {j.state} · {j.external_id}</p><p>Исследование: {j.run_id??'не связано'} · Операция: {j.worker_id}</p>
   {j.state==='uncertain'&&<p>Остановка исполнителя ещё не подтверждена; резерв сохраняется.</p>}
   {j.kind==='delivery'?<p>Служебная доставка событий и аудита управляется автоматически; удаление исследования она не блокирует.</p>:j.can_delete&&view.operation_deletion_ready&&Number.isSafeInteger(j.fence)&&<button className="rounded border px-3 py-2" disabled={busy} onClick={()=>open(j)}>Удалить операцию</button>}
  </li>)}</ul>
  {!!view.deleted_operations?.length&&<div className="space-y-2"><h3 className="font-semibold">Удалённые из рабочего контура операции</h3>
   <p>Показано {view.deleted_operations.length} из {view.deleted_operations_total??view.deleted_operations.length}; максимум 50. Резервы остаются в общих бюджетах аккаунта.</p>
   {view.deleted_operations.map(j=><div key={j.worker_id} className="rounded border p-3 break-all">
    <p>{j.kind} · {j.worker_id} · исследование {j.run_id??'не связано'}</p><p>{diagnosticTime(j.deleted_at??null)} · {j.reason}</p>
    <p>{j.hold_retained?`Неподтверждённые удержания сохраняются; CU: ${cu(j.retained_micro_cu??'0')}.`:'Неподтверждённых удержаний нет.'}</p>
   </div>)}</div>}
  {selected&&<ResearchActionDialog title="Удалить операцию" onCancel={()=>{if(!locked.current)setSelected(null);}}>
   <p className="break-all">{selected.kind} · {selected.external_id} · исследование {selected.run_id??'не связано'}</p>
   <p>Неподтверждённые удержания сохранятся. Аудит и сведения об операции останутся. Поздний результат не будет опубликован.</p>
   {!receipt&&!unknown&&<label className="block">Основание удаления операции<input aria-label="Основание удаления операции" maxLength={256} disabled={busy} value={reason} onChange={e=>setReason(e.target.value)} className="block w-full rounded border p-2"/></label>}
   {receipt&&<p role="status">Операция удалена из рабочего контура. {receipt.hold_retained?'Неподтверждённые удержания сохранены.':'Неиспользованные резервы освобождены.'}</p>}
   {error&&<p role="alert">{error}</p>}
   {relogin&&<a href="/login?return_to=%2Fadmin%2Fresources">Подтвердить вход заново</a>}
   <div className="mt-3 flex flex-wrap gap-3">
    <button disabled={busy} onClick={()=>setSelected(null)}>Закрыть</button>
    {!receipt&&!unknown&&<button disabled={busy||!reason.trim()} onClick={()=>void remove()}>Подтвердить удаление операции</button>}
    {unknown&&!receipt&&<button disabled={busy} onClick={()=>void reconcile()}>Проверить результат удаления</button>}
    {receipt&&<button disabled={busy} onClick={()=>void reload()}>Обновить список операций</button>}
   </div>
  </ResearchActionDialog>}
 </section>;
}

"use client";
import { useEffect, useRef, useState } from 'react';
import { ResourceFailure, resourcesRequest, cu, diagnosticTime, type ResourceView } from '../lib/adminResources';
import { commandKey } from '../lib/team';
import { ResearchActionDialog } from './ResearchActionDialog';
import { AdminHoldDecision } from './AdminHoldDecision';
type Job=ResourceView['jobs'][number];
type Receipt={deleted:boolean;hold_retained:boolean};
const kinds:Record<string,string>={render:'Формирование документа',modeling:'Расчёт модели',delivery:'Служебная доставка событий и аудита'};
const states:Record<string,string>={queued:'В очереди',running:'Выполняется',uncertain:'Остановка не подтверждена',completed:'Завершена',failed:'Остановлена',cancelled:'Отменена'};
const schemaMessages:Record<string,string>={
 migration_not_applied:'Миграция 0042 не применена. Удаление недоступно до обслуживания сервера; список операций доступен.',
 checksum_mismatch:'Контрольная сумма миграции 0042 не совпадает. Удаление заблокировано; требуется проверка эксплуатации.',
 guard_disabled:'Защитный триггер удаления операций отключён или отсутствует. Удаление заблокировано; требуется проверка эксплуатации.',
 table_missing:'Запись миграции 0042 есть, но её таблица отсутствует. Требуется проверка эксплуатации.',
 columns_missing:'Структура таблицы операций не соответствует миграции 0042. Требуется проверка эксплуатации.',
 unregistered_schema:'Таблица операций существует без зарегистрированной миграции 0042. Требуется проверка эксплуатации.',
 auth_schema_missing:'Схема доступа недоступна. Требуется обслуживание сервера.',
};
function OperationDetails({job:j}:{job:Job}){
 return <div className="space-y-1 break-words [overflow-wrap:anywhere]">
  <h3 className="font-semibold">{j.operation?.title??kinds[j.kind]??'Операция'}</h3>
  <p>Датасет: <strong>{j.research?.dataset_name||'Название не сохранено или исследование недоступно'}</strong></p>
  {j.research?.target_column&&<p>Целевая колонка: {j.research.target_column}</p>}
  {j.operation?.stage&&<p>Этап: {j.operation.stage}</p>}
  {j.operation?.profile&&<p>Профиль документа: {j.operation.profile}{j.operation.document_version?` · версия ${j.operation.document_version}`:''}</p>}
  <p>Состояние: {states[j.state]??j.state}</p>
  <p>Создана: {j.created_at?diagnosticTime(j.created_at):'время не сохранено'}</p>
  {j.deadline&&<p>Срок задания: {diagnosticTime(j.deadline)}</p>}
  {j.lease_until&&<p>Последний срок контроля исполнителя: {diagnosticTime(j.lease_until)}. Истечение срока не подтверждает остановку.</p>}
  {j.research?.deleted?<p>Исследование уже удалено.</p>:j.blocks_research_deletion===true&&<p>Эта операция блокирует удаление связанного исследования.</p>}
  {j.hold_retained&&<p>Удерживается слотов: {j.retained_slots??'нет данных'}; CU: {j.retained_micro_cu===undefined?'нет данных':cu(j.retained_micro_cu)}.</p>}
  {j.context_available===false&&<p>Подробности исторической операции не найдены в выбранном аккаунте. Назначение по техническому ID не угадывается.</p>}
  <details><summary className="cursor-pointer">Технические идентификаторы</summary>
   <p className="break-all">Исследование: {j.run_id??'не связано'} · Операция: {j.worker_id} · Задание: {j.external_id}</p>
   {j.operation?.model_id&&<p className="break-all">Модель: {j.operation.model_id}</p>}
   {j.operation?.view_id&&<p className="break-all">Визуализация: {j.operation.view_id}</p>}
  </details>
 </div>;
}
export function AdminOperationList({view,refresh}:{view:ResourceView;refresh:()=>Promise<unknown>}) {
 const [hold,setHold]=useState<Job|null>(null);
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
  <p>Удаление снимает операцию из рабочего контура и запрещает публикацию её результата. Удержания сохраняются до подтверждения остановки или отдельного решения администратора с принятием риска.</p>
  {filter&&<p className="break-all">Фильтр исследования: {filter}. <button disabled={busy} onClick={()=>void clearFilter()}>Показать все операции</button></p>}
  {view.operation_deletion_ready===false&&<p role="alert">{schemaMessages[view.operation_schema?.code??'migration_not_applied']??'Готовность удаления не подтверждена. Требуется обслуживание сервера.'}</p>}
  <button disabled={busy} onClick={async()=>{if(locked.current)return;locked.current=true;setBusy(true);setError('');try{await refresh();}catch{if(live.current)setError('Не удалось обновить состояние операций.');}finally{locked.current=false;if(live.current)setBusy(false);}}}>Обновить состояние операций</button>
  {!jobs.length&&<p>Незавершённых операций в показанном списке нет.</p>}
  <ul className="space-y-3">{jobs.map(j=><li className="rounded border p-3 break-all" key={j.worker_id}>
   <OperationDetails job={j}/>
   {j.state==='uncertain'&&<p>Остановка исполнителя ещё не подтверждена; резерв сохраняется.</p>}
   {j.kind==='delivery'?<p>Служебная доставка событий и аудита управляется автоматически; удаление исследования она не блокирует.</p>:<button className="rounded border px-3 py-2" disabled={busy||!j.can_delete||!view.operation_deletion_ready||!Number.isSafeInteger(j.fence)} onClick={()=>open(j)}>Удалить операцию</button>}
  </li>)}</ul>
  {!!view.retained_operations?.length&&<div className="space-y-2"><h3 className="font-semibold">Удержания, требующие решения</h3>
   <p>Показано {view.retained_operations.length} из {view.retained_operations_total??view.retained_operations.length}. Сначала самые старые; после закрытия появятся следующие. Время истекло — это не доказательство остановки. Можно сохранить удержание, дождаться подтверждения исполнителя или закрыть его с принятием риска.</p>
   {view.hold_schema?.ready===false&&<p role="alert">Закрытие удержаний недоступно: миграция 0043, состояние «{view.hold_schema.code}». Требуется обслуживание сервера.</p>}
   {view.retained_operations.map(j=><div key={j.worker_id} className="rounded border p-3 break-all">
    <OperationDetails job={j}/><p>Операция удалена: {diagnosticTime(j.deleted_at??null)} · {j.reason}</p>
    <button className="rounded border px-3 py-2" disabled={busy||!j.can_close_hold||!Number.isSafeInteger(j.fence)||!Number.isSafeInteger(j.reservation_version)} onClick={()=>setHold(j)}>Закрыть удержание</button>
   </div>)}
  </div>}
  {!!view.deleted_operations?.length&&<div className="space-y-2"><h3 className="font-semibold">Удалённые из рабочего контура операции</h3>
   <p>Показано {view.deleted_operations.length} из {view.deleted_operations_total??view.deleted_operations.length}; максимум 50. Текущие удержания показаны отдельно; история решений сохраняется.</p>
   {view.deleted_operations.filter(j=>!view.retained_operations?.some(r=>r.worker_id===j.worker_id)).map(j=><div key={j.worker_id} className="rounded border p-3 break-all">
    <OperationDetails job={j}/><p>Удалена из контура: {diagnosticTime(j.deleted_at??null)} · {j.reason}</p>
    <p>{j.hold_retained?`Неподтверждённые удержания сохраняются; CU: ${cu(j.retained_micro_cu??'0')}.`:'Неподтверждённых удержаний нет.'}</p>
    {j.hold_decision&&<p>Удержание закрыто администратором: {diagnosticTime(j.hold_decision.closed_at)} · {j.hold_decision.reason}. Расход CU: {cu(j.hold_decision.charged_micro_cu)}. Освобождено слотов: {j.hold_decision.released_slots}. Физическая остановка не подтверждена.</p>}
   </div>)}</div>}
  {hold&&<AdminHoldDecision key={view.account.account_id+hold.worker_id} job={hold} accountId={view.account.account_id} refresh={refresh} onClose={()=>setHold(null)}><OperationDetails job={hold}/></AdminHoldDecision>}
  {selected&&<ResearchActionDialog title="Удалить операцию" onCancel={()=>{if(!locked.current)setSelected(null);}}>
   <OperationDetails job={selected}/>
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

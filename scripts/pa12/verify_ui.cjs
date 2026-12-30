/* Built pages in both shells. HTTP fixtures are separate from the native PG proof. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {spawn}=require('node:child_process'),{chromium}=require('playwright-core');
const root=path.resolve(__dirname,'../..');
const fixture=JSON.parse(fs.readFileSync(path.join(root,'tests/fixtures/pa03/mono.json')),(_k,v)=>v==='a'?'11111111-2222-4333-8444-555555555555':v);
Object.assign(fixture.session,{role:'admin',account_plan:'internal',mfa_verified_at:fixture.session.auth_time});
fixture.session.capabilities.can_save_history=true;fixture.overview.context.plan='internal';fixture.overview.capabilities.can_save_history=true;
const aid=fixture.session.account_id;
const account={account_id:aid,account_type:'mono',plan:'internal',status:'active',entitlement_version:3,plan_expires_at:null,membership_status:'active'};
const limits={max_dataset_rows:null,max_api_calls_per_month:null,max_analyses_total:null};
const wallet={enabled:false,status:'not_configured',available_micro_cu:'0',reserved_micro_cu:'0'};
const report={observed_at:'2026-12-29T12:00:00Z',account_eligible:true,allocation_eligible:true,has_resource_view:true,admission_evaluated:false,snapshot_read_only:true,snapshot_isolation:'repeatable read',entry_lockdown:false,account_issues:[],resource_issues:[],observations:[],scopes:[],scope_state:'not_provisioned',trial:null,configured_limits:limits,policy_limits:limits,wallet:{...wallet,expired_available_micro_cu:'0'}};
const job=(id,state,kind='render')=>({worker_id:id,external_id:'document-'+id,run_id:'RUN-PA11',kind,state,fence:3,error_code:null,can_delete:kind!=='delivery',created_at:'2026-12-30T09:00:00Z',deadline:'2026-12-30T09:15:00Z',lease_until:null,context_available:true,research:{run_id:'RUN-PA11',dataset_name:'Данные '+id+'.csv',target_column:'value',status:'paused',deleted:false},operation:{title:kind==='delivery'?'Служебная доставка событий и аудита':'Формирование документа PNG · Техническая информация',format:'png',model_id:null,view_id:'upload.overview.tech_table',stage:'Загрузка',profile:'a4-portrait',document_version:1},retained_slots:1});
(async()=>{
 assert(process.env.CISSTAT_TEST_CHROMIUM_PATH);
 const browser=await chromium.launch({executablePath:process.env.CISSTAT_TEST_CHROMIUM_PATH,headless:true,args:['--no-sandbox']});
 const servers=[],cases=[];
 async function start(shell,port){
  const child=spawn(process.execPath,[require.resolve('next/dist/bin/next'),'start',path.join(root,'apps',shell),'--hostname','127.0.0.1','--port',String(port)],{cwd:root,env:{...process.env,NEXT_TELEMETRY_DISABLED:'1'},stdio:['ignore','pipe','pipe']});servers.push(child);
  await new Promise((ok,no)=>{const timer=setTimeout(()=>no(Error('readiness '+shell)),30000);child.stdout.on('data',d=>{if(d.toString().includes('Ready in')){clearTimeout(timer);ok();}});child.stderr.on('data',d=>process.stderr.write(d));child.on('exit',c=>{clearTimeout(timer);no(Error('Next exit '+c));});});
 }
 try{
  for(const [shell,port] of [['standalone',3420],['embedded',3421]]){
   await start(shell,port);
   for(const width of [320,1440])for(const theme of ['light','dark']){
    const context=await browser.newContext({viewport:{width,height:1100},colorScheme:theme});
    await context.addInitScript(t=>localStorage.setItem('cisstat-theme',t),theme);
    const page=await context.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
    let jobs=[job('uncertain-1','uncertain'),job('running-2','running'),job('queued-3','queued'),job('audit-delivery','uncertain','delivery')],history=[],attempts=0,conflict=true,failedRead=false,schemaReady=false;
    await page.route('**/api/v1/**',async route=>{
     const req=route.request(),u=new URL(req.url()),p=u.pathname;let body={},status=200;
     if(p==='/api/v1/auth/me')body={...fixture.session};
     else if(p==='/api/v1/auth/csrf')body={csrf_token:'c1.1.'+'a'.repeat(32)+'.'+'b'.repeat(64)};
     else if(p==='/api/v1/personal-account/overview')body=fixture.overview;
     else if(p==='/api/v1/personal-account/runs')body={schema_version:'personal_account.runs/1',account_id:aid,tenant_id:fixture.session.tenant_id,history_mode:'saved_history',filters:{status:null},rows:[{run_id:'RUN-PA11',dataset_name:'blocked.csv',target_column:'value',status:'paused',author:'admin',created_at:'2026-12-29T09:00:00Z',last_active_at:'2026-12-29T09:01:00Z',working_data:'unknown',availability:[{action:'view',state:'allowed',reasons:[]}]}],next_cursor:null,server_now:fixture.overview.server_now,observed_at:fixture.overview.observed_at};
     else if(p==='/api/v1/progress/runs/RUN-PA11'&&req.method()==='DELETE'){status=409;body={detail:'Есть выполняющиеся или неподтверждённые задания.'};}
     else if(p.endsWith('/diagnostics'))body={schema_version:'arp.diagnostics/1',label:'Мой текущий аккаунт',identity:{subject_id:fixture.session.subject_id,kind:'person',status:'active',email_verified:true},accounts:[account],selected_account_id:aid,truncated:false,report};
     else if(p.includes('/operations/')){
      const id=p.split('/').pop();
      if(req.method()==='DELETE'){
       assert(req.headers()['x-csrf-token']);const payload=req.postDataJSON();assert.equal(payload.expected_fence,3);assert(payload.reason&&payload.idempotency_key);attempts++;
       if(conflict){conflict=false;status=409;body={detail:{code:'operation_changed'}};}
       else{
        const selected=jobs.find(j=>j.worker_id===id);assert(selected);assert.notEqual(selected.kind,'delivery');
        jobs=jobs.filter(j=>j.worker_id!==id);const archived={...selected,deleted:true,deleted_at:'2026-12-29T12:30:00Z',reason:payload.reason,hold_retained:selected.state!=='queued',retained_micro_cu:'0'};history.push(archived);body=archived;
        if(id==='uncertain-1')failedRead=true;
        if(id==='running-2')return route.abort('failed');
       }
      }else body=history.find(j=>j.worker_id===id)??{...jobs.find(j=>j.worker_id===id),deleted:false};
     }else if(p===`/api/v1/admin/resources/accounts/${aid}`){
      if(failedRead){failedRead=false;status=503;body={detail:{code:'auth_authority_unavailable'}};}
      else body={account,managed:true,can_allocate:true,can_unlimit:true,api_period:'2026-12',limits,effective_limits:limits,concurrency:null,wallet,budgets:[],scopes:[],jobs,jobs_total:jobs.length,operation_deletion_ready:schemaReady,operation_schema:{ready:schemaReady,code:schemaReady?'ready':'migration_not_applied',contract:'admin.operation-removal/1'},deleted_operations:history,deleted_operations_total:history.length};
     }else{status=404;body={detail:'fixture endpoint unavailable'};}
     await route.fulfill({status,contentType:'application/json',body:JSON.stringify(body)});
    });
    await page.goto(`http://127.0.0.1:${port}/admin/research`);
    await page.getByRole('button',{name:'Удалить исследование',exact:true}).click();
    const researchDialog=page.getByRole('dialog',{name:'Удаление исследования'});
    await researchDialog.getByRole('button',{name:'Подтвердить удаление',exact:true}).click();
    const link=researchDialog.getByRole('link',{name:'Проверить незавершённые операции исследования'});
    await link.waitFor();assert.equal(await link.getAttribute('href'),'/admin/resources?run_id=RUN-PA11');await link.click();
    const section=page.getByRole('region',{name:'Операции аккаунта'});await section.getByText('Данные uncertain-1.csv',{exact:true}).waitFor();
    await section.getByText(/Миграция 0042 не применена/).waitFor();assert(await section.getByRole('button',{name:'Удалить операцию',exact:true}).first().isDisabled());
    schemaReady=true;await section.getByRole('button',{name:'Обновить состояние операций',exact:true}).click();await section.getByRole('button',{name:'Удалить операцию',exact:true}).first().waitFor();
    const clickOp=async id=>{await section.getByRole('listitem').filter({hasText:'document-'+id}).getByRole('button',{name:'Удалить операцию',exact:true}).click();await page.getByLabel('Основание удаления операции').fill('Больше не актуальна');};
    const dialog=page.getByRole('dialog',{name:'Удалить операцию',exact:true});
    await clickOp('uncertain-1');await dialog.getByRole('button',{name:'Подтвердить удаление операции'}).click();await dialog.getByRole('alert').waitFor();assert((await dialog.innerText()).includes('Операция изменилась'));await dialog.getByRole('button',{name:'Закрыть',exact:true}).click();
    await clickOp('uncertain-1');await dialog.getByRole('button',{name:'Подтвердить удаление операции'}).click();await dialog.getByText(/Операция удалена из рабочего контура/).waitFor();await dialog.getByRole('alert').waitFor();assert((await dialog.innerText()).includes('список не обновился'));await dialog.getByRole('button',{name:'Обновить список операций'}).click();await section.getByRole('heading',{name:'Удалённые из рабочего контура операции'}).waitFor();await dialog.getByRole('button',{name:'Закрыть',exact:true}).click();
    await clickOp('running-2');const before=attempts;await dialog.getByRole('button',{name:'Подтвердить удаление операции'}).click();await dialog.getByRole('button',{name:'Проверить результат удаления'}).click();await dialog.getByText(/Операция удалена из рабочего контура/).waitFor();assert.equal(attempts,before+1);await dialog.getByRole('button',{name:'Закрыть',exact:true}).click();
    await clickOp('queued-3');await dialog.getByRole('button',{name:'Подтвердить удаление операции'}).click();await dialog.getByText(/Неиспользованные резервы освобождены/).waitFor();await dialog.getByRole('button',{name:'Закрыть',exact:true}).click();
    assert.equal(await section.getByRole('button',{name:'Удалить операцию',exact:true}).count(),0);assert.equal(attempts,4);assert.equal(history.length,3);assert((await section.innerText()).includes('Служебная доставка'));
    const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2);assert(!overflow,'document overflow');assert.deepEqual(errors,[]);
    cases.push({shell,width,theme,delete_attempts:attempts,archived:history.length,passed:true});await context.close();
   }
  }
  const proof={passed:true,built_shells:true,fixture_http:true,native_backend_proof:'native-green.txt',research_deep_link:true,missing_schema_context_visible:true,cases};fs.writeFileSync(path.join(__dirname,'protocols/browser.json'),JSON.stringify(proof,null,2)+'\n');console.log(JSON.stringify(proof));
 }finally{await browser.close();for(const child of servers)child.kill('SIGTERM');}
})().catch(e=>{console.error(e);process.exitCode=1;});

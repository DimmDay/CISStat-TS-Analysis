/* Built-page regression: pagination, same-account refresh during DELETE, visible 409. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {spawn}=require('node:child_process'),{chromium}=require('playwright-core');
const root=path.resolve(__dirname,'../..');
const fixture=JSON.parse(fs.readFileSync(path.join(root,'tests/fixtures/pa03/mono.json')));
fixture.session.role='admin';fixture.session.account_plan='internal';fixture.session.mfa_verified_at=fixture.session.auth_time;
fixture.session.capabilities.can_save_history=true;fixture.overview.context.plan='internal';fixture.overview.capabilities.can_save_history=true;
const row=i=>({run_id:`legacy-delete-${i}`,dataset_name:`synthetic-${i}.csv`,target_column:'value',status:'paused',author:'psx-admin',created_at:'2026-12-24T09:00:00Z',last_active_at:'2026-12-24T09:01:00Z',working_data:'unknown',availability:[{action:'view',state:'allowed',reasons:[]}]});
const reason='Есть выполняющиеся или неподтверждённые задания.';
(async()=>{
assert(process.env.CISSTAT_TEST_CHROMIUM_PATH);
const browser=await chromium.launch({executablePath:process.env.CISSTAT_TEST_CHROMIUM_PATH,headless:true,args:['--no-sandbox']});
const servers=[],cases=[];
async function start(shell,port){
 const child=spawn(process.execPath,[require.resolve('next/dist/bin/next'),'start',path.join(root,'apps',shell),'--hostname','127.0.0.1','--port',String(port)],{cwd:root,env:{...process.env,NEXT_TELEMETRY_DISABLED:'1'},stdio:['ignore','pipe','pipe']});servers.push(child);
 await new Promise((ok,no)=>{const timer=setTimeout(()=>no(Error('readiness '+shell)),30000);child.stdout.on('data',d=>{if(d.toString().includes('Ready in')){clearTimeout(timer);ok();}});child.stderr.on('data',d=>process.stderr.write(d));child.on('exit',c=>{clearTimeout(timer);no(Error('Next exit '+c));});});
}
try{
 for(const [shell,port] of [['standalone',3410],['embedded',3411]]){
  await start(shell,port);
  for(const width of [320,1440]) for(const theme of ['light','dark']){
   const context=await browser.newContext({viewport:{width,height:1100},colorScheme:theme});
   await context.addInitScript(t=>localStorage.setItem('cisstat-theme',t),theme);
   const page=await context.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
   let rows=Array.from({length:23},(_,i)=>row(i)),attempts=0,deleted=0,overviews=0;
   let releaseDelete=null,heldUsed=false,held=false,blocked=false;
   let readMode="normal", staleRow=null;
   await page.route('**/api/v1/**',async route=>{
    const req=route.request(),u=new URL(req.url()),p=u.pathname;
    if(req.method()==='DELETE'&&!req.headers()['x-csrf-token'])return route.fulfill({status:403,headers:{'x-cisstat-csrf':'required'},contentType:'application/json',body:JSON.stringify({detail:{code:'csrf_invalid'}})});
    let body={},status=200;
    if(p==='/api/v1/auth/me')body={...fixture.session};
    else if(p==='/api/v1/auth/csrf')body={csrf_token:'c1.1.'+'a'.repeat(32)+'.'+'b'.repeat(64)};
    else if(p==='/api/v1/personal-account/overview'){body=fixture.overview;overviews++;}
    else if(p==='/api/v1/personal-account/runs'){
     if(readMode==='failed'){readMode='normal';return route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({detail:'temporary read failure'})});}
     if(readMode==='stale'){readMode='normal';return route.fulfill({contentType:'application/json',body:JSON.stringify({schema_version:'personal_account.runs/1',account_id:fixture.session.account_id,tenant_id:fixture.session.tenant_id,history_mode:'saved_history',filters:{status:null},rows:[staleRow],next_cursor:null,server_now:fixture.overview.server_now,observed_at:fixture.overview.observed_at})});}
     const offset=u.searchParams.get('cursor')?20:0;
     body={schema_version:'personal_account.runs/1',account_id:fixture.session.account_id,tenant_id:fixture.session.tenant_id,history_mode:'saved_history',filters:{status:u.searchParams.get('status')},rows:rows.slice(offset,offset+20),next_cursor:rows.length>offset+20?'next-page':null,server_now:fixture.overview.server_now,observed_at:fixture.overview.observed_at};
    }else if(p.startsWith('/api/v1/progress/runs/')&&req.method()==='DELETE'){
     attempts++;const id=p.split('/').pop();
     if(blocked){status=409;body={detail:reason};}
     else{
      if(rows.length===20&&!heldUsed){heldUsed=true;held=true;await new Promise(resolve=>releaseDelete=resolve);held=false;}
      rows=rows.filter(r=>r.run_id!==id);deleted++;body={run_id:id,deleted:true,quota_refunded:false};
     }
    }else{status=409;body={detail:'Working dataset is unavailable; deletion must not read it'};}
    await route.fulfill({status,contentType:'application/json',body:JSON.stringify(body)});
   });
   await page.goto(`http://127.0.0.1:${port}/admin/research`);
   await page.getByRole('heading',{name:'Исследования аккаунта',exact:true}).waitFor();
   while(rows.length){
    const n=rows.length;
    if(n>20){await page.getByRole('button',{name:'Следующая страница'}).click();await page.getByText(rows[20].run_id,{exact:true}).waitFor();}
    const victim=rows[n>20?20:0].run_id;
    const target=page.getByRole('row').filter({has:page.getByText(victim,{exact:true})});
    await target.getByRole('button',{name:'Удалить исследование',exact:true}).click();
    const dialog=page.getByRole('dialog',{name:'Удаление исследования'});await dialog.waitFor();
    if(n===20){
     const before=overviews;await page.evaluate(()=>window.dispatchEvent(new Event('focus')));
     for(let i=0;i<100&&overviews===before;i++)await page.waitForTimeout(20);
     assert(overviews>before);await dialog.waitFor();
    }
    await dialog.getByRole('button',{name:'Подтвердить удаление'}).click();
    if(n===20){
     for(let i=0;i<100&&!held;i++)await page.waitForTimeout(20);
     assert(held,'DELETE must be in flight');const before=overviews;
     await page.evaluate(()=>window.dispatchEvent(new Event('focus')));
     for(let i=0;i<100&&overviews===before;i++)await page.waitForTimeout(20);
     assert(overviews>before);await page.waitForTimeout(150);
     assert(await dialog.isVisible(),'refresh must retain the in-flight dialog');releaseDelete();
    }
    await dialog.getByText('Исследование удалено. Список обновлён.',{exact:true}).waitFor();
    assert(await dialog.getByText('Исследование '+victim,{exact:true}).isVisible());
    assert.equal(await dialog.getByRole('button',{name:'Подтвердить удаление'}).count(),0);
    if(n===23)assert((await dialog.innerText()).includes('Показано на странице: 20.'));
    await dialog.getByRole('button',{name:'Закрыть',exact:true}).click();
    await page.getByText(victim,{exact:true}).waitFor({state:'detached'});
    if(rows.length)await page.getByText(rows[0].run_id,{exact:true}).waitFor();
   }
   await page.getByText('Исследований не найдено.',{exact:true}).waitFor();
   assert.equal(deleted,23);assert.equal(attempts,23);
   for(const mode of ['failed','stale']){
    rows=[row('read-'+mode)];staleRow=rows[0];
    await page.getByRole('button',{name:'Обновить исследования'}).click();
    await page.getByText(staleRow.run_id,{exact:true}).waitFor();
    await page.getByRole('button',{name:'Удалить исследование',exact:true}).click();
    const modal=page.getByRole('dialog',{name:'Удаление исследования'});
    readMode=mode;
    await modal.getByRole('button',{name:'Подтвердить удаление'}).click();
    const failure=modal.getByRole('alert');await failure.waitFor();
    assert((await failure.innerText()).includes(mode==='failed'?'список не удалось обновить':'запись ещё присутствует'));
    assert.equal(await modal.getByRole('button',{name:'Подтвердить удаление'}).count(),0);
    const count=attempts;
    await modal.getByRole('button',{name:'Проверить список',exact:true}).click();
    await modal.getByText('Исследование удалено. Список обновлён.',{exact:true}).waitFor();
    assert.equal(attempts,count,'read retry must never repeat DELETE');
    await modal.getByRole('button',{name:'Закрыть',exact:true}).click();
   }
   rows=[row('blocked')];blocked=true;
   await page.getByRole('button',{name:'Обновить исследования'}).click();
   await page.getByText(rows[0].run_id,{exact:true}).waitFor();
   await page.getByRole('button',{name:'Удалить исследование',exact:true}).click();
   const dialog=page.getByRole('dialog',{name:'Удаление исследования'});
   await dialog.getByRole('button',{name:'Подтвердить удаление'}).click();
   const alert=dialog.getByRole('alert');await alert.waitFor();assert.equal(await alert.innerText(),reason);
   await page.evaluate(()=>window.dispatchEvent(new Event('focus')));await page.waitForTimeout(350);
   assert(await alert.isVisible());const box=await alert.boundingBox();assert(box.y>=0&&box.y+box.height<=1101);
   assert.equal(rows.length,1);assert.equal(attempts,26);assert.equal(deleted,25);
   assert.deepEqual(errors,[]);
   if(theme==='dark')await page.screenshot({path:path.join(root,`scripts/pa10/protocols/${shell}-${width}-blocked.png`)});
   cases.push({shell,width,theme,deleted,visible_receipt:true,read_failure_reconciled:true,stale_read_reconciled:true,protected_conflict:true,focus_refresh_preserved:true,passed:true});
   console.log(JSON.stringify(cases[cases.length-1]));await context.close();
  }
 }
 fs.writeFileSync(path.join(root,'scripts/pa10/protocols/browser.json'),JSON.stringify({passed:true,synthetic_first_party:true,native_authority_separate:true,cases},null,2)+'\n');
 console.log(JSON.stringify({passed:true,cases:cases.length}));
}finally{for(const child of servers)child.kill('SIGTERM');await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

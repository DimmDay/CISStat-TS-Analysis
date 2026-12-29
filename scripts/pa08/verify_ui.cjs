/* Production Next pages with synthetic first-party responses. No production login/data. */
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const {spawn}=require("node:child_process"),{chromium}=require("playwright-core");
const root=path.resolve(__dirname,"../..");
const fixture=JSON.parse(fs.readFileSync(path.join(root,"tests/fixtures/pa03/mono.json")));
fixture.session.role="admin";fixture.session.account_plan="internal";
fixture.session.mfa_verified_at=fixture.session.auth_time;
fixture.session.capabilities.can_save_history=true;
fixture.overview.context.plan="internal";fixture.overview.capabilities.can_save_history=true;
const baseRow={
 run_id:"legacy-admin-001",dataset_name:"admin-research.csv",target_column:"value",status:"paused",
 author:"psx-admin",created_at:"2026-12-24T09:00:00Z",last_active_at:"2026-12-24T09:01:00Z",
 workspace_saved_at:"2026-12-24T09:01:00Z",working_data:"raw_available",
 availability:[{action:"open",state:"unknown",reasons:["session_pointer_unknown"]},
 {action:"resume",state:"unknown",reasons:["session_pointer_unknown"]},
 {action:"restore",state:"allowed",reasons:[]},{action:"view",state:"allowed",reasons:[]}],
};
(async()=>{
 assert(process.env.CISSTAT_TEST_CHROMIUM_PATH,"Set local Chromium path");
 const browser=await chromium.launch({executablePath:process.env.CISSTAT_TEST_CHROMIUM_PATH,headless:true,args:["--no-sandbox"]});
 const servers=[],cases=[];
 async function start(shell,port){
  const child=spawn(process.execPath,[require.resolve("next/dist/bin/next"),"start",path.join(root,"apps",shell),"--hostname","127.0.0.1","--port",String(port)],{cwd:root,env:{...process.env,NEXT_TELEMETRY_DISABLED:"1"},stdio:["ignore","pipe","pipe"]});
  servers.push(child);
  await new Promise((resolve,reject)=>{
   const timer=setTimeout(()=>reject(Error("Next readiness "+shell)),30000);
   child.once("exit",c=>{clearTimeout(timer);reject(Error("Next exit "+c));});
   child.stdout.on("data",b=>{if(b.toString().includes("Ready in")){clearTimeout(timer);resolve();}});
   child.stderr.on("data",b=>process.stderr.write(b));
  });
 }
 try{
  for(const [shell,port] of [["standalone",3290],["embedded",3291]]){
   await start(shell,port);
   for(const width of [320,768,1440]) for(const theme of ["light","dark"]){
    const context=await browser.newContext({viewport:{width,height:1100},colorScheme:theme});
    await context.addInitScript(t=>localStorage.setItem("cisstat-theme",t),theme);
    const page=await context.newPage(),errors=[],commands=[];
    let deleted=false,overviewReads=0;
    page.on("pageerror",e=>errors.push(e.message));
    await page.route("**/api/v1/**",async route=>{
     const req=route.request(),u=new URL(req.url()),p=u.pathname;
     // Emulate the first-party proxy's refusal before forwarding: the browser
     // fetches a CSRF proof and resends only that locally refused request.
     if(["POST","DELETE"].includes(req.method())&&!req.headers()["x-csrf-token"])
      return route.fulfill({status:403,headers:{"x-cisstat-csrf":"required"},contentType:"application/json",body:JSON.stringify({detail:{code:"csrf_invalid"}})});
     let body={},status=200;
     if(p==="/api/v1/auth/me") body=fixture.session;
     else if(p==="/api/v1/auth/csrf") body={csrf_token:"c1.1."+"a".repeat(32)+"."+"b".repeat(64)};
     else if(p==="/api/v1/personal-account/overview"){body=fixture.overview;overviewReads++;}
     else if(p==="/api/v1/personal-account/runs") body={
      schema_version:"personal_account.runs/1",account_id:fixture.session.account_id,tenant_id:fixture.session.tenant_id,
      history_mode:"saved_history",filters:{status:u.searchParams.get("status")},
      rows:Array.from({length:15},(_,i)=>({...baseRow,run_id:i?"legacy-admin-"+(i+1):baseRow.run_id,status:i?"active":"paused"})).filter(r=>(!deleted||r.run_id!==baseRow.run_id)&&(!u.searchParams.get("status")||r.status===u.searchParams.get("status"))),
      next_cursor:null,observed_at:baseRow.last_active_at,server_now:baseRow.last_active_at,
     };
     else if(p==="/api/v1/session/current") body={has_active_dataset:false,dataset:null,last_active_stage:null,context_id:null,data_revision:0};
     else if(p==="/api/v1/progress/trace") body={run_id:null,dataset:null,stages:{},last_active_stage:null,target_column:null,context_id:null,data_revision:0,updated_at:null};
     else if(p==="/api/v1/progress/runs/"+baseRow.run_id+"/workspace/restore"){
      assert(req.headers()["x-csrf-token"]);commands.push(p);
      body={run_id:baseRow.run_id,status:"active",mode:"workspace",last_active_stage:"validation",context_id:"ctx-admin",data_revision:7};
     } else if(p==="/api/v1/progress/runs/"+baseRow.run_id&&req.method()==="DELETE"){
      assert(req.headers()["x-csrf-token"]);commands.push("DELETE "+p);deleted=true;
      body={run_id:baseRow.run_id,deleted:true,quota_refunded:false};
     } else {status=404;body={detail:{code:"source_unavailable"}};}
     await route.fulfill({status,contentType:"application/json",body:JSON.stringify(body)});
    });
    await page.goto("http://127.0.0.1:"+port+"/admin");
    const grid=page.getByRole("region",{name:"Панель администрирования"}).locator("ul");
    await grid.waitFor();
    assert.equal(await grid.locator("li").count(),6);
    if(width>=768){
     const boxes=await grid.locator("li").evaluateAll(els=>els.map(e=>({top:e.getBoundingClientRect().top,left:e.getBoundingClientRect().left})));
     assert.equal(boxes[0].top,boxes[2].top);assert.equal(boxes[3].top,boxes[5].top);
     assert(boxes[3].top>boxes[0].top);assert.equal(boxes[0].left,boxes[3].left);
    }
    if(width===1440) await page.screenshot({path:path.join(root,"scripts/pa08/protocols/"+shell+"-home-"+theme+".png"),fullPage:true});
    await grid.getByRole("link",{name:/Исследования админа/}).click();
    await page.getByRole("heading",{name:"Сроки доступа и сессии",exact:true}).waitFor();
    await page.getByRole("heading",{name:"Исследования аккаунта",exact:true}).waitFor();
    await page.getByText(baseRow.run_id,{exact:true}).waitFor();
    assert.equal(await page.getByRole("button",{name:"Удалить исследование",exact:true}).count(),15);
    assert(await page.getByRole("button",{name:"Продолжить исследование",exact:true}).first().isEnabled());
    assert(await page.getByRole("button",{name:"Только просмотр",exact:true}).first().isEnabled());
    assert.equal(commands.length,0);
    const before=overviewReads;await page.waitForTimeout(1200);assert.equal(overviewReads,before);
    const size=await page.evaluate(()=>({w:innerWidth,scroll:document.documentElement.scrollWidth}));
    assert(size.scroll<=size.w+1,JSON.stringify(size));
    if(width===320&&theme==="dark"){
     await page.getByRole("button",{name:"Продолжить исследование",exact:true}).first().click();
     const dialog=page.getByRole("dialog",{name:"Продолжение исследования"});
     await dialog.waitFor();const box=await dialog.boundingBox();assert(box.y>=0&&box.y+box.height<=1101);
     assert(await dialog.evaluate(el=>el.contains(document.activeElement)));
     assert.equal(commands.length,0);
     await page.keyboard.press("Escape");await dialog.waitFor({state:"detached"});
     await page.getByRole("button",{name:"Продолжить исследование",exact:true}).first().click();
     await page.getByRole("button",{name:"Подтвердить продолжение",exact:true}).click();
     await page.getByRole("button",{name:"Перейти к исследованию",exact:true}).waitFor();
     assert.equal(commands.length,1);
     await page.keyboard.press("Escape");
     await page.getByRole("dialog",{name:"Исследование готово"}).waitFor({state:"detached"});
     await page.getByRole("button",{name:"Удалить исследование",exact:true}).first().click();
     await page.getByRole("button",{name:"Подтвердить удаление",exact:true}).click();
     await page.getByRole("dialog",{name:"Удаление исследования"}).getByText("Исследование удалено. Список обновлён.",{exact:true}).waitFor();
     await page.getByRole("dialog",{name:"Удаление исследования"}).getByRole("button",{name:"Закрыть",exact:true}).click();
     await page.getByText(baseRow.run_id,{exact:true}).waitFor({state:"detached"});
     assert.equal(commands.length,2);
    }
    assert.deepEqual(errors,[]);
    if(width===1440&&theme==="dark") await page.screenshot({path:path.join(root,"scripts/pa08/protocols/"+shell+"-admin.png"),fullPage:true});
    cases.push({shell,width,theme,passed:true});console.log(JSON.stringify({shell,width,theme,passed:true}));await context.close();
   }
   for(const role of ["external_user","internal_analyst"]){
    const context=await browser.newContext(),page=await context.newPage();let privateReads=0;
    await page.route("**/api/v1/**",async route=>{
     const p=new URL(route.request().url()).pathname;
     if(p.startsWith("/api/v1/personal-account")) privateReads++;
     await route.fulfill({status:p==="/api/v1/auth/me"?200:404,contentType:"application/json",body:JSON.stringify(p==="/api/v1/auth/me"?{...fixture.session,role}: {})});
    });
    await page.goto("http://127.0.0.1:"+port+"/admin/research");
    await page.getByRole("heading",{name:"Доступ закрыт"}).waitFor();
    assert.equal(privateReads,0);cases.push({shell,role,passed:true});await context.close();
   }
  }
  fs.writeFileSync(path.join(root,"scripts/pa08/protocols/browser.json"),JSON.stringify({passed:true,synthetic_first_party:true,native_authority_separate:true,cases},null,2)+"\n");
  console.log(JSON.stringify({passed:true,cases:cases.length}));
 }finally{for(const child of servers)child.kill("SIGTERM");await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

const $=(s,r=document)=>r.querySelector(s), esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const api=async(p,b)=>{const r=await fetch(p,b===undefined?{}:{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(b)});return r.json()};
const J=o=>JSON.stringify(o,null,2);
const S={stage:"pick",scenarios:[],sel:null,scen:null,run:null,events:[],steps:[],summary:null,picked:null,since:0,showDisc:false,auto:false,free:false,sub:null};
const ORDER=["principal:nidhi","principal:tapti","principal:kaveri","hotel:deccan","hotel:eastern","operator","nidhi","tapti","kaveri","registry","deccan","eastern","crm","sms"];
const NAME={nidhi:"CM-A Nidhi",tapti:"CM Tapti",kaveri:"CM-B Kaveri",registry:"Registry",deccan:"Hotel (Deccan)",eastern:"Eastern Travel",crm:"CRM processor",sms:"SMS processor",operator:"Operator"};
const world=()=>(S.scenarios.find(x=>x.id===S.sel)||{}).world||{};
const nm=l=>{const w=world(),f=w.fiduciary||{},t=w.transferee||{};
  if(l.startsWith("principal:"))return "Principal app";if(l==="hotel:eastern")return t.name?t.name.split(" ")[0]+" desk":"Transferee desk";if(l.startsWith("hotel:"))return f.desk||"Hotel desk";
  if(l==="deccan"&&f.name)return f.name.split(" ").slice(0,2).join(" ");if(l==="eastern"&&t.name)return t.name.split(" ").slice(0,2).join(" ");return NAME[l]||l};

/* ================= guided frame: Scenario > Brief > Walk > Verify > Explore ================= */
const STAGES=[["pick","1 Scenario"],["brief","2 Brief"],["walk","3 Walk"],["verify","4 Verify"],["explore","5 Explore"]];
const ROLES={cm_a:["Principal's Consent Manager (CM-A)","Holds the principal's identity, handle and consent records. Signs every consent event. Never holds personal data."],
  cm_b:["Fiduciary's Consent Manager (CM-B)","Finds the right Consent Manager through the registry, relays messages and signs an attestation for each hop. Keeps nothing after delivery."],
  fid:["Data Fiduciary","Asks for consent, holds the personal data and acts on the consent. Stops and erases on withdrawal, then signs a receipt."],
  proc:["Data Processors","Hold copies of data under an opaque token. Erase on the fiduciary's order and return a signed acknowledgement."],
  reg:["Registry","A signed public list of Consent Managers and their keys. Never in the message path."]};
async function init(){
  const d=await api("/api/scenarios");S.scenarios=d.scenarios;$("#banner").textContent=d.disclaimer;
  $("#tabs").onclick=e=>{const k=e.target.dataset.k;if(!k||e.target.disabled)return;go(k)};
  const q=new URLSearchParams(location.search);
  if(q.get("run")){const d=await api("/api/runs/"+q.get("run"));S.sel=d.summary.scenario;await loadScen();S.run=d.summary.id;S.summary=d.summary;S.steps=d.steps;S.events=d.events;S.since=0;S.picked=+q.get("pick")||null;go(q.get("stage")||"walk");if(S.picked)inspect();return}
  if(q.get("s")){S.sel=q.get("s");await loadScen();go(q.get("stage")||"brief");return}
  go(q.get("tab")==="coverage"||q.get("tab")==="parties"||q.get("tab")==="principal"||q.get("tab")==="play"?"explore":"pick");if(q.get("tab")){S.sub=q.get("tab")==="coverage"?"cov":q.get("tab");go("explore")}
}
async function loadScen(){S.scen=await api("/api/scenarios/"+S.sel)}
function sessionLive(){return !!S.run}
function go(stage){
  clearInterval(S.poll);S.stage=stage;
  $("#tabs").innerHTML=STAGES.map(([k,v])=>{const off=(k==="brief"&&!S.sel)||(k==="walk"&&!S.run)||(k==="verify"&&!S.run);return `<button data-k="${k}" class="${k===stage?"on":""}" ${off?"disabled":""}>${v}</button>`}).join("")+
    (S.run?`<button data-k="pick" class="s" id="startover" title="Ends this session and deletes its state">Start over</button>`:"");
  $("#main").innerHTML=`<div id="sub"></div><div id="body"></div>`;
  ({pick:vPick,brief:vBrief,walk:vWalk,verify:vVerify,explore:vExplore})[stage]();
  const r=S.summary;$("#runstate").textContent=r&&S.run?`${r.title} · ${r.status}${r.result?" · "+r.result:""}`:"";
}
/* ---- 1 pick ---- */
function vPick(){
  const groups={};S.scenarios.forEach(s=>(groups[s.industry?"~"+s.industry:s.tier]??=[]).push(s));
  const keys=Object.keys(groups).sort((a,b)=>(a==="core"?-1:a[0]==="~"?1:0)-(b==="core"?-1:b[0]==="~"?1:0)||a.localeCompare(b));
  const title=t=>t==="core"?"Core protocol":t[0]==="~"?"Industry: "+t.slice(1):"Extension pack: "+t;
  $("#body").innerHTML=`<div class="card" style="margin-bottom:14px"><b>Pick a scenario.</b> You will get a short brief of who is involved, then step through it with real parties running on this machine. You can verify what happened at any point.
   ${S.run?`<div style="margin-top:6px" class="skip">A session is running (${esc(S.summary?.title||"")}). Starting another deletes its state.</div>`:""}</div>`+
   keys.map(k=>`<h3 style="margin:16px 0 6px;color:var(--mute);font-size:12px;text-transform:uppercase">${esc(title(k))}</h3><div class="cards">${groups[k].map(s=>`<div class="pcard" data-id="${s.id}"><b>${s.id}</b> ${esc(s.title)}<div class="g">${esc(s.goal)}</div><div>${s.tags.filter(t=>t!==s.industry).map(t=>`<span class="tag">${esc(t)}</span>`).join("")}<span class="tag">${s.steps} step${s.steps===1?"":"s"}</span></div></div>`).join("")}</div>`).join("");
  $("#body").onclick=async e=>{const c=e.target.closest(".pcard");if(!c)return;S.sel=c.dataset.id;await loadScen();go("brief")};
}
/* ---- 2 brief ---- */
function vBrief(){
  const sc=S.scen,w=sc.world||{},f=w.fiduciary||{},t=w.transferee||{},c=sc.cast||{};
  const fidName=f.name||"Deccan Grand Hotels Pvt Ltd",row=(who,name,role,extra)=>`<tr><td><b>${esc(who)}</b><br><small>${esc(name||"")}</small></td><td>${esc(role)}${extra?`<div style="color:var(--mute);font-size:12px">${extra}</div>`:""}</td></tr>`;
  const cmn=k=>NAME[k]||k;
  const rows=[row("Principal",c.principal?c.principal[0].toUpperCase()+c.principal.slice(1):"A guest","The person whose data it is. Decides on the consent app.","Synthetic person. Nothing real."),
    row(ROLES.cm_a[0],cmn(c.cm_a||"nidhi"),ROLES.cm_a[1]),row(ROLES.cm_b[0],cmn(c.cm_b||"kaveri"),ROLES.cm_b[1]),
    row(ROLES.fid[0],fidName,ROLES.fid[1]),...(t.name?[row("Transferee fiduciary",t.name,"Receives data from the source with the principal's consent.")]:[]),
    ...((c.processors||[]).length?[row(ROLES.proc[0],(c.processors||[]).map(cmn).join(", "),ROLES.proc[1])]:[]),row(ROLES.reg[0],"Registry",ROLES.reg[1])];
  const tour=sc.steps.map((s,i)=>`<li><b>${esc(s.title)}</b><div style="color:var(--mute)">${esc(s.narrate)}</div></li>`).join("");
  $("#body").innerHTML=`<div class="cols"><div class="card"><h3>${sc.id}</h3><div style="font-size:18px;font-weight:600">${esc(sc.title)}</div><p>${esc(sc.goal)}</p>
   <div>${(sc.tags||[]).map(x=>`<span class="tag">${esc(x)}</span>`).join("")}${(sc.requirements||[]).map(r=>`<span class="tag">${r}</span>`).join("")}</div>
   <h3 style="margin-top:14px">The journey (${sc.steps.length} step${sc.steps.length===1?"":"s"})</h3><ol style="padding-left:18px">${tour}</ol>
   <div style="margin-top:12px;display:flex;gap:8px;flex-wrap:wrap"><button class="p" id="begin">Begin: step through</button><button class="s" id="auto">Auto-play</button><button class="s" id="back">Choose another</button></div><div id="bmsg" style="color:var(--mute);margin-top:6px">Real parties start on this machine (about 3 seconds). Starting deletes any earlier session.</div></div>
   <div class="card"><h3>Who is involved</h3><table>${rows.join("")}</table></div></div>`;
  $("#begin").onclick=()=>begin("step");$("#auto").onclick=()=>begin("play");$("#back").onclick=()=>go("pick");
}
async function begin(mode){
  $("#bmsg").textContent="Starting a fresh world…";S.events=[];S.steps=[];S.since=0;S.picked=null;S.auto=mode==="play";S.rtab="phone";S.awaiting=null;S.lastAw=null;S.rsig=null;
  const d=await api("/api/runs",{scenario:S.sel,mode:S.auto?"play":"step"});S.run=d.summary.id;S.summary=d.summary;S.steps=d.steps;S.free=false;go("walk");
}
/* ---- 3 walk ---- */
function vWalk(){
  S.rtab=S.rtab||"phone";
  $("#body").innerHTML=`<div class="grid2"><div><div class="card" id="head"></div><div class="card" id="diag" style="margin-top:14px;overflow:auto"></div><div id="steps"></div></div>
   <div class="card" style="padding:0"><div class="rtabs" id="rtabs"></div><div id="rbody" style="padding:12px"></div></div></div>`;
  renderHead();renderRun();renderRight(true);S.poll=setInterval(pollRun,700);pollRun();
}
function renderRight(force){
  const t=[["phone","Principal's phone"],["desk",(world().fiduciary||{}).desk||"Hotel desk"],["insp","Inspector"]];
  $("#rtabs").innerHTML=t.map(([k,v])=>`<button data-k="${k}" class="${S.rtab===k?"on":""}">${v}${k==="phone"&&S.awaiting?` <span class="dot"></span>`:""}</button>`).join("");
  $("#rtabs").onclick=e=>{const k=e.target.closest("button")?.dataset.k;if(k){S.rtab=k;S.rsig=null;renderRight(true)}};
  if(S.rtab==="insp"){$("#rbody").innerHTML=`<div id="insp"><h3>Inspector</h3><div style="color:var(--mute)">Select a message in the diagram to see its payload, signature and rules.</div></div>`;if(S.picked)inspect();return}
  (S.rtab==="phone"?renderPhone:renderDesk)(force);
}
const scenAlias=()=>(S.scen?.cast||{}).principal||"rohan",scenCm=()=>(S.scen?.cast||{}).cm_a||"nidhi";
async function renderPhone(force){
  if(S.awaiting)S.lastAw=S.awaiting;const alias=S.awaiting?.alias||S.lastAw?.alias||scenAlias(),cm=S.awaiting?.cm||S.lastAw?.cm||scenCm(),d=await api(`/api/principal?alias=${alias}&cm=${cm}`);
  if(S.rtab!=="phone")return;const aw=S.awaiting,sig=J([d,aw]);if(!force&&sig===S.rsig)return;S.rsig=sig;
  const sug=aw?.kind==="decide"?aw.suggest:null;
  const inbox=d.inbox.map(r=>{const mine=sug&&aw.request_id===r.request_id;return `<div class="req ${mine?"mine":""}"><b>${esc(r.fiduciary.name)}</b> asks for:${r.purposes.map(p=>`<div><label><input type="checkbox" data-p="${p.purpose_code}" ${p.required||(mine&&sug.grants[p.purpose_code])?"checked":""} ${p.required?"disabled":""}> ${esc(p.description)} ${p.required?"<small>(required)</small>":""}</label></div>`).join("")}
     <div style="font-size:12px;color:var(--mute);margin-top:6px">Notice: ${esc(r.notice?.document?.text||"privacy notice")}${r.notice?.document?.withdrawal_url?`<br>Withdraw any time: ${esc(r.notice.document.withdrawal_url)}`:""}</div>
     ${mine?`<div class="hint">The scenario is waiting for you. Suggested: ${sug.decline?"decline":"approve"}${sug.decline?"":", "+(Object.entries(sug.grants).map(([k,v])=>`${v?"grant":"refuse"} ${k}`).join(", ")||"required purposes only")}. The scenario's checks assume this; choose differently and some may fail.</div>`:""}
     <div class="row"><button class="p ap" data-r="${r.request_id}">Approve</button><button class="s dn" data-r="${r.request_id}">Decline</button>${mine?`<button class="s dfm" data-r="${r.request_id}">Decide for me</button>`:""}</div></div>`}).join("");
  const act=d.consents.find(c=>c.status==="ACTIVE");
  const cons=d.consents.map(c=>{const wd=aw?.kind==="withdraw"&&aw.artefact_id===c.artefact_id;return `<div class="req ${wd?"mine":""}"><b>${esc(c.fiduciary)}</b> <span class="badge ${c.status}">${c.status}</span>${c.purposes.map(p=>`<div style="font-size:12px">${p.granted?"✓":"✗"} ${esc(p.description)}</div>`).join("")}
     ${c.erasure_status?`<div style="font-size:12px;margin-top:4px">Erasure: ${esc(c.erasure_status)}</div>`:""}
     ${wd?`<div class="hint">The scenario is waiting for you to withdraw.</div>`:""}
     ${c.status==="ACTIVE"?`<div class="row"><button class="s wd" data-a="${c.artefact_id}">Withdraw all</button>${wd?`<button class="s wdm" data-a="${c.artefact_id}">Do it for me</button>`:""}</div>`:""}</div>`}).join("");
  const rts=d.rights.map(r=>`<div style="font-size:12px;margin:3px 0"><b>${r.type}</b> ${esc(r.category_code)}: ${r.history.map((h,i)=>`<span class="${i===r.history.length-1?"cur":""}">${h}</span>`).join(" › ")}</div>`).join("");
  $("#rbody").innerHTML=`<div class="phone2"><h4>Consent app · ${esc(d.handle)}</h4>${inbox||`<div style="color:var(--mute);margin:6px 0">No requests waiting.</div>`}<b>My consents</b>${cons||`<div style="color:var(--mute);margin:6px 0">None yet.</div>`}
   ${d.denials?`<div style="font-size:12px;color:var(--mute)">${d.denials} declined request(s) kept as signed notices.</div>`:""}
   <b>My rights</b><div class="rights"><button class="s rg" data-t="grievance" ${act?"":"disabled"}>File a grievance</button><button class="s rg" data-t="correct" ${act?"":"disabled"}>Correct my email</button><button class="s rg" data-t="access">Request my record</button><button class="s rg" data-t="nominee" ${act?"":"disabled"}>Nominee withdraws</button></div><div id="rmsg" style="font-size:12px;color:var(--mute)"></div>${rts?`<div style="margin-top:6px"><b style="font-size:12px">My requests</b>${rts}</div>`:""}</div>`;
  const refresh=()=>{S.rsig=null;setTimeout(()=>{if(S.stage==="walk")renderRight(true)},1500)};
  const decide=async(rid,decline,useSug)=>{const g={};document.querySelectorAll(".req.mine input[data-p],.req input[data-p]").forEach(i=>{});const box=document.querySelector(`[data-r="${rid}"]`).closest(".req");box.querySelectorAll("input[data-p]").forEach(i=>g[i.dataset.p]=i.checked);
    await api("/api/principal/act",{run:S.run,kind:"decide",cm,request_id:rid,grants:useSug?sug.grants:g,decline:decline||(useSug&&sug.decline)});refresh()};
  document.querySelectorAll(".ap").forEach(b=>b.onclick=()=>decide(b.dataset.r,false,false));document.querySelectorAll(".dn").forEach(b=>b.onclick=()=>decide(b.dataset.r,true,false));
  document.querySelectorAll(".dfm").forEach(b=>b.onclick=()=>decide(b.dataset.r,false,true));
  document.querySelectorAll(".wd,.wdm").forEach(b=>b.onclick=async()=>{await api("/api/principal/act",{run:S.run,kind:"withdraw",cm,artefact_id:b.dataset.a});refresh()});
  const portal=(path,body,label)=>api("/api/call",{actor:"deccan",method:"POST",path,body,label:`${(world().fiduciary||{}).desk||"Hotel desk"}: ${label}`});
  document.querySelectorAll(".rg").forEach(b=>b.onclick=async()=>{const t=b.dataset.t,m=$("#rmsg");m.textContent="working…";
    if(t==="grievance"){const r=await portal("/ops/rights-record",{artefact_id:act.artefact_id,type:"GRIEVANCE",category_code:"DATA_ACCURACY"},"grievance received");m.textContent=r.status<300?"Grievance filed. Follow it below; the "+((world().fiduciary||{}).desk||"hotel desk")+" panel moves it along.":"Refused: "+J(r.body)}
    if(t==="correct"){const v=prompt("New email address (it goes only to the fiduciary, never through a Consent Manager)","new.address@example.com");if(!v){m.textContent="";return}const r=await portal("/ops/correct",{artefact_id:act.artefact_id,fields:[{field_code:"EMAIL",value:v}]},"correct the email address");m.textContent=r.status<300?"Corrected at the processor. The Consent Managers saw only that a correction happened.":"Refused: "+J(r.body)}
    if(t==="access"){const r=await api("/api/call",{actor:cm,method:"GET",path:`/admin/export?alias=${alias}`,label:"Principal's app: request my record"});m.textContent=r.status<300?`Your record: ${r.body.bundles.length} consent(s), ${r.body.denials.length} denial(s), ${r.body.rights_records.length} rights record(s). It verifies offline; check it on the Verify stage. It holds none of your data: that stays with the fiduciary.`:"Refused"}
    if(t==="nominee"){const r=await portal("/ops/withdraw",{artefact_id:act.artefact_id,acted_by:{role:"NOMINEE",ref:"act_8d2b4e6f0a17"}},"a nominee withdraws");m.textContent=r.status<300?"Your nominee's request was relayed. The Consent Manager signs the withdrawal and records who acted, as an opaque reference.":"Refused: "+J(r.body)}
    refresh()});
}
async function renderDesk(force){
  const alias=scenAlias(),cm=scenCm(),d=await api(`/api/principal?alias=${alias}&cm=${cm}`);if(S.rtab!=="desk")return;
  const c=d.consents[d.consents.length-1];let ac=null;if(c)ac=await api("/api/call",{actor:"deccan",method:"GET",path:`/ops/activities?artefact_id=${c.artefact_id}`,quiet:true});
  const sig=J([c,ac,d.rights]);if(!force&&sig===S.rsig)return;S.rsig=sig;
  const acts=ac&&ac.status===200?ac.body:null,open=d.rights.filter(r=>!["COMPLETED","REJECTED"].includes(r.status));
  $("#rbody").innerHTML=`<h3>${esc((world().fiduciary||{}).name||"Data fiduciary")}</h3>${!c?`<div style="color:var(--mute)">No consent has reached the fiduciary yet.</div>`:`
   <div style="font-size:12px;color:var(--mute)">Consent ${esc(c.artefact_id.slice(0,22))}… · ${c.status}</div><b>What the fiduciary does with the data</b>
   ${acts?acts.activities.map(a=>`<div class="act ${a.permitted?"ok":"no"}"><div><b>${esc(a.label)}</b><div style="font-size:12px;color:var(--mute)">purpose ${esc(a.purpose_code)}: ${a.permitted?"permitted":"blocked"} — ${esc(a.reason)}</div></div><button class="s ra" data-c="${a.code}">Try it</button></div>`).join(""):""}
   <div id="amsg" style="margin:6px 0;font-size:13px"></div>${acts&&acts.log.length?`<b style="font-size:12px">Activity log</b>${acts.log.slice(-6).reverse().map(l=>`<div style="font-size:12px"><span class="${l.outcome==="ALLOWED"?"pass":"fail"}">${l.outcome}</span> ${esc(l.activity)} — ${esc(l.reason)}</div>`).join("")}`:""}
   ${open.length?`<b style="margin-top:8px;display:block">Open rights requests</b>${open.map(r=>`<div style="font-size:13px;margin:4px 0">${r.type} ${esc(r.category_code)}: ${r.status} <button class="s rs" data-r="${r.record_id}" data-a="${r.artefact_id}" data-s="IN_PROGRESS">In progress</button> <button class="s rs" data-r="${r.record_id}" data-a="${r.artefact_id}" data-s="COMPLETED">Complete</button> <button class="s rs" data-r="${r.record_id}" data-a="${r.artefact_id}" data-s="REJECTED">Reject</button></div>`).join("")}`:""}`}`;
  document.querySelectorAll(".ra").forEach(b=>b.onclick=async()=>{const r=await api("/api/call",{actor:"deccan",method:"POST",path:"/ops/activity",body:{artefact_id:c.artefact_id,activity:b.dataset.c},label:`${(world().fiduciary||{}).desk||"Hotel desk"}: try "${b.dataset.c}"`});$("#amsg").innerHTML=`<span class="${r.body.outcome==="ALLOWED"?"pass":"fail"}"><b>${r.body.outcome}</b></span> ${esc(r.body.reason)}`;setTimeout(()=>{S.rsig=null;renderDesk(true)},1500)});
  document.querySelectorAll(".rs").forEach(b=>b.onclick=async()=>{await api("/api/call",{actor:"deccan",method:"POST",path:"/ops/rights-record",body:{artefact_id:b.dataset.a,record_id:b.dataset.r,status:b.dataset.s},label:`${(world().fiduciary||{}).desk||"Hotel desk"}: grievance ${b.dataset.s}`});setTimeout(()=>{S.rsig=null;renderDesk(true)},1500)});
}
function renderHead(){
  const h=$("#head");if(!h||!S.scen)return;const r=S.summary||{},st=r.status,done=!!r.result,n=S.scen.steps.length,cur=Math.max(0,(r.cur??-1)+(st==="waiting"?1:0)),aw=S.awaiting;
  h.innerHTML=`<h3>${S.scen.id} · ${esc(S.scen.title)}</h3>
   <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
   <button class="p" id="next" ${st==="waiting"?"":"disabled"}>${st==="waiting"?`Next: step ${Math.min(cur+1,n)} of ${n}`:done?"Finished":aw?"Waiting for you…":"Running…"}</button>
   <button class="s" id="playall" ${st==="waiting"||aw?"":"disabled"} title="Let the script make the principal's decisions from here">Play to the end</button>
   <button class="s" id="vnow">${done?"Verify what happened":"Verify now"}</button>
   <button class="s" id="restart">Restart</button><button class="s" id="exp">Export run</button>
   <label style="margin-left:8px"><input type="checkbox" id="disc" ${S.showDisc?"checked":""}> show discovery lookups</label></div>
   <div id="res" style="margin-top:6px">${done?`<b class="${r.result==="PASS"?"pass":"fail"}">${r.result}</b> · ${r.passed} checks passed, ${r.failed} failed.${r.result==="FAIL"&&S.deviated?` <span class="skip">You chose differently from the suggestion, which the checks assume.</span>`:""} <a href="#" id="tov">Verify the records →</a>`:aw?`<b class="skip">The scenario is waiting for your decision on the phone →</b>`:st==="waiting"?"Press Next to run the next step.":st==="running"?"running…":"starting the parties…"}</div>`;
  $("#next").onclick=async()=>{await api(`/api/runs/${S.run}/next`,{})};
  $("#playall").onclick=async()=>{S.auto=true;await api(`/api/runs/${S.run}/auto`,{});if(S.summary.status==="waiting")await api(`/api/runs/${S.run}/next`,{})};
  $("#vnow").onclick=()=>go("verify");$("#restart").onclick=()=>begin(S.auto?"play":"step");$("#disc").onchange=e=>{S.showDisc=e.target.checked;renderRun()};
  $("#exp").onclick=async()=>{const d=await api(`/api/runs/${S.run}/export`);const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([J(d)],{type:"application/json"}));a.download=`${S.sel}-run.json`;a.click()};
  const tv=$("#tov");if(tv)tv.onclick=e=>{e.preventDefault();go("verify")};
}
async function pollRun(){
  if(!S.run||S.stage!=="walk")return;const d=await api(`/api/runs/${S.run}?since=${S.since}`);
  S.summary=d.summary;S.steps=d.steps;S.deviated=d.deviated;d.events.forEach(e=>{S.events.push(e);S.since=Math.max(S.since,e.seq)});
  const prev=S.awaiting?.key;S.awaiting=d.awaiting;
  if(S.awaiting&&S.awaiting.key!==prev&&S.rtab!=="phone"){S.rtab="phone";S.rsig=null}
  if(S.auto&&S.summary.status==="waiting")await api(`/api/runs/${S.run}/next`,{});
  renderHead();renderRun();renderRight(false);$("#runstate").textContent=`${S.summary.title} · ${S.summary.status}${S.summary.result?" · "+S.summary.result:""}`;
}
/* ---- 4 verify (from the live state) ---- */
async function vVerify(){
  $("#body").innerHTML=`<div class="card">Verifying the records the parties hold right now…</div>`;
  const d=await api("/api/session/verify");if(S.stage!=="verify")return;
  if(d.error){$("#body").innerHTML=`<div class="card">${esc(d.error)}</div>`;return}
  const r=S.summary||{},partial=r.status&&!r.result;
  const stage=x=>`<div class="vstage ${x.reached?(x.ok?"ok":"bad"):"na"}"><span class="vmark">${x.reached?(x.ok?"✓":"✗"):"–"}</span><div><b>${esc(x.name)}</b>
     <div style="color:var(--mute);font-size:12px">${x.reached?`${x.rows} check${x.rows===1?"":"s"}`:"not reached in this session"} ${x.ids.map(i=>`<span class="tag">${i}</span>`).join("")}</div>
     ${x.failed.map(f=>`<div class="fail" style="font-size:12px">${esc(f.id)}: ${esc(f.msg)}</div>`).join("")}</div></div>`;
  $("#body").innerHTML=`<div class="cols"><div><div class="card"><h3>Verification of this session</h3>
   <p>The offline verifier checks every consent artefact the Consent Managers hold, using only the keys inside each bundle. ${partial?`<b class="skip">The scenario is not finished (step ${Math.max(0,(r.cur??0)+1)}): this is what exists so far.</b>`:""}</p>
   <div class="vsum ${d.ok?"ok":"bad"}">${d.ok?"All stages reached so far verify":"Something failed verification"}</div>${d.stages.map(stage).join("")}
   <p style="color:var(--mute);font-size:12px">Verification shows each record is well-formed, correctly signed and consistent with the others. It does not prove the parties acted correctly, or that a legal duty is met.</p></div></div>
   <div><div class="card"><h3>Records checked</h3>${d.artefacts.length?`<table>${d.artefacts.map(a=>a.error?`<tr><td>${esc(a.artefact_id.slice(0,18))}…</td><td class="fail">${esc(a.error)}</td></tr>`:`<tr><td><b>${esc(a.fiduciary)}</b><br><small>${esc(a.artefact_id.slice(0,22))}… · ${a.events.join(" › ")}</small></td><td class="${a.ok?"pass":"fail"}">${a.ok?"verified":"failed"}<br><small>${a.rows} checks</small></td><td><button class="s tam" data-b="${a.bundle}">Tamper, then verify</button></td></tr>`).join("")}</table><div id="tres"></div>`:`<div style="color:var(--mute)">No consent artefact exists in this session yet. In an attack or refusal scenario that is the correct outcome: nothing was signed or stored. The evidence is the refusals in the walk.</div>`}</div>
   <div class="card" style="margin-top:14px"><h3>What next?</h3><div style="display:flex;gap:8px;flex-wrap:wrap"><button class="s" id="bw">Back to the walk</button><button class="s" id="re">Verify again</button><button class="s" id="ex">Explore this world</button><button class="p" id="sa">Start another scenario</button><button class="s" id="quit">Stop and exit</button></div><div id="qm" style="color:var(--mute);margin-top:6px"></div></div></div></div>`;
  $("#bw").onclick=()=>go("walk");$("#re").onclick=()=>go("verify");$("#ex").onclick=()=>{S.sub="principal";go("explore")};
  $("#sa").onclick=()=>{S.run=null;S.events=[];S.steps=[];S.summary=null;S.sel=null;fetch("/api/session/stop",{method:"POST",headers:{"content-type":"application/json"},body:"{}"});go("pick")};
  $("#quit").onclick=async()=>{await api("/api/session/stop",{});S.run=null;$("#main").innerHTML=`<div class="card">The session and its state were deleted and the parties stopped. You can close this tab. Reload to start again.</div>`;$("#tabs").innerHTML=""};
  document.querySelectorAll(".tam").forEach(b=>b.onclick=async()=>{const r=await api("/api/verify",{run:S.run,name:b.dataset.b,tamper:true});$("#tres").innerHTML=`<div class="vsum ${r.ok?"ok":"bad"}" style="margin-top:8px">After flipping one purpose's granted flag: ${r.ok?"still verifies (unexpected)":"verification fails"}${r.failed.length?" · broken rules: "+r.failed.map(x=>`<span class="tag">${x}</span>`).join(""):""}</div>`});
}
/* ---- 5 explore: the same world, free-form ---- */
const SUBS=[["principal","Principal screen"],["parties","Parties"],["play","Playground"],["bundle","Verify a bundle"],["cov","Coverage"]];
function vExplore(){
  S.sub=S.sub||"principal";$("#sub").innerHTML=`<div class="subnav">${SUBS.map(([k,v])=>`<button data-k="${k}" class="${S.sub===k?"on":""}">${v}</button>`).join("")}<span style="color:var(--mute);margin-left:auto;font-size:12px">${S.run?"Acting on the world of your current session.":"No session: a fresh free-play world will start."}</span></div>`;
  $("#sub").onclick=e=>{const k=e.target.dataset.k;if(k){clearInterval(S.poll);S.sub=k;vExplore()}};
  ({principal:vPrin,parties:vParties,play:vPlay,bundle:vBundle,cov:vCov})[S.sub]();
}
function renderRun(){
  const st=$("#steps");if(!st)return;
  st.innerHTML=S.steps.map(s=>`<div class="card step ${s.status}" style="margin-top:10px"><b>${esc(s.title)}</b><div class="nar">${esc(s.narrate)}</div>
   ${s.checks.map(c=>`<div class="chk"><span class="${c.ok?"pass":"fail"}">${c.ok?"✓":"✗"}</span> ${esc(c.msg)} <code>${(c.req||[]).join(" ")}</code></div>`).join("")}
   ${s.error?`<div class="fail">${esc(s.error)}</div>`:""}${s.status!=="pending"&&s.notice?`<div class="notice">${esc(s.notice)}</div>`:""}</div>`).join("");
  drawDiagram();
}
function drawDiagram(){
  const d=$("#diag");if(!d)return;
  const evs=S.events.filter(e=>(S.showDisc||e.kind!=="discovery")).sort((a,b)=>a.t0-b.t0);
  if(!evs.length){d.innerHTML=`<h3>Message sequence</h3><div style="color:var(--mute)">No messages yet.</div>`;return}
  const used=new Set();evs.forEach(e=>{used.add(e.from);used.add(e.to)});
  const lanes=ORDER.filter(l=>used.has(l)).concat([...used].filter(l=>!ORDER.includes(l)));
  const W=110,X=l=>60+lanes.indexOf(l)*W,H=40,top=56,total=top+evs.length*H+20,w=lanes.length*W+80;
  let g=lanes.map(l=>`<text x="${X(l)}" y="18" text-anchor="middle" style="font-weight:600">${esc(nm(l))}</text><text x="${X(l)}" y="32" text-anchor="middle" class="mute">${l.includes(":")?"":""}</text><line class="life" x1="${X(l)}" x2="${X(l)}" y1="40" y2="${total}"/>`).join("");
  evs.forEach((e,i)=>{
    const y=top+i*H,a=X(e.from),b=X(e.to),ok=e.status>0&&e.status<400,col=e.kind==="app"?"var(--acc)":ok?"var(--ok)":"var(--bad)",sel=S.picked===e.seq;
    const lbl=e.label||`${e.method} ${(e.url||"").split("?")[0].replace("/dpdp/v1","")}`,x2=a===b?a+40:b;
    g+=`<g class="arrow" data-s="${e.seq}">${sel?`<rect class="sel" x="0" y="${y-16}" width="${w}" height="${H-4}"/>`:""}
      <line x1="${a}" y1="${y}" x2="${x2}" y2="${y}" stroke="${col}" stroke-width="1.6" marker-end="url(#ah)"/>
      <text x="${(a+x2)/2}" y="${y-5}" text-anchor="middle">${esc(lbl.length>46?lbl.slice(0,45)+"…":lbl)}</text>
      <text x="${(a+x2)/2}" y="${y+12}" text-anchor="middle" class="mute">${e.status?e.status:"no response"}${(e.resp&&e.resp.error)?" "+esc(e.resp.error):""}</text><rect x="0" y="${y-16}" width="${w}" height="${H-4}" fill="transparent"/></g>`;
  });
  d.innerHTML=`<h3>Message sequence</h3><svg width="${w}" height="${total}" viewBox="0 0 ${w} ${total}"><defs><marker id="ah" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="context-stroke"/></marker></defs>${g}</svg>`;
  d.querySelector("svg").onclick=e=>{const el=e.target.closest(".arrow");if(el){S.picked=+el.dataset.s;S.rtab="insp";S.rsig=null;renderRight(true);drawDiagram()}};
  if(S.summary&&S.summary.status==="running")d.scrollTop=d.scrollHeight;
}
function jwsIn(o){const out=[];(function w(x){if(typeof x==="string"){if(/^eyJ[\w-]+\.[\w-]+\.[\w-]*$/.test(x))out.push(x)}else if(x&&typeof x==="object")Object.values(x).forEach(w)})(o);return [...new Set(out)]}
async function inspect(){
  const e=S.events.find(x=>x.seq===S.picked),p=$("#insp");if(!e||!p)return;
  const jws=[...jwsIn(e.req),...jwsIn(e.resp)];
  p.innerHTML=`<h3>Inspector</h3><div><b>${esc(e.method)} ${esc(e.url)}</b></div><div style="color:var(--mute)">${esc(nm(e.from))} → ${esc(nm(e.to))} · ${e.status||"no response"}</div>
   ${e.rules?.length?`<div style="margin:6px 0">${e.rules.map(r=>`<span class="tag">${r}</span>`).join("")}</div>`:""}
   ${e.req_headers&&Object.keys(e.req_headers).length?`<h3>Headers</h3><pre>${esc(J(e.req_headers))}</pre>`:""}
   <h3>Request</h3><pre>${esc(J(e.req??null))}</pre><h3>Response</h3><pre>${esc(J(e.resp??null))}</pre>
   ${e.schema_name?`<button class="s" id="vs">Validate request against ${e.schema_name}</button><div id="vsr"></div>`:""}
   ${jws.length?`<h3>Signed objects</h3>${jws.map((j,i)=>`<button class="s jb" data-i="${i}">Decode #${i+1}</button> `).join("")}<div id="jv"></div>`:""}`;
  const vs=$("#vs");if(vs)vs.onclick=async()=>{const r=await api("/api/schema/validate",{schema:e.schema_name,body:e.req});$("#vsr").innerHTML=r.errors.length?`<pre class="fail">${esc(r.errors.join("\n"))}</pre>`:`<span class="pass">valid</span>`};
  p.querySelectorAll(".jb").forEach(b=>b.onclick=async()=>{const r=await api("/api/jws",{jws:jws[+b.dataset.i]});
    $("#jv").innerHTML=r.error?esc(r.error):`<div>signature: <b class="${r.signature_ok?"pass":"fail"}">${r.signature_ok?"valid":"INVALID"}</b>${r.signer?" · signed by "+esc(nm(r.signer)):""}${r.schema?` · schema ${r.schema}: ${r.schema_errors?.length?`<span class="fail">${esc(r.schema_errors[0])}</span>`:"ok"}`:""}</div><pre>${esc(J(r.header))}</pre><pre>${esc(J(r.payload))}</pre>`});
}
/* ---------- free-play world ---------- */
async function ensureFree(){if(!S.free){S.free=true;const w=await api("/api/world");if(w.up&&w.active_run){S.free=true;const r=await api("/api/runs/"+w.active_run);S.run=r.summary.id;if(r.summary.scenario==="FREE")S.summary=r.summary;return}   // keep the world as it is: after a scenario, the party view shows what it left behind
  $("#body").innerHTML=`<div class="card">Starting a fresh world…</div>`;const d=await api("/api/runs",{scenario:"FREE"});S.run=d.summary.id;S.summary=d.summary;S.events=[];S.since=0}}
const PEOPLE={rohan:{cm:"nidhi"},asha:{cm:"nidhi"},meera:{cm:"tapti"}};
async function vPrin(){
  await ensureFree();const alias=S.alias||"rohan",cm=PEOPLE[alias].cm;
  const d=await api(`/api/principal?alias=${alias}&cm=${cm}`);
  $("#body").innerHTML=`<div class="cols"><div><div class="card" style="margin-bottom:14px"><h3>Hotel desk (Deccan Grand Hotels)</h3><p>Ask a guest for consent. The request goes to the hotel's Consent Manager, is routed through the registry, and appears on the guest's screen.</p>
   <select id="who">${Object.keys(PEOPLE).map(a=>`<option ${a===alias?"selected":""}>${a}</option>`).join("")}</select> <button class="p" id="ask">Ask for check-in consent</button><div id="deskmsg" style="margin-top:6px;color:var(--mute)"></div></div>
   <div class="card"><h3>What the Consent Manager holds</h3><div style="color:var(--mute)">Identity, handle and consent records. Never the guest's data.</div><pre>${esc(J({handle:d.handle,consents:d.consents.length,denials:d.denials}))}</pre></div></div>
   <div class="phone"><h4>Consent app · ${esc(d.handle)}</h4>
   <div><b>Requests</b>${d.inbox.length?d.inbox.map(r=>`<div class="req"><b>${esc(r.fiduciary.name)}</b> asks for:${r.purposes.map(p=>`<div><label><input type="checkbox" data-p="${p.purpose_code}" ${p.required?"checked disabled":""}> ${esc(p.description)} ${p.required?"<small>(required)</small>":""}</label></div>`).join("")}
     <div style="font-size:12px;color:var(--mute);margin-top:6px">Notice: ${esc(r.notice?.document?.title||r.notice?.title||"privacy notice")}${r.notice?.document?.withdrawal_url?`<br>Withdraw any time: ${esc(r.notice.document.withdrawal_url)}`:""}</div>
     <div class="row"><button class="p ap" data-r="${r.request_id}">Approve</button><button class="s dn" data-r="${r.request_id}">Decline</button></div></div>`).join(""):`<div style="color:var(--mute);margin:8px 0">No requests waiting.</div>`}</div>
   <div><b>My consents</b>${d.consents.map(c=>`<div class="req"><b>${esc(c.fiduciary)}</b> <span class="badge ${c.status}">${c.status}</span>
     ${c.purposes.map(p=>`<div style="font-size:12px">${p.granted?"✓":"✗"} ${esc(p.description)}</div>`).join("")}
     ${c.erasure_status?`<div style="font-size:12px;margin-top:4px">Erasure: ${esc(c.erasure_status)}</div>`:""}
     ${c.status==="ACTIVE"?`<div class="row"><button class="s wd" data-a="${c.artefact_id}">Withdraw</button></div>`:""}</div>`).join("")||`<div style="color:var(--mute)">None yet.</div>`}
   ${d.denials?`<div style="font-size:12px;color:var(--mute)">${d.denials} declined request(s) kept as signed notices.</div>`:""}</div></div></div>`;
  $("#who").onchange=e=>{S.alias=e.target.value;vPrin()};
  $("#ask").onclick=async()=>{$("#deskmsg").textContent="sending…";const pp=(await api("/api/call",{actor:"deccan",method:"POST",path:"/ops/checkin",body:await person(alias),label:"Hotel desk: ask for consent"}));$("#deskmsg").textContent=pp.status<300?"Request sent.":"Refused: "+J(pp.body);setTimeout(vPrin,1200)};
  document.querySelectorAll(".ap").forEach(b=>b.onclick=async()=>{const g={};b.closest(".req").querySelectorAll("input[data-p]").forEach(i=>g[i.dataset.p]=i.checked);await api("/api/call",{actor:cm,method:"POST",path:"/admin/respond",body:{request_id:b.dataset.r,grants:g},label:"Principal's app: approve"});setTimeout(vPrin,1500)});
  document.querySelectorAll(".dn").forEach(b=>b.onclick=async()=>{await api("/api/call",{actor:cm,method:"POST",path:"/admin/respond",body:{request_id:b.dataset.r,deny:true},label:"Principal's app: decline"});setTimeout(vPrin,1000)});
  document.querySelectorAll(".wd").forEach(b=>b.onclick=async()=>{await api("/api/call",{actor:cm,method:"POST",path:"/admin/withdraw",body:{artefact_id:b.dataset.a},label:"Principal's app: withdraw consent"});setTimeout(vPrin,2500)});
  S.poll=setInterval(()=>{if(!document.activeElement||document.activeElement.tagName==="BODY")vPrin()},4000);
}
async function person(alias){const d=await api(`/api/principal?alias=${alias}&cm=${PEOPLE[alias].cm}`);return {...d.person,handle:d.handle}}
/* ---------- parties ---------- */
async function vParties(){
  await ensureFree();const d=await api("/api/party");
  const bad=Object.entries(d.pii_found).filter(([a,v])=>v.length&&!["deccan","eastern","crm","sms"].includes(a));
  $("#body").innerHTML=`<div class="card" style="margin-bottom:14px"><b>${bad.length?`<span class="fail">Personal data found at a Consent Manager or the registry: ${bad.map(x=>x[0]).join(", ")}</span>`:`<span class="pass">No personal data at any Consent Manager or the registry</span>`}</b>
   <span style="color:var(--mute)"> · scanned for ${d.canaries} synthetic values planted in the test people</span></div>
   <div class="cols">${Object.entries(d.states).map(([a,s])=>`<div class="card"><h3>${esc(a==="deccan"||a==="eastern"?(world()[a==="deccan"?"fiduciary":"transferee"]||{}).name||NAME[a]:NAME[a]||a)} · ${esc(s.role||"")}</h3>${s.holds?`<div><b>Holds</b></div><pre>${esc(J(s.holds))}</pre>`:""}${s.never_holds?`<div style="color:var(--mute)">Never holds: ${esc(s.never_holds.join(", "))}</div>`:""}${s.error?esc(s.error):""}</div>`).join("")}</div>`;
}
/* ---------- playground ---------- */
async function vPlay(){
  await ensureFree();const pr=(await api("/api/presets")).presets;
  $("#body").innerHTML=`<div class="cols"><div class="card"><h3>Send a message to a party</h3>
   <select id="a">${["nidhi","tapti","kaveri","deccan","eastern","crm","sms","registry"].map(x=>`<option>${x}</option>`).join("")}</select>
   <select id="m"><option>POST</option><option>GET</option></select> <input id="pa" value="/dpdp/v1/consent/request" style="width:260px">
   <div style="margin:6px 0">Start from an example: <select id="pre"><option value="">(none)</option>${pr.map(p=>`<option value="${p.name}">${p.name}</option>`).join("")}</select></div>
   <textarea id="b" rows="14">{}</textarea>
   <div style="margin-top:6px"><button class="p" id="go">Send</button> <button class="s" id="val">Validate against schema</button> <input id="sch" placeholder="schema name" style="width:150px"></div>
   <pre id="out"></pre></div>
   <div class="card"><h3>Make things go wrong</h3>
   <div style="margin-bottom:8px">Clock: <select id="ca">${["nidhi","kaveri","tapti","deccan"].map(x=>`<option>${x}</option>`).join("")}</select> offset (s) <input id="co" value="1200" size="6"> <button class="s" id="cs">Set</button></div>
   <div style="margin-bottom:8px">Fault: <select id="fa">${["nidhi","kaveri","tapti","deccan","crm","sms"].map(x=>`<option>${x}</option>`).join("")}</select> <select id="fk"><option>error</option><option>drop</option><option>delay</option></select> next <input id="fn" value="1" size="2"> calls <button class="s" id="fs">Inject</button></div>
   <div style="margin-bottom:8px">Processor: <select id="pa2"><option>crm</option><option>sms</option></select> <select id="pm"><option>normal</option><option>flaky</option><option>slow</option><option>bad_ack</option></select> <button class="s" id="ps">Set</button></div>
   <div style="margin-bottom:8px">Registry: <select id="ra">${["nidhi","tapti"].map(x=>`<option>${x}</option>`).join("")}</select> <select id="rs"><option>ACTIVE</option><option>SUSPENDED</option><option>REVOKED</option></select> <button class="s" id="rb">Set</button></div>
   <div style="margin-bottom:8px">Power: <select id="da">${["deccan","crm","sms","kaveri"].map(x=>`<option>${x}</option>`).join("")}</select> <button class="s" id="dd">Take down</button> <button class="s" id="du">Bring up</button></div>
   <div id="fmsg" style="color:var(--mute)"></div></div></div>`;
  const call=async(actor,method,path,body)=>{const r=await api("/api/call",{actor,method,path,body,label:"Playground"});return r};
  $("#pre").onchange=async e=>{if(!e.target.value)return;const d=await api("/api/preset?name="+e.target.value);$("#b").value=J(d);$("#sch").value=e.target.value.split("__")[0]};
  $("#go").onclick=async()=>{let b;try{b=$("#b").value.trim()?JSON.parse($("#b").value):null}catch(x){$("#out").textContent="Not valid JSON: "+x.message;return}
    const r=await call($("#a").value,$("#m").value,$("#pa").value,$("#m").value==="GET"?null:b);$("#out").textContent=`${r.status}\n`+J(r.body)};
  $("#val").onclick=async()=>{let b;try{b=JSON.parse($("#b").value)}catch(x){$("#out").textContent="Not valid JSON: "+x.message;return}const r=await api("/api/schema/validate",{schema:$("#sch").value,body:b});$("#out").textContent=r.errors?.length?r.errors.join("\n"):r.errors?"valid":J(r)};
  const m=t=>$("#fmsg").textContent=t;
  $("#cs").onclick=async()=>{const r=await call($("#ca").value,"POST","/admin/clock",{offset:+$("#co").value});m(`clock of ${$("#ca").value}: ${r.status}`)};
  $("#fs").onclick=async()=>{const k=$("#fk").value,b={path:"/dpdp/",action:k,remaining:+$("#fn").value};if(k==="delay")b.ms=1500;const r=await call($("#fa").value,"POST","/admin/fault",b);m(`fault at ${$("#fa").value}: ${r.status}`)};
  $("#ps").onclick=async()=>{const r=await call($("#pa2").value,"POST","/admin/behaviour",{mode:$("#pm").value,n:2,ms:2000});m(`processor: ${r.status}`)};
  $("#rb").onclick=async()=>{const dom={nidhi:"nidhicm.example.in",tapti:"tapticm.example.in"}[$("#ra").value];const r=await call("registry","POST","/admin/status",{domain:dom,status:$("#rs").value});m(`registry: ${r.status}`)};
  $("#dd").onclick=async()=>{const r=await call($("#da").value,"POST","/admin/down",{down:true});m(`down: ${r.status}`)};$("#du").onclick=async()=>{const r=await call($("#da").value,"POST","/admin/down",{down:false});m(`up: ${r.status}`)};
}
/* ---------- verify ---------- */
async function vBundle(){
  const d=S.run?await api("/api/runs/"+S.run):null,names=d?d.bundle_names:[];
  $("#body").innerHTML=`<div class="cols"><div class="card"><h3>Offline verifier</h3><p>Checks an audit bundle with no server: only the keys inside it. Use a bundle captured from the last run, or paste your own.</p>
   ${names.length?`<select id="bn">${names.map(n=>`<option>${esc(n)}</option>`).join("")}</select> <button class="p" id="v1">Verify</button> <button class="s" id="v2">Tamper with the PCA, then verify</button>`:`<div style="color:var(--mute)">No bundle captured yet. Run S14 (Offline audit) on the Scenarios tab, then come back.</div>`}
   <div style="margin-top:10px">Or paste a bundle:</div><textarea id="pb" rows="8" placeholder="{ &quot;jwks&quot;: ..., &quot;pca_jws&quot;: ... }"></textarea><button class="s" id="v3">Verify pasted bundle</button></div>
   <div class="card"><h3>Result</h3><div id="vr" style="color:var(--mute)">Nothing verified yet.</div></div></div>`;
  const show=r=>{$("#vr").innerHTML=r.error?esc(r.error):`<b class="${r.ok?"pass":"fail"}">${r.ok?"Verified":"Failed"}</b>${r.tampered?" (after changing one purpose's granted flag)":""}${r.failed.length?` · broken: ${r.failed.map(x=>`<span class="tag">${x}</span>`).join("")}`:""}<table>${r.rows.map(x=>`<tr><td class="${x.ok?"pass":"fail"}">${x.ok?"✓":"✗"}</td><td><code>${x.id}</code></td><td>${esc(x.msg)}</td></tr>`).join("")}</table>`};
  const go=t=>async()=>show(await api("/api/verify",{run:S.run,name:$("#bn").value,tamper:t}));
  if($("#v1")){$("#v1").onclick=go(false);$("#v2").onclick=go(true)}
  $("#v3").onclick=async()=>{let b;try{b=JSON.parse($("#pb").value)}catch(x){return show({error:"Not valid JSON: "+x.message})}show(await api("/api/verify",{bundle:b}))};
}
/* ---------- coverage ---------- */
async function vCov(){
  const d=await api("/api/coverage"),rows=d.rows,cnt=k=>rows.filter(r=>r.status===k).length;
  const tiers=[...new Set(rows.map(r=>r.tier))].sort((a,b)=>a==="core"?-1:b==="core"?1:a.localeCompare(b));
  $("#body").innerHTML=`<div class="card" style="margin-bottom:14px">Coverage is what the runs in this session have exercised. Run scenarios to fill it in. ${d.runs} run(s) so far.</div>
   <div class="cov">${["exercised","refused","failed","not simulated","not exercised"].map(k=>`<div><b>${cnt(k)}</b><br><small>${k}</small></div>`).join("")}</div>
   ${tiers.map(t=>`<div class="card" style="margin-bottom:12px"><h3>${t==="core"?"Core":"Pack: "+esc(t)} · ${rows.filter(r=>r.tier===t&&["exercised","refused"].includes(r.status)).length} of ${rows.filter(r=>r.tier===t).length}</h3><table>${rows.filter(r=>r.tier===t).map(r=>`<tr><td><code>${r.id}</code></td><td class="s-${r.status.split(" ")[0]==="not"?"not":r.status}">${r.status}</td><td>${esc(r.text)}</td></tr>`).join("")}</table></div>`).join("")}`;
}
init();

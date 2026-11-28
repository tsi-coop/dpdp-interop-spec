// SPDX-License-Identifier: Apache-2.0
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
function go(stage){if(stage!=="walk")document.getElementById("coach")?.remove();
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
  const title=t=>t==="core"?"Core protocol":t[0]==="~"?"Industry (optional, later): "+t.slice(1):"Optional extension pack: "+t;
  $("#body").innerHTML=`<div class="card" style="margin-bottom:14px"><b>Pick a scenario.</b> You will get a short brief of who is involved, then walk through it one step at a time with real parties running on this machine. When the walk ends you can verify the records.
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
  $("#body").innerHTML=`<div class="cols"><div class="card"><h3>${sc.id}</h3><div style="font-size:18px;font-weight:600">${esc(sc.title)}</div><p>${esc(sc.goal)}</p><p style="color:var(--mute)">Two questions to keep in mind as you step through: <b>did the change reach everyone, and is there proof?</b></p>
   <div>${(sc.tags||[]).map(x=>`<span class="tag">${esc(x)}</span>`).join("")}${(sc.requirements||[]).map(r=>`<span class="tag">${r}</span>`).join("")}</div>
   <h3 style="margin-top:14px">The journey (${sc.steps.length} step${sc.steps.length===1?"":"s"})</h3><ol style="padding-left:18px">${tour}</ol>
   <div style="margin-top:12px;display:flex;gap:8px;flex-wrap:wrap"><button class="p" id="begin">Begin the walk</button><button class="s" id="back">Choose another</button></div><div id="bmsg" style="color:var(--mute);margin-top:6px">Real parties start on this machine (about 3 seconds). Starting deletes any earlier session.</div></div>
   <div class="card"><h3>Who is involved</h3><table>${rows.join("")}</table></div></div>`;
  $("#begin").onclick=()=>begin("step");$("#back").onclick=()=>go("pick");
}
async function begin(mode){
  $("#bmsg").textContent="Starting a fresh world…";S.events=[];S.steps=[];S.since=0;S.picked=null;S.dsig=null;S.narrHtml=null;S.sceneSig=null;S.auto=false;S.pos=null;S.want=null;S.answered=null;S.rtab="phone";S.awaiting=null;S.lastAw=null;S.rsig=null;
  const d=await api("/api/runs",{scenario:S.sel,mode:S.auto?"play":"step"});S.run=d.summary.id;S.summary=d.summary;S.steps=d.steps;S.free=false;go("walk");
}
/* ---- 3 walk ---- */
function vWalk(){
  $("#body").innerHTML=`<div class="two"><div class="flow"><div class="card" id="scene"></div><div class="card" id="diag"></div></div><aside class="card" id="narr"></aside></div>`;
  S.sceneSig=null;S.narrHtml=null;S.dsig=null;S.pollOnce=true;renderAll();S.poll=setInterval(pollRun,700);pollRun();
}
/* ---- flow pane: one scene per beat; the narration pane decides which ---- */
function renderRight(force){ // refresh a live scene (phone/desk) after something changed
  if(S.sceneKind==="phone"){S.rtab="phone";Promise.resolve(renderPhone(force)).then(lockScene)}else if(S.sceneKind==="desk"){S.rtab="desk";Promise.resolve(renderDesk(force)).then(lockScene)}
}
const isDesk=e=>e.kind==="app"&&(String(e.from).startsWith("hotel:")||e.from==="operator"),isPrin=e=>e.kind==="app"&&String(e.from).startsWith("principal:");
function sceneFor(){
  const P=S.pos,ov=S.over&&S.events.find(x=>x.seq===S.over);
  if(ov)return {kind:"insp",e:ov,title:"Inspector: the message you clicked"};
  if(!P)return {kind:"text",title:"Ready",html:`<div style="color:var(--mute)">The story starts at the front desk. Press <b>Start</b> in the narration pane.</div>`};
  const evs=stepEvs(P.i),st=S.steps[P.i];
  if(P.k===-1){const lanes=[...new Set(evs.flatMap(e=>[e.from,e.to]))];return {kind:"text",title:`Step ${P.i+1}: who is involved`,html:`<div style="margin:6px 0">${lanes.map(l=>`<span class="tag" style="font-size:13px;padding:3px 10px">${esc(nm(l))}</span>`).join(" ")}</div><div style="color:var(--mute)">Their messages will appear in the sequence below, one at a time.</div>`}}
  if(P.k>=evs.length){return {kind:evs.some(isPrin)?"phone":"desk",title:evs.some(isPrin)?"Principal's phone, right now":`${(world().fiduciary||{}).desk||"Hotel desk"}, right now`}}
  const e=evs[P.k];
  if(isDesk(e)&&/checkin/.test(e.url||"")){const r=e.req||{};return {kind:"html",title:(world().fiduciary||{}).desk||"Hotel desk",e,html:`<div class="phone2"><h4>Front desk · guest check-in</h4>${[["Name",r.name],["Email",r.email],["Phone",r.phone],["ID",r.id_ref],["Consent Manager handle",r.handle]].filter(x=>x[1]).map(([k,v])=>`<div style="margin:5px 0"><small style="color:var(--mute)">${k}</small><div><b>${esc(v)}</b></div></div>`).join("")}<div class="row"><button class="p chosen">✓ Check in</button></div><div class="hint" style="margin-top:10px">The desk hands the guest's handle to the hotel's system. It will now ask for consent.</div></div>`}}
  if(isPrin(e)&&/respond/.test(e.url||"")){
    const rq=evs.find(x=>/consent\/request/.test(x.url||"")&&x.to===e.to),q=rq&&rq.req;
    if(q){const g=(e.req||{}).grants||{},deny=!!(e.req||{}).deny;
      return {kind:"html",title:"Principal's phone",e,html:`<div class="phone2"><h4>Consent app · ${esc(q.handle||"")}</h4><div class="req mine"><b>${esc(q.data_fiduciary?.name||"")}</b> asks for:
       ${(q.purposes||[]).map(p=>{const on=p.required||g[p.purpose_code];return `<div><label><input type="checkbox" disabled ${on?"checked":""}> ${esc(p.description)} ${p.required?"<small>(required)</small>":on?"<small>(you chose yes)</small>":"<small>(you chose no)</small>"}</label></div>`}).join("")}
       <div style="font-size:12px;color:var(--mute);margin-top:6px">Notice: ${esc(q.notice?.document?.text||"privacy notice")}<br>Withdraw any time: ${esc(q.notice?.document?.withdrawal_url||"")}</div>
       <div class="row"><button class="p ${deny?"":"chosen"}">${deny?"":"✓ "}Accept</button><button class="s ${deny?"chosen":""}">${deny?"✓ ":""}Decline</button></div></div>
       <div class="hint">${deny?"The principal declines.":"The principal taps Accept."} The Consent Manager now signs this decision. Nothing is shared until it does.</div></div>`}}
  }
  if(isPrin(e))return {kind:"html",title:"Principal's phone",e,html:`<div class="phone2"><h4>Consent app</h4><div class="req mine"><b>${esc((e.label||"").replace(/ \(you\)$/,""))}</b><div style="margin-top:6px"><button class="p chosen">✓ Confirm</button></div></div><div class="hint">The principal acts in their own Consent Manager app.</div></div>`};
  return {kind:"insp",e,title:"Inspector: this message, opened"};
}
function renderScene(){
  const sc=sceneFor(),el=$("#scene");if(!el)return;S.sceneKind=sc.kind==="phone"||sc.kind==="desk"?sc.kind:null;S.picked=sc.e?sc.e.seq:null;
  el.innerHTML=`<h3>${esc(sc.title)}</h3><div id="rbody">${sc.kind==="insp"?`<div id="insp"></div>`:sc.html||""}</div>`;
  if(sc.kind==="insp")inspect();else if(S.sceneKind){S.rsig=null;renderRight(true)}
  lockScene();
}
function lockScene(){ // the walk is read-only: only Next and Previous respond
  const el=$("#scene");if(!el)return;
  el.querySelectorAll("button,input,select,textarea").forEach(x=>{x.disabled=true;x.tabIndex=-1});
  el.querySelectorAll("a").forEach(x=>{x.removeAttribute("href");x.tabIndex=-1;x.style.pointerEvents="none"});
}
const fmtT=v=>{if(v==null)return "";const ms=typeof v==="number"?(v<1e12?v*1000:v):Date.parse(v);return isNaN(ms)?String(v):new Date(ms).toLocaleString(undefined,{day:"numeric",month:"short",year:"numeric",hour:"2-digit",minute:"2-digit",second:"2-digit"})};
const newestFirst=a=>[...a].sort((x,y)=>(typeof y.iat==="number"?y.iat:Date.parse(y.iat))-(typeof x.iat==="number"?x.iat:Date.parse(x.iat)));
const histHtml=c=>`<div style="font-size:12px;color:var(--mute);margin:3px 0">Consented ${esc(fmtT(c.iat))}${c.history&&c.history.length>1?`<br>${c.history.map(h=>`${esc(h.type)} ${esc(fmtT(h.at))}`).join(" › ")}`:c.events&&c.events.length>1?`<br>${c.events.join(" › ")}`:""}</div>`;
const scenAlias=()=>(S.scen?.cast||{}).principal||"rohan",scenCm=()=>(S.scen?.cast||{}).cm_a||"nidhi";
async function renderPhone(force){
  if(S.awaiting)S.lastAw=S.awaiting;const alias=S.awaiting?.alias||S.lastAw?.alias||scenAlias(),cm=S.awaiting?.cm||S.lastAw?.cm||scenCm(),d=await api(`/api/principal?alias=${alias}&cm=${cm}`);
  if(S.rtab!=="phone")return;const aw=S.awaiting,sig=J([d,aw]);if(!force&&sig===S.rsig)return;S.rsig=sig;
  const sug=aw?.kind==="decide"?aw.suggest:null;
  const inbox=d.inbox.map(r=>{const mine=sug&&aw.request_id===r.request_id;return `<div class="req ${mine?"mine":""}"><b>${esc(r.fiduciary.name)}</b> asks for:${r.purposes.map(p=>`<div><label><input type="checkbox" data-p="${p.purpose_code}" ${p.required||(mine&&sug.grants[p.purpose_code])?"checked":""} ${p.required?"disabled":""}> ${esc(p.description)} ${p.required?"<small>(required)</small>":""}</label></div>`).join("")}
     <div style="font-size:12px;color:var(--mute);margin-top:6px">Notice: ${esc(r.notice?.document?.text||"privacy notice")}${r.notice?.document?.withdrawal_url?`<br>Withdraw any time: ${esc(r.notice.document.withdrawal_url)}`:""}</div>
     ${mine?`<div class="hint">Applying the scenario's decision: ${sug.decline?"decline":"approve"}${sug.decline?"":", "+(Object.entries(sug.grants).map(([k,v])=>`${v?"grant":"refuse"} ${k}`).join(", ")||"required purposes only")}.</div>`:""}
     <div class="row"><button class="p ap" data-r="${r.request_id}">Approve</button><button class="s dn" data-r="${r.request_id}">Decline</button>${mine?`<button class="s dfm" data-r="${r.request_id}">Decide for me</button>`:""}</div></div>`}).join("");
  const act=newestFirst(d.consents).find(c=>c.status==="ACTIVE");
  const cons=newestFirst(d.consents).map(c=>{const wd=aw?.kind==="withdraw"&&aw.artefact_id===c.artefact_id;return `<div class="req ${wd?"mine":""}"><b>${esc(c.fiduciary)}</b> <span class="badge ${c.status}">${c.status}</span>${histHtml(c)}${c.purposes.map(p=>`<div style="font-size:12px">${p.granted?"✓":"✗"} ${esc(p.description)}</div>`).join("")}
     ${c.erasure_status?`<div style="font-size:12px;margin-top:4px">Erasure: ${esc(c.erasure_status)}</div>`:""}
     ${wd?`<div class="hint">Withdrawing, as the scenario does at this step.</div>`:""}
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
  const c=newestFirst(d.consents)[0];let ac=null;if(c)ac=await api("/api/call",{actor:"deccan",method:"GET",path:`/ops/activities?artefact_id=${c.artefact_id}`,quiet:true});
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
/* ---- guided coach: one position = (step i, k) with k=-1 intro, 0..m-1 each message, m outcome ---- */
const latestIdx=()=>Math.max(0,(S.summary?.cur??-1));
const stepEvs=i=>{const id=(S.steps[i]||{}).id;return S.events.filter(e=>e.step===id&&(S.showDisc||e.kind!=="discovery")).sort((a,b)=>a.t0-b.t0)};
const FIDS=["deccan","eastern"],CMS=["nidhi","tapti","kaveri"],PROCS=["crm","sms"];
const APP_TEXT=[["/ops/retry-erasure","The fiduciary's operator retries the erasure that failed"],["/ops/withdraw","A withdrawal arrives at the fiduciary's portal and is relayed to the Consent Manager"],["/ops/checkin","The front desk starts a consent request"]];
const PATHS=[
 ["/consent/request",e=>FIDS.includes(e.from)?"asks its Consent Manager to get the person's consent, sending the privacy notice and the purposes":"forwards the request to the person's own Consent Manager, found through the registry"],
 ["/consent/artefact",e=>CMS.includes(e.from)&&e.from!=="kaveri"?"returns the signed decision: the consent record (the PCA) and its GRANTED event, or a signed denial":"relays the signed decision to the fiduciary, adding its own signed relay stamp"],
 ["/consent/event","reports a consent event, such as expiry or purpose served, as a signed record"],
 ["/withdrawal/request","asks the Consent Manager to record the withdrawal of a consent"],
 ["/erasure/request",e=>CMS.includes(e.from)?"carries the erasure directive after a withdrawal: stop using the data and erase it, subject to any legal hold":"relays the erasure directive onward"],
 ["/erasure/receipt",e=>FIDS.includes(e.from)?"confirms what was erased and what is kept under a legal hold, with each processor's signed acknowledgement":"passes the signed erasure receipt back toward the Consent Manager that asked"],
 ["/processor/erasure/pending","checks its queue for erasure orders (a processor that pulls instead of being called)"],
 ["/processor/erasure/ack","acknowledges that it erased the data, with a signed acknowledgement"],
 ["/migration/transfer","hands the person's consent records to the successor Consent Manager"],
 ["/share/notice","tells the person's Consent Manager that their data is being shared, and with whom"],
 ["/rights/record","records a rights request (grievance, correction, access, nominee) as a signed record that chains to the consent"],
 ["/dpdp/v1/data","sends personal data to another fiduciary under the person's consent"],
 ["/correction","corrects the person's detail at the processor. It goes only to the fiduciary side, never through a Consent Manager"],
 ["jwks.json","fetches public keys so signatures can be checked"],["dpdp-cm","reads the Consent Manager's published capabilities"],["/registry","looks up the Consent Manager in the registry"],
 ["/store",e=>PROCS.includes(e.to)?"hands the processor only the data it may keep, with the purpose it was consented for":"stores the data it was allowed to keep"],
 ["/erasure","tells the processor to erase the data it holds for this consent"]];
const describe=e=>{if(isPrin(e)&&/respond/.test(e.url||""))return e.req&&e.req.deny?"The principal declines in their Consent Manager app":"The principal reviews the request and taps Accept in their Consent Manager app";
  if(e.label)return e.label.replace(/ \(you\)$/,"");
  const u=(e.url||"").split("?")[0],h=PATHS.find(p=>u.includes(p[0])&&(p[0]!=="/erasure"||u.endsWith("/erasure"))&&(p[0]!=="/store"||u.endsWith("/store")));
  if(h)return typeof h[1]==="function"?h[1](e):h[1];const a=APP_TEXT.find(p=>u.includes(p[0]));return a?a[1]:`${e.method} ${u}`};
const userAction=evs=>{const a=evs.filter(e=>e.kind==="app"&&/principal|nominee|rights|record|withdraw|decide/i.test(e.label||""));if(!a.length)return null;
  return a.map(e=>{const g=e.req&&e.req.grants;let extra="";if(g&&e.url&&e.url.includes("respond"))extra=e.req.deny?" — declines the request":" — "+(Object.entries(g).map(([k,v])=>`${v?"grants":"refuses"} ${k}`).join(", ")||"approves the required purposes only");return esc(e.label||"")+extra}).join("<br>")};
function pos(){return S.pos}
function flash(){["#narr .nbody"].forEach(q=>{const e=$(q);if(e){e.classList.remove("flash");void e.offsetWidth;e.classList.add("flash")}})}
function advance(d){
  const n=S.steps.length,lat=latestIdx(),done=!!S.summary?.result;let p=S.pos;
  if(d>0){
    if(!p){if(!S.want&&S.want!==0){S.want=0;api(`/api/runs/${S.run}/next`,{})}return}
    const m=stepEvs(p.i).length;
    if(p.k<m){S.pos={i:p.i,k:p.k+1}}
    else if(p.i<lat){S.pos={i:p.i+1,k:-1}}
    else if(!done&&S.summary.status==="waiting"){S.want=p.i+1;api(`/api/runs/${S.run}/next`,{})}
    else if(done)return go("verify");
  }else if(p){
    if(p.k>-1)S.pos={i:p.i,k:p.k-1};else if(p.i>0)S.pos={i:p.i-1,k:stepEvs(p.i-1).length};
  }
  S.over=null;S.sceneSig=null;S.narrHtml=null;S.flashNext=true;renderAll();flash();
}
function renderAll(){
  if(S.stage!=="walk")return;const sig=J([S.pos,S.over,S.showDisc,S.want!=null]);
  if(sig!==S.sceneSig){S.sceneSig=sig;renderScene()}
  renderRun();renderNarr()}
function renderRun(){drawDiagram()}
function renderNarr(){
  const c=$("#narr");if(!c)return;
  const n=S.steps.length,r=S.summary||{},done=!!r.result,p=S.pos,lat=latestIdx();
  let tag="",body="",nextLabel="Next ▶",nextOff=false,prevOff=!p||(p.i===0&&p.k===-1);
  if(S.want!=null||(!p&&r.status==="running")){tag="Running";body=`<div class="ct">Running the next step…</div><div class="cb">The parties on this machine are exchanging real messages.${S.awaiting?" The principal's decision is being applied for you.":""}</div>`;nextOff=true;nextLabel="Running…"}
  else if(!p){tag="Ready";body=`<div class="ct">Ready to start: ${esc(S.scen.title)}</div><div class="cb">${n} steps. Each step shows what the person does, then every message between the systems, one at a time. As you go, ask two things: did the change reach everyone, and is there proof? Press <b>Next</b> to begin.</div>`;nextLabel="Start ▶";prevOff=true}
  else{
    const st=S.steps[p.i],evs=stepEvs(p.i),m=evs.length,last=p.i===n-1&&done;
    if(p.k===-1){tag=`Step ${p.i+1} of ${n}`;const ua=userAction(evs);
      body=`<div class="ct">${esc(st.title)}</div><div class="cb">${esc(st.narrate)}</div><div class="ua"><b>Person's action:</b> ${ua||"None in this step. The systems talk to each other, no one taps anything."}${ua?` <span class="skip">(applied for you; see the phone tab →)</span>`:""}</div>`;nextLabel=m?"Show the messages ▶":"Next ▶"}
    else if(p.k<m){const e=evs[p.k];tag=`Step ${p.i+1} of ${n} · message ${p.k+1} of ${m}`;const ok=e.status>0&&e.status<400;
      body=`<div class="ct">${esc(nm(e.from))} → ${esc(nm(e.to))}</div><div class="cb">${esc(describe(e))}</div><div class="cb"><b class="${ok?"pass":"fail"}">${e.status?(ok?"Accepted ("+e.status+")":"Refused ("+e.status+")"):"No response"}</b>${e.resp&&e.resp.error?" · "+esc(e.resp.error):""}</div>`}
    else{tag=`Step ${p.i+1} of ${n} · result`;body=`<div class="ct">What this step proved</div><div class="cb" style="color:var(--mute)">Did the change reach everyone, and is there proof? These checks are the evidence.</div>${st.checks.length?st.checks.map(x=>`<div class="chk"><span class="${x.ok?"pass":"fail"}">${x.ok?"✓":"✗"}</span> ${esc(x.msg)} <code>${(x.req||[]).join(" ")}</code></div>`).join(""):`<div class="cb">No checks in this step.</div>`}${st.error?`<div class="fail">${esc(st.error)}</div>`:""}${st.notice?`<div class="notice">${esc(st.notice)}</div>`:""}`;
      if(last){nextLabel="Verify the records →";body+=`<div class="cb"><b class="${r.result==="PASS"?"pass":"fail"}">${r.result}</b> · ${r.passed} checks passed, ${r.failed} failed. The walk is over.</div>`}
      else if(p.i===lat&&r.status!=="waiting"){nextLabel="Running…";nextOff=true}
      else nextLabel=`Next step ▶`}
  }
  const spin=nextOff&&nextLabel==="Running…"?`<span class="spin"></span>`:"";
  const prog=p?Math.min(1,(p.i+(p.k+1)/(stepEvs(p.i).length+2))/n):0;
  const html=`<div class="pbar"><i style="width:${Math.round(prog*100)}%"></i></div><div class="ctag">${tag}</div><div style="font-size:11px;color:var(--mute)">${esc(S.scen.id)} · ${esc(S.scen.title)}</div><div class="nbody">${body}</div><div class="cbtn"><button class="s" id="cprev" ${prevOff?"disabled":""}>◀ Previous</button><button class="p" id="cnext" ${nextOff?"disabled":""}>${spin}${nextLabel}</button></div>`;
  if(html===S.narrHtml)return;S.narrHtml=html;c.innerHTML=html;
  if(S.flashNext){S.flashNext=false;flash()}
  $("#cprev").onclick=()=>advance(-1);$("#cnext").onclick=()=>advance(1);
}
async function autoDecide(aw){
  if(aw.kind==="decide")await api("/api/principal/act",{run:S.run,kind:"decide",cm:aw.cm,request_id:aw.request_id,grants:aw.suggest.grants,decline:aw.suggest.decline});
  else if(aw.kind==="withdraw")await api("/api/principal/act",{run:S.run,kind:"withdraw",cm:aw.cm,artefact_id:aw.artefact_id});
  S.rsig=null;
}
async function pollRun(){
  if(!S.run||S.stage!=="walk")return;
  const busy=S.want!=null||!S.summary||["pending","running"].includes(S.summary.status)||!!S.awaiting;if(!busy&&!S.pollOnce)return;S.pollOnce=false;
  const d=await api(`/api/runs/${S.run}?since=${S.since}`);
  S.summary=d.summary;S.steps=d.steps;S.deviated=d.deviated;d.events.forEach(e=>{S.events.push(e);S.since=Math.max(S.since,e.seq)});
  const prev=S.awaiting?.key;S.awaiting=d.awaiting;
  if(S.awaiting&&S.answered!==S.awaiting.key){S.answered=S.awaiting.key;await autoDecide(S.awaiting)}
  if(S.want!=null&&S.summary.cur>=S.want&&S.summary.status!=="running"){S.pos={i:S.want,k:-1};S.want=null;S.sceneSig=null}
  renderAll();$("#runstate").textContent=`${S.summary.title} · ${S.summary.status}${S.summary.result?" · "+S.summary.result:""}`;
}
/* ---- 4 verify (from the live state) ---- */
/* ---- 4 verify: left = the evidence, right = narration that drives it ---- */
const HOW={
 "Signatures and keys":["Is every signed object really signed by who it says?","Each signed object (the consent record, every event, every receipt, every relay stamp) is checked against the public key that sits inside the bundle. The verifier confirms the algorithm is EdDSA, recomputes the signature over the exact canonical bytes (RFC 8785), and checks that the signer's domain matches the key's issuer and that the dates are valid. No party was contacted."],
 "Consent and notice":["Is the consent itself well-formed?","The consent record (the PCA) must match its schema: a notice with its hash, the purposes asked and whether each was granted, and an opaque subject token. It must not contain the person's identity."],
 "Consent event chain":["Is the history complete and in order?","Every consent event (granted, withdrawn…) is numbered and carries the hash of the one before it, and each is bound to this consent record. The verifier replays the chain and checks it follows a legal path. Removing, reordering or inserting an event breaks the hashes."],
 "Relay attestations":["Did the Consent Managers pass messages on faithfully?","When one Consent Manager relays something for another, it signs a stamp saying what it received and when it dispatched it. The verifier checks each stamp points at the exact item it relayed and that the times are consistent, so a delivery cannot be quietly dropped or back-dated."],
 "Erasure, receipts and holds":["Was erasure requested, carried out and confirmed?","The erasure request must carry the final WITHDRAWN event and the chain head. Each processor's acknowledgement must be signed and bound to that request. If law requires some data to be kept, the receipt must report the hold, and the hold must not end before the erasure completed."],
 "Rights and sharing":["Were rights requests and shares recorded properly?","Grievances, corrections, nominee actions and share notices are signed records that chain to the consent. The verifier checks each one binds to it and follows a legal status path."],
 "No personal data at the Consent Managers or registry":["Did personal data stay out of the middle?","The simulator scanned everything the Consent Managers and the registry hold for the principal's real details (name, email, phone, ID). Only the fiduciary and its processors may hold them. The Consent Managers hold opaque tokens and signed records only."]};
async function vVerify(){
  S.vb=0;S.tam={};
  $("#body").innerHTML=`<div class="card">Verifying the records the parties hold right now…</div>`;
  const d=await api("/api/session/verify");if(S.stage!=="verify")return;
  if(d.error){$("#body").innerHTML=`<div class="card">${esc(d.error)}</div>`;return}
  S.vd=d;const r=S.summary||{},partial=r.status&&!r.result;
  const stages=d.stages.filter(x=>x.reached),priv=stages.filter(x=>x.name.startsWith("No personal")),core=stages.filter(x=>!x.name.startsWith("No personal")),canTam=d.artefacts.some(a=>!a.error);
  S.beats=[{k:"intro"},...core.map(x=>({k:"stage",x})),...priv.map(x=>({k:"stage",x})),...(canTam?[{k:"tamper"}]:[]),{k:"done"}];
  S.partial=partial;
  $("#body").innerHTML=`<div class="two"><div class="flow"><div class="card" id="vleft"></div></div><aside class="card" id="narr"></aside></div>`;
  renderVerify();
}
const rowHtml=(x,multi)=>`<div class="chk"><span class="${x.ok?"pass":"fail"}">${x.ok?"✓":"✗"}</span> <code>${esc(x.id)}</code> ${esc(x.msg)}${multi&&x.rec?` <small style="color:var(--mute)">(record ${x.rec})</small>`:""}</div>`;
async function renderVerify(){
  const d=S.vd,b=S.beats[S.vb],n=S.beats.length,L=$("#vleft"),N=$("#narr");if(!L||!N)return;
  const arts=d.artefacts.filter(a=>!a.error),banner=arts.length&&b.k!=="intro"&&b.k!=="done"?`<div class="vban"><small>Verifying</small>${arts.map((a,i)=>`<div><b>${arts.length>1?`Record ${i+1}: `:""}${esc(a.fiduciary)}</b> · consent <code>${esc(a.artefact_id)}</code> · held by ${esc(nm(a.cm))} · events ${a.events.join(" › ")}</div>`).join("")}</div>`:"";
  const multi=d.artefacts.length>1;let tag=`Verification · ${S.vb+1} of ${n}`,title="",body="",left="",last=b.k==="done";
  if(b.k==="intro"){
    title="What we are about to check";
    body=`<div class="cb">Every consent leaves behind <b>signed records</b>: the consent itself, each event, erasure receipts and relay stamps. The offline verifier takes these records, with the public keys bundled inside, and checks them <b>without asking any party</b>. If someone later asks <b>did the change reach everyone, and is there proof?</b>, these records are the answer.</div><div class="cb">Each step shows the actual checks the verifier ran and what they mean.</div>${S.partial?`<div class="ua"><b class="skip">The scenario is not finished:</b> this checks what exists so far.</div>`:""}`;
    left=`<h3>Records the verifier is checking</h3>${d.artefacts.length?`<table>${d.artefacts.map((a,i)=>a.error?`<tr><td colspan="2" class="fail">${esc(a.error)}</td></tr>`:`<tr><td><b>Record ${i+1}: ${esc(a.fiduciary)}</b><br><small>consent ${esc(a.artefact_id.slice(0,26))}…</small></td><td><small>Signed consent, then events: ${a.events.join(" › ")}; plus any receipts, relay stamps and public keys. ${a.rows} checks in all.</small></td></tr>`).join("")}</table>`:`<div style="color:var(--mute)">No consent artefact exists in this session. In an attack or refusal scenario that is the correct outcome: nothing was signed or stored, and the evidence is the refusals in the walk. The privacy check below still applies.</div>`}`;
  }else if(b.k==="stage"){
    const x=b.x,h=HOW[x.name]||[x.name,""];title=h[0];
    body=`<div class="cb"><b>${esc(x.name)}</b></div><div class="cb">${esc(h[1])}</div><div class="ua"><b class="${x.ok?"pass":"fail"}">${x.ok?"Verified":"Failed"}</b>: ${x.rows} check${x.rows===1?"":"s"} ran${x.ok?", all passed":""}. ${x.ids.map(i=>`<span class="tag">${i}</span>`).join("")}</div>`;
    left=`<h3>${esc(x.name)}: the checks that ran</h3><div class="vscroll">${(x.detail||[]).map(r=>rowHtml(r,multi)).join("")||`<div style="color:var(--mute)">${x.rows} checks ran (${x.ids.map(i=>`<code>${i}</code>`).join(" ")}). Restart the simulator to see each check listed.</div>`}</div>`;
  }else if(b.k==="tamper"){
    const a=d.artefacts.find(a=>!a.error);tag=`Verification · ${S.vb+1} of ${n} · try to cheat`;title="Can this be faked? Tamper and see";
    left=banner+`<h3>Tamper test</h3><div id="tleft"><div style="color:var(--mute)"><span class="spin dark"></span> Altering one flag in the signed consent and verifying again…</div></div>`;
    body=`<div class="cb">Passing is only meaningful if cheating <b>fails</b>. We now take a copy of the consent record and change one thing: flip a purpose from granted to refused (or the other way), <b>leaving the signature as it was</b>. A forger without the Consent Manager's private key cannot produce a new signature.</div><div id="tnar"></div>`;
    L.innerHTML=left;N.innerHTML=narrHtml(tag,title,body,last);wireNarr();
    if(!S.tam[a.bundle])S.tam[a.bundle]=await api("/api/verify",{run:S.run,name:a.bundle,tamper:true});
    const t=S.tam[a.bundle],c=t.changed||{},bad=t.rows.filter(x=>!x.ok);if(S.beats[S.vb]!==b)return;
    $("#tleft").innerHTML=`<div class="tamper"><div><small>Before (as signed)</small><div><b>${esc(c.description||c.purpose||"purpose")}</b>: ${c.was?"granted":"refused"}</div></div><div class="arr">→</div><div><small>After (our edit, same signature)</small><div><b>${esc(c.description||c.purpose||"purpose")}</b>: <span class="fail">${c.now?"granted":"refused"}</span></div></div></div>
     <div class="vsum ${t.ok?"ok":"bad"}" style="margin:10px 0">${t.ok?"Still verifies (unexpected)":`Verification fails: ${bad.length} of ${t.total} checks broke`}</div><div class="vscroll">${bad.map(x=>rowHtml(x,false)).join("")}</div>`;
    $("#tnar").innerHTML=t.ok?`<div class="ua fail">This should not verify. Report it.</div>`:`<div class="ua"><b class="fail">Caught.</b> The signature was made over the original bytes, so it no longer matches (<code>SIG-002</code>). Anything that points at the consent by its hash, such as relay stamps (<code>RLY-002</code>), breaks too. The record cannot be altered without detection.</div>`;
    return;
  }else{
    title=d.ok?"Everything verified":"Something failed verification";
    body=`<div class="cb"><b class="${d.ok?"pass":"fail"}">${d.ok?"Every stage reached verified, and the tampered copy was rejected.":"At least one stage failed. Go back through the steps to see which."}</b></div><div class="cb" style="color:var(--mute);font-size:12px">Each stage above answers part of those two questions: whether the change travelled, and whether signed evidence exists. Verification shows each record is well-formed, correctly signed and consistent with the others. It does not prove the parties acted correctly, or that a legal duty is met.</div>
     <div class="cb">The same world is still running. Explore it freely: act as the principal, send your own messages, inject faults, or check a bundle.</div><div class="cbtn2"><button class="p" id="ex">Explore this world ▶</button></div>`;
    left=`<h3>All stages</h3>${d.stages.map(x=>`<div class="vstage ${x.reached?(x.ok?"ok":"bad"):"na"}"><span class="vmark">${x.reached?(x.ok?"✓":"✗"):"–"}</span><div><b>${esc(x.name)}</b><div style="color:var(--mute);font-size:12px">${x.reached?`${x.rows} check${x.rows===1?"":"s"}`:"not reached in this session"}</div></div></div>`).join("")}`;
  }
  L.innerHTML=banner+left;N.innerHTML=narrHtml(tag,title,body,last);wireNarr();vflash();
}
function vflash(){["#vleft","#narr .nbody"].forEach(q=>{const e=$(q);if(e){e.classList.remove("flash");void e.offsetWidth;e.classList.add("flash")}})}
function narrHtml(tag,title,body,last){return `<div class="pbar"><i style="width:${Math.round(S.vb/(S.beats.length-1)*100)}%"></i></div><div class="ctag">${tag}</div><div class="ct">${title}</div><div class="nbody">${body}</div><div class="cbtn"><button class="s" id="vprev" ${S.vb===0?"disabled":""}>◀ Previous</button>${last?"":`<button class="p" id="vnext">Next ▶</button>`}</div>`}
function wireNarr(){
  const p=$("#vprev"),n=$("#vnext");if(p)p.onclick=()=>{S.vb--;renderVerify()};if(n)n.onclick=()=>{S.vb++;renderVerify()};
  const ex=$("#ex");if(ex)ex.onclick=()=>{S.sub="principal";go("explore")};
}
const SUBS=[["principal","Principal screen"],["parties","Parties"],["play","Playground"],["bundle","Verify a bundle"],["cov","Coverage"]];
function vExplore(){
  S.sub=S.sub||"principal";$("#sub").innerHTML=`<div class="subnav">${SUBS.map(([k,v])=>`<button data-k="${k}" class="${S.sub===k?"on":""}">${v}</button>`).join("")}<span style="color:var(--mute);margin-left:auto;font-size:12px">${S.run?"Acting on the world of your current session.":"No session: a fresh free-play world will start."}</span><span class="done"><span style="color:var(--mute)">Done exploring?</span> <button class="p" id="sa">Try another scenario</button> <button class="s" id="quit">Stop and exit</button></span></div>`;
  $("#sa").onclick=()=>{clearInterval(S.poll);S.run=null;S.events=[];S.steps=[];S.summary=null;S.sel=null;S.pos=null;fetch("/api/session/stop",{method:"POST",headers:{"content-type":"application/json"},body:"{}"});go("pick")};
  $("#quit").onclick=async()=>{clearInterval(S.poll);await api("/api/session/stop",{});S.run=null;$("#main").innerHTML=`<div class="card">The session and its state were deleted and the parties stopped. You can close this tab. Reload to start again.</div>`;$("#tabs").innerHTML=""};
  $("#sub").onclick=e=>{const k=e.target.dataset&&e.target.dataset.k;if(k){clearInterval(S.poll);S.sub=k;vExplore()}};
  ({principal:vPrin,parties:vParties,play:vPlay,bundle:vBundle,cov:vCov})[S.sub]();
}
function drawDiagram(){
  const d=$("#diag");if(!d)return;
  const P=S.pos,ids=S.steps.map(x=>x.id);let evs=[];
  if(P){for(let q=0;q<=P.i;q++){const se=stepEvs(q);evs=evs.concat(q<P.i?se:se.slice(0,Math.max(0,P.k+1)))}}
  const curEv=P&&P.k>=0?stepEvs(P.i)[P.k]:null;
  const dsig=J([evs.map(e=>e.seq),curEv&&curEv.seq,S.picked,S.showDisc,S.run]);if(dsig===S.dsig&&d.querySelector("svg,.empty"))return;S.dsig=dsig;
  if(!evs.length){d.innerHTML=`<h3>Message sequence</h3><div class="empty" style="color:var(--mute)">Messages between the parties appear here, one at a time, as you step through.</div>`;return}
  const used=new Set();evs.forEach(e=>{used.add(e.from);used.add(e.to)});
  const lanes=ORDER.filter(l=>used.has(l)).concat([...used].filter(l=>!ORDER.includes(l)));
  const W=110,X=l=>60+lanes.indexOf(l)*W,H=40,top=56,total=top+evs.length*H+20,w=lanes.length*W+80;
  let g=lanes.map(l=>`<text x="${X(l)}" y="18" text-anchor="middle" style="font-weight:600">${esc(nm(l))}</text><text x="${X(l)}" y="32" text-anchor="middle" class="mute">${l.includes(":")?"":""}</text><line class="life" x1="${X(l)}" x2="${X(l)}" y1="40" y2="${total}"/>`).join("");
  evs.forEach((e,i)=>{
    const y=top+i*H,a=X(e.from),b=X(e.to),ok=e.status>0&&e.status<400,col=e.kind==="app"?"var(--acc)":ok?"var(--ok)":"var(--bad)",sel=S.picked===e.seq,cur=!!curEv&&curEv.seq===e.seq;
    const lbl=(e.label||`${e.method} ${(e.url||"").split("?")[0].replace("/dpdp/v1","")}`).replace(/ \(you\)$/,""),x2=a===b?a+40:b;
    g+=`<g class="arrow ${cur?"curmsg":"oldmsg"}" data-s="${e.seq}">${cur?`<rect class="hl" x="0" y="${y-16}" width="${w}" height="${H-4}"/>`:""}${sel?`<rect class="sel" x="0" y="${y-16}" width="${w}" height="${H-4}"/>`:""}
      <line x1="${a}" y1="${y}" x2="${x2}" y2="${y}" stroke="${col}" stroke-width="1.6" marker-end="url(#ah)"/>
      <text x="${(a+x2)/2}" y="${y-5}" text-anchor="middle">${esc(lbl.length>46?lbl.slice(0,45)+"…":lbl)}</text>
      <text x="${(a+x2)/2}" y="${y+12}" text-anchor="middle" class="mute">${e.status?e.status:"no response"}${(e.resp&&e.resp.error)?" "+esc(e.resp.error):""}</text><rect x="0" y="${y-16}" width="${w}" height="${H-4}" fill="transparent"/></g>`;
  });
  d.innerHTML=`<h3>Message sequence</h3><svg width="${w}" height="${total}" viewBox="0 0 ${w} ${total}"><defs><marker id="ah" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="context-stroke"/></marker></defs>${g}</svg>`;
  if(curEv){const ix=evs.findIndex(e=>e.seq===curEv.seq);d.scrollTop=Math.max(0,56+ix*H-d.clientHeight/2)}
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
  const d=await api(`/api/principal?alias=${alias}&cm=${cm}`);if(S.stage!=="explore"||S.sub!=="principal")return;
  $("#body").innerHTML=`<div class="cols"><div><div class="card" style="margin-bottom:14px"><h3>Hotel desk (Deccan Grand Hotels)</h3><p>Ask a guest for consent. The request goes to the hotel's Consent Manager, is routed through the registry, and appears on the guest's screen.</p>
   <select id="who">${Object.keys(PEOPLE).map(a=>`<option ${a===alias?"selected":""}>${a}</option>`).join("")}</select> <button class="p" id="ask">Ask for check-in consent</button> <button class="s" id="rfr">Refresh</button><div id="deskmsg" style="margin-top:6px;color:var(--mute)"></div></div>
   <div class="card"><h3>What the Consent Manager holds</h3><div style="color:var(--mute)">Identity, handle and consent records. Never the guest's data.</div><pre>${esc(J({handle:d.handle,consents:d.consents.length,denials:d.denials}))}</pre></div></div>
   <div class="phone"><h4>Consent app · ${esc(d.handle)}</h4>
   <div><b>Requests</b>${d.inbox.length?d.inbox.map(r=>`<div class="req"><b>${esc(r.fiduciary.name)}</b> asks for:${r.purposes.map(p=>`<div><label><input type="checkbox" data-p="${p.purpose_code}" ${p.required?"checked disabled":""}> ${esc(p.description)} ${p.required?"<small>(required)</small>":""}</label></div>`).join("")}
     <div style="font-size:12px;color:var(--mute);margin-top:6px">Notice: ${esc(r.notice?.document?.title||r.notice?.title||"privacy notice")}${r.notice?.document?.withdrawal_url?`<br>Withdraw any time: ${esc(r.notice.document.withdrawal_url)}`:""}</div>
     <div class="row"><button class="p ap" data-r="${r.request_id}">Approve</button><button class="s dn" data-r="${r.request_id}">Decline</button></div></div>`).join(""):`<div style="color:var(--mute);margin:8px 0">No requests waiting.</div>`}</div>
   <div><b>My consents</b> <small style="color:var(--mute)">newest first</small>${newestFirst(d.consents).map(c=>`<div class="req"><b>${esc(c.fiduciary)}</b> <span class="badge ${c.status}">${c.status}</span>
     ${histHtml(c)}${c.purposes.map(p=>`<div style="font-size:12px">${p.granted?"✓":"✗"} ${esc(p.description)}</div>`).join("")}
     ${c.erasure_status?`<div style="font-size:12px;margin-top:4px">Erasure: ${esc(c.erasure_status)}</div>`:""}
     ${c.status==="ACTIVE"?`<div class="row"><button class="s wd" data-a="${c.artefact_id}">Withdraw</button></div>`:""}</div>`).join("")||`<div style="color:var(--mute)">None yet.</div>`}
   ${d.denials?`<div style="font-size:12px;color:var(--mute)">${d.denials} declined request(s) kept as signed notices.</div>`:""}</div></div></div>`;
  $("#who").onchange=e=>{S.alias=e.target.value;vPrin()};$("#rfr").onclick=()=>vPrin();
  $("#ask").onclick=async()=>{$("#deskmsg").textContent="sending…";const pp=(await api("/api/call",{actor:"deccan",method:"POST",path:"/ops/checkin",body:await person(alias),label:"Hotel desk: ask for consent"}));$("#deskmsg").textContent=pp.status<300?"Request sent.":"Refused: "+J(pp.body);setTimeout(()=>{if(S.stage==="explore"&&S.sub==="principal")vPrin()},1200)};
  document.querySelectorAll(".ap").forEach(b=>b.onclick=async()=>{const g={};b.closest(".req").querySelectorAll("input[data-p]").forEach(i=>g[i.dataset.p]=i.checked);await api("/api/call",{actor:cm,method:"POST",path:"/admin/respond",body:{request_id:b.dataset.r,grants:g},label:"Principal's app: approve"});setTimeout(()=>{if(S.stage==="explore"&&S.sub==="principal")vPrin()},1500)});
  document.querySelectorAll(".dn").forEach(b=>b.onclick=async()=>{await api("/api/call",{actor:cm,method:"POST",path:"/admin/respond",body:{request_id:b.dataset.r,deny:true},label:"Principal's app: decline"});setTimeout(()=>{if(S.stage==="explore"&&S.sub==="principal")vPrin()},1000)});
  document.querySelectorAll(".wd").forEach(b=>b.onclick=async()=>{await api("/api/call",{actor:cm,method:"POST",path:"/admin/withdraw",body:{artefact_id:b.dataset.a},label:"Principal's app: withdraw consent"});setTimeout(()=>{if(S.stage==="explore"&&S.sub==="principal")vPrin()},2500)});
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

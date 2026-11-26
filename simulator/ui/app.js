const $=(s,r=document)=>r.querySelector(s), esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const api=async(p,b)=>{const r=await fetch(p,b===undefined?{}:{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(b)});return r.json()};
const J=o=>JSON.stringify(o,null,2);
const S={tab:"scenarios",scenarios:[],sel:null,run:null,events:[],steps:[],summary:null,picked:null,since:0,timer:null,showDisc:false,mode:"play",free:false};
const TABS=[["scenarios","Scenarios"],["principal","Principal screen"],["parties","Parties"],["play","Playground"],["verify","Verify"],["coverage","Coverage"]];
const ORDER=["principal:nidhi","principal:tapti","principal:kaveri","hotel:deccan","hotel:eastern","operator","nidhi","tapti","kaveri","registry","deccan","eastern","crm","sms"];
const NAME={nidhi:"CM-A Nidhi",tapti:"CM Tapti",kaveri:"CM-B Kaveri",registry:"Registry",deccan:"Hotel (Deccan)",eastern:"Eastern Travel",crm:"CRM processor",sms:"SMS processor",operator:"Operator"};
const world=()=>(S.scenarios.find(x=>x.id===S.sel)||{}).world||{};
const nm=l=>{const w=world(),f=w.fiduciary||{},t=w.transferee||{};
  if(l.startsWith("principal:"))return "Principal app";if(l==="hotel:eastern")return t.name?t.name.split(" ")[0]+" desk":"Transferee desk";if(l.startsWith("hotel:"))return f.desk||"Hotel desk";
  if(l==="deccan"&&f.name)return f.name.split(" ").slice(0,2).join(" ");if(l==="eastern"&&t.name)return t.name.split(" ").slice(0,2).join(" ");return NAME[l]||l};

async function init(){
  const d=await api("/api/scenarios");S.scenarios=d.scenarios;$("#banner").textContent=d.disclaimer;
  $("#tabs").innerHTML=TABS.map(([k,v])=>`<button data-k="${k}">${v}</button>`).join("");
  $("#tabs").onclick=e=>{const k=e.target.dataset.k;if(k){S.tab=k;draw()}};
  const q=new URLSearchParams(location.search);if(q.get('tab'))S.tab=q.get('tab');if(q.get('run')){const d=await api('/api/runs/'+q.get('run'));S.sel=d.summary.scenario;S.run=d.summary.id;S.summary=d.summary;S.steps=d.steps;S.events=d.events;S.since=0;S.picked=+q.get('pick')||null;draw();if(S.picked)inspect();return}
  if(q.get('s')){S.sel=q.get('s');draw();if(q.get('auto'))startRun('play');return}
  draw();
}
function draw(){
  document.querySelectorAll("#tabs button").forEach(b=>b.classList.toggle("on",b.dataset.k===S.tab));
  clearInterval(S.poll);
  ({scenarios:vScen,principal:vPrin,parties:vParties,play:vPlay,verify:vVerify,coverage:vCov})[S.tab]();
  const r=S.summary;$("#runstate").textContent=r?`${r.title} · ${r.status}${r.result?" · "+r.result:""}`:"";
}
/* ---------- scenarios ---------- */
function vScen(){
  const groups={};S.scenarios.forEach(s=>(groups[s.industry?"~"+s.industry:s.tier]??=[]).push(s));
  const tiers=Object.keys(groups).sort((a,b)=>(a==="core"?-1:a[0]==="~"?1:0)-(b==="core"?-1:b[0]==="~"?1:0)||a.localeCompare(b));
  $("#main").innerHTML=`<div class="grid"><div class="card" id="list"><h3>Scenarios</h3>${tiers.map(t=>`<div class="mute" style="margin:8px 0 2px;color:var(--mute);font-size:12px">${t==="core"?"Core":t[0]==="~"?"Industry: "+esc(t.slice(1)):"Pack: "+esc(t)}</div>`+groups[t].map(s=>`<div class="sc ${S.sel===s.id?"on":""}" data-id="${s.id}"><b>${s.id}</b> ${esc(s.title)}<small>${s.steps} step${s.steps===1?'':'s'}</small></div>`).join("")).join("")}</div>
  <div><div class="card" id="head"></div><div class="card" id="diag" style="margin-top:14px;overflow:auto"></div><div id="steps"></div></div>
  <div class="card" id="insp"><h3>Inspector</h3><div style="color:var(--mute)">Select a message in the diagram.</div></div></div>`;
  $("#list").onclick=e=>{const el=e.target.closest(".sc");if(el){S.sel=el.dataset.id;if(!S.run||S.summary?.scenario!==S.sel){S.run=null;S.events=[];S.steps=[];S.summary=null}vScen()}};
  renderHead();renderRun();
  if(S.run&&S.summary?.status==="running")S.poll=setInterval(pollRun,700);
}
function renderHead(){
  const s=S.scenarios.find(x=>x.id===S.sel),h=$("#head");if(!h)return;
  if(!s){h.innerHTML=`<h3>Start here</h3><p>Pick a scenario on the left. Each one runs the real reference parties (two Consent Managers, a hotel, two processors, a registry) and draws every message between them. Nothing is mocked: the checks are made against what the parties actually sent.</p>`;return}
  const run=S.summary,busy=run&&["running","waiting"].includes(run.status);
  h.innerHTML=`<h3>${s.id}</h3><div style="font-size:16px;font-weight:600">${esc(s.title)}</div><p>${esc(s.goal)}</p>
  <div>${s.tags.map(t=>`<span class="tag">${esc(t)}</span>`).join("")}<span class="tag">${s.tier}</span>${s.requirements.map(r=>`<span class="tag">${r}</span>`).join("")}</div>
  <div style="margin-top:10px;display:flex;gap:8px;align-items:center;flex-wrap:wrap">
   <button class="p" id="play" ${busy?"disabled":""}>Play</button><button class="s" id="stepm" ${busy?"disabled":""}>Step through</button>
   <button class="s" id="next" ${run&&run.status==="waiting"?"":"disabled"}>Next step</button>
   <button class="s" id="exp" ${run?"":"disabled"}>Export run</button>
   <label style="margin-left:8px"><input type="checkbox" id="disc" ${S.showDisc?"checked":""}> show discovery lookups</label>
   <span id="res"></span></div>`;
  $("#play").onclick=()=>startRun("play");$("#stepm").onclick=()=>startRun("step");
  $("#next").onclick=async()=>{await api(`/api/runs/${S.run}/next`,{});};
  $("#exp").onclick=async()=>{const d=await api(`/api/runs/${S.run}/export`);const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([J(d)],{type:"application/json"}));a.download=`${S.sel}-run.json`;a.click()};
  $("#disc").onchange=e=>{S.showDisc=e.target.checked;renderRun()};
  if(run&&run.result)$("#res").innerHTML=`<b class="${run.result==="PASS"?"pass":"fail"}">${run.result}</b> · ${run.passed} checks passed, ${run.failed} failed`;
  else if(run)$("#res").textContent=run.status==="waiting"?"waiting for Next step":"running…";
}
async function startRun(mode){
  S.events=[];S.steps=[];S.since=0;S.picked=null;
  $("#res").textContent="starting a fresh world…";
  const d=await api("/api/runs",{scenario:S.sel,mode});S.run=d.summary.id;S.summary=d.summary;S.steps=d.steps;
  S.poll=setInterval(pollRun,700);renderHead();renderRun();
}
async function pollRun(){
  if(!S.run)return;const d=await api(`/api/runs/${S.run}?since=${S.since}`);
  S.summary=d.summary;S.steps=d.steps;d.events.forEach(e=>{S.events.push(e);S.since=Math.max(S.since,e.seq)});
  renderHead();renderRun();$("#runstate").textContent=`${S.summary.title} · ${S.summary.status}`;
  if(["done","failed","stopped"].includes(S.summary.status)||S.summary.result){clearInterval(S.poll)}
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
  d.querySelector("svg").onclick=e=>{const el=e.target.closest(".arrow");if(el){S.picked=+el.dataset.s;inspect();drawDiagram()}};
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
async function ensureFree(){if(!S.free){S.free=true;const w=await api("/api/world");if(w.active_run){const r=await api("/api/runs/"+w.active_run);if(r.summary.scenario==="FREE"){S.run=r.summary.id;S.summary=r.summary;return}}
  $("#main").innerHTML=`<div class="card">Starting a fresh world…</div>`;const d=await api("/api/runs",{scenario:"FREE"});S.run=d.summary.id;S.summary=d.summary;S.events=[];S.since=0}}
const PEOPLE={rohan:{cm:"nidhi"},asha:{cm:"nidhi"},meera:{cm:"tapti"}};
async function vPrin(){
  await ensureFree();const alias=S.alias||"rohan",cm=PEOPLE[alias].cm;
  const d=await api(`/api/principal?alias=${alias}&cm=${cm}`);
  $("#main").innerHTML=`<div class="cols"><div><div class="card" style="margin-bottom:14px"><h3>Hotel desk (Deccan Grand Hotels)</h3><p>Ask a guest for consent. The request goes to the hotel's Consent Manager, is routed through the registry, and appears on the guest's screen.</p>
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
  $("#main").innerHTML=`<div class="card" style="margin-bottom:14px"><b>${bad.length?`<span class="fail">Personal data found at a Consent Manager or the registry: ${bad.map(x=>x[0]).join(", ")}</span>`:`<span class="pass">No personal data at any Consent Manager or the registry</span>`}</b>
   <span style="color:var(--mute)"> · scanned for ${d.canaries} synthetic values planted in the test people</span></div>
   <div class="cols">${Object.entries(d.states).map(([a,s])=>`<div class="card"><h3>${esc(NAME[a]||a)} · ${esc(s.role||"")}</h3>${s.holds?`<div><b>Holds</b></div><pre>${esc(J(s.holds))}</pre>`:""}${s.never_holds?`<div style="color:var(--mute)">Never holds: ${esc(s.never_holds.join(", "))}</div>`:""}${s.error?esc(s.error):""}</div>`).join("")}</div>`;
}
/* ---------- playground ---------- */
async function vPlay(){
  await ensureFree();const pr=(await api("/api/presets")).presets;
  $("#main").innerHTML=`<div class="cols"><div class="card"><h3>Send a message to a party</h3>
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
async function vVerify(){
  const d=S.run?await api("/api/runs/"+S.run):null,names=d?d.bundle_names:[];
  $("#main").innerHTML=`<div class="cols"><div class="card"><h3>Offline verifier</h3><p>Checks an audit bundle with no server: only the keys inside it. Use a bundle captured from the last run, or paste your own.</p>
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
  $("#main").innerHTML=`<div class="card" style="margin-bottom:14px">Coverage is what the runs in this session have exercised. Run scenarios to fill it in. ${d.runs} run(s) so far.</div>
   <div class="cov">${["exercised","refused","failed","not simulated","not exercised"].map(k=>`<div><b>${cnt(k)}</b><br><small>${k}</small></div>`).join("")}</div>
   ${tiers.map(t=>`<div class="card" style="margin-bottom:12px"><h3>${t==="core"?"Core":"Pack: "+esc(t)} · ${rows.filter(r=>r.tier===t&&["exercised","refused"].includes(r.status)).length} of ${rows.filter(r=>r.tier===t).length}</h3><table>${rows.filter(r=>r.tier===t).map(r=>`<tr><td><code>${r.id}</code></td><td class="s-${r.status.split(" ")[0]==="not"?"not":r.status}">${r.status}</td><td>${esc(r.text)}</td></tr>`).join("")}</table></div>`).join("")}`;
}
init();

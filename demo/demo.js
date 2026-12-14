const $=id=>document.getElementById(id), names={approve:'Payments','api-gateway':'API gateway',worker:'Worker',search:'Search'};
const titles={run_created:'Investigation started',triage:'Request classified',tool_call:'Service metrics collected',plan_proposed:'Findings recorded',risk_assessed:'Policy evaluated',human_decision:'Decision recorded',action_executed:'Restart executed',final_report:'Report generated'};
let data,selected='approve',runs={},busy=false,metrics={};
function save(){try{sessionStorage.setItem('ops-v1',JSON.stringify({selected,runs}))}catch{}}
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
function chart(i,bad){
 const points=Array.from({length:54},(_,j)=>[j*5,Math.round(33+Math.sin(j*.33+i*3)*3+Math.sin(j*3.7+i)*3-(bad?Math.max(0,j-23)*.81+(j>24?Math.sin(j*2.3)*5:0):Math.cos(j*.6+i)*4))].join(',')).join(' ');
 const c=bad?'#d56a36':'#128163';
 return '<svg aria-hidden="true" viewBox="0 0 265 48" preserveAspectRatio="none"><defs><linearGradient id="g'+i+'" x2="0" y2="1"><stop stop-color="'+c+'" stop-opacity=".23"/><stop offset="1" stop-color="'+c+'" stop-opacity="0"/></linearGradient></defs><polygon points="0,48 '+points+' 265,48" fill="url(#g'+i+')"/><polyline points="'+points+'" stroke="'+c+'" stroke-width="2" fill="none" stroke-linejoin="round"/></svg>'
}
const symbols=['M4 5h16M7 12h10M10 19h4','M16 16l5 5M18 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0','M12 2 3 6v6q1 6 9 10 8-4 9-10V6Z M8 12l3 3 5-6','M4 12l5 5L20 6','M5 2h10l4 4v16H5Z M9 11h6M9 16h6'];
function draw(){
 const k=selected,r=runs[k]||[],m=metrics[k],bad=k==='approve',pending=bad&&r.length===5,done=r.at(-1)?.event==='final_report',started=r.length>0;
 $('services').innerHTML=Object.keys(names).map((v,i)=>'<button '+(busy?'disabled':'')+' class="service" aria-pressed="'+(v===k)+'" data-service="'+v+'"><div class="row"><strong>'+names[v]+'</strong><i class="dot '+(i?'':'alarm')+'"></i></div>'+chart(i,!i)+'<div class="row"><span class="'+(i?'':'bad')+'">'+(i?'Healthy':'Degraded')+'</span><span>'+metrics[v].error_rate+'% errors</span></div></button>').join('');
 $('reset').disabled=busy;
 const flow=['Triage','Investigate','Policy',bad?'Approval':'Read only','Report'].map((v,i)=>(i?'<div class="wire"></div>':'')+'<div class="step '+(done||started&&i<3?'done':pending&&i===3?'active':'')+'"><b><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+symbols[i]+'"/></svg></b>'+v+'</div>').join('');
 const stats=[['Error rate',m.error_rate],['Memory',m.mem],['CPU',m.cpu]].map(([label,n])=>'<div><span>'+label+'</span><b>'+n+'%</b><div class="meter"><i class="'+(bad?'hot':'')+'" style="width:'+n+'%"></i></div></div>').join('');
 let content='<div class="box"><h3>'+(bad?'Elevated payment errors':'Routine health check')+'</h3><p>'+(bad?'Payments is running on two replicas. Investigate the spike and decide whether to restart the service.':'Review baseline metrics and see how the policy handles a healthy service.')+'</p></div><button class="primary" data-action="start">Start investigation</button>';
 if(pending)content='<div class="box"><h3>Rolling restart · High risk</h3><p>Payments is a protected service. The proposed restart needs your approval. Reject it to leave the simulation unchanged.</p></div><div class="actions"><button class="primary" data-action="approve">Approve restart</button><button data-action="reject">Reject</button></div>';
 if(done)content='<div class="box"><h3>'+(bad?(r.length===8?'Restart approved · Service healthy':'Restart rejected · No changes'):'Check complete · No changes')+'</h3><p>Initial metrics from the investigator</p><p>'+esc(r[3].payload.findings)+'</p><p>'+(bad?(r.length===8?'The simulated restart returned a healthy status.':'The reviewer declined the restart. Payments remains degraded.'):'No action required human approval.')+'</p></div><button data-action="reset">Run again</button>';
 $('case').innerHTML='<div class="row"><h2>'+names[k]+' investigation</h2><span role="status" class="pill '+(pending?'warm':'')+'">'+(busy?'Processing…':done?'Completed':pending?'Awaiting approval':'Ready')+'</span></div><div class="metrics">'+stats+'</div><h3>Agent workflow</h3><div class="flow">'+flow+'</div>'+content;
 $('case').querySelectorAll('button').forEach(b=>b.disabled=busy);
 $('count').textContent=r.length+' events';
 $('events').innerHTML=started?'':'<div class="empty"><svg viewBox="0 0 280 100" fill="none" stroke="#a2bbaf" stroke-width="1.6"><path d="M18 50H262" stroke-dasharray="4 5"/><g fill="#edf6f2"><rect x="39" y="29" width="42" height="42" rx="10"/><rect x="199" y="29" width="42" height="42" rx="10"/></g><path d="M50 44h20M50 50h16M50 56h12M210 44h20M210 50h16M210 56h12"/><circle cx="140" cy="50" r="36" fill="#e4f4ec" stroke="none"/><path d="M140 27l18 8v15q0 13-18 23-18-10-18-23V35Z" fill="white" stroke="#087560"/><path d="M131 49l6 6 12-13" stroke="#087560" stroke-width="3"/></svg><h3>No events yet</h3><p>Start an investigation to inspect each decision and its SHA-256 hash.</p></div>';
 r.forEach((e,i)=>{const d=document.createElement('details');d.innerHTML='<summary><span class="num">0'+(i+1)+'</span><div>'+esc(titles[e.event]||e.event)+'<div class="hash">'+esc(e.actor)+' · '+esc(e.hash.slice(0,10))+'…</div></div></summary><pre></pre>';d.querySelector('pre').textContent=JSON.stringify(e,null,2);$('events').append(d)});
 $('controls').style.display=started&&!busy?'flex':'none';$('message').textContent='';
}
function canonical(o){return o&&typeof o==='object'?(Array.isArray(o)?o.map(canonical):Object.fromEntries(Object.keys(o).sort().map(k=>[k,canonical(o[k])]))):o}
async function digest(e){
 const bytes=new TextEncoder().encode(JSON.stringify([e.prev_hash,e.ts,e.run_id,e.event,e.actor,canonical(e.payload)]));
 return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('')
}
async function valid(rows){
 let prev='0'.repeat(64);
 for(const e of rows){if(e.prev_hash!==prev||e.hash!==await digest(e))return false;prev=e.hash}
 return true
}
async function action(a){
 if(busy)return;
 const k=selected;
 if(a==='reset'){delete runs[k];save();draw();return}
 busy=true;draw();
 try{
 let rows=(runs[k]||[]).slice();
 if(!await valid(rows))throw Error('Integrity check failed. Reset this demo.');
 let seq=a==='start'?data[k].slice(0,k==='approve'?5:undefined):data[a].slice(5);
 let id=rows[0]?.run_id||crypto.randomUUID().slice(0,12);
 for(const row of seq){
 const e={...row,run_id:id,ts:new Date().toISOString(),prev_hash:rows.at(-1)?.hash||'0'.repeat(64)};
 e.hash=await digest(e);rows.push(e);runs[k]=rows;draw();await new Promise(resolve=>setTimeout(resolve,160))
 }
 busy=false;save();draw();
 }catch(e){busy=false;draw();$('message').textContent=e.message}
}
$('case').onclick=e=>{if(e.target.dataset.action)action(e.target.dataset.action)};
$('services').onclick=e=>{const b=e.target.closest('button');if(b&&!busy){selected=b.dataset.service;save();draw()}};
$('verify').onclick=async()=>{$('message').textContent=await valid(runs[selected])?'Verified · All hashes match the event chain.':'Integrity check failed.'};
$('reset').onclick=()=>{runs={};selected='approve';save();draw()};
$('download').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(runs[selected],null,2)],{type:'application/json'}));a.download=names[selected]+'-audit.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)};
fetch('runs.json').then(r=>r.json()).then(async d=>{data=d;for(const k in names)metrics[k]=JSON.parse(d[k][2].payload.result);try{let s=JSON.parse(sessionStorage.getItem('ops-v1'));if(s&&Object.hasOwn(names,s.selected)){selected=s.selected;for(const k in names){let r=s.runs[k];if(r?.length&&await valid(r))runs[k]=r}}}catch{}draw()}).catch(()=>{$('case').textContent='Could not load simulation data. Refresh to retry.'});

const $=s=>document.querySelector(s), esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function api(url,opt={}){const r=await fetch(url,{credentials:'same-origin',...opt});let d={};try{d=await r.json()}catch{}
 if(!r.ok)throw new Error(d.error||r.statusText);return d}
const post=(u,b)=>api(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});
const badge=s=>`<span class="badge ${esc(s)}">${esc(s)}</span>`;
const kb=n=>n>1048576?(n/1048576).toFixed(1)+' MB':Math.ceil(n/1024)+' KB';
const MODS=[['dashboard','▦','Dashboard'],['vault','🗄','Evidence Vault'],['acquire','⬆','Acquisition Portal'],['verify','✔','Integrity Verification'],
 ['hash','#','Hash Laboratory'],['custody','⛓','Chain of Custody'],['cases','📁','Case Management'],['audit','📋','Audit Center'],['reports','📄','Reports']];
document.querySelector('#nav .nav-links').innerHTML=MODS.map(m=>`<a data-m="${m[0]}" onclick="go('${m[0]}')"><span class="nav-icon">${m[1]}</span><span class="lbl">${m[2]}</span></a>`).join('');

async function auth(kind){const u=$('#lu').value,p=$('#lp').value;$('#lmsg').textContent='';
 try{await post('/api/auth/'+kind,{username:u,password:p});if(kind==='register'){$('#lmsg').textContent='Registered — now sign in.';return}boot()}catch(e){$('#lmsg').textContent=e.message}}
async function logout(){await post('/api/auth/logout',{});location.reload()}
async function boot(){try{const m=await api('/api/auth/me');$('#login').classList.add('hidden');$('#app').classList.remove('hidden');$('#who').textContent=m.username+' ('+m.role+')';go('dashboard')}catch{}}
function go(m){document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.dataset.m===m));$('#title').textContent=MODS.find(x=>x[0]===m)[2];
 $('#view').innerHTML='Loading…';V[m]().catch(e=>$('#view').innerHTML=`<div class="msg err">${esc(e.message)}</div>`)}
const evTable=(rows,act)=>`<table><tr><th>ID</th><th>Name</th><th>Size</th><th>SHA-256</th><th>Status</th><th>Acquired</th><th></th></tr>`+rows.map(e=>`<tr><td>${e.evidence_code}</td><td>${esc(e.name)}<br><small>${esc(e.description)}</small></td><td>${kb(e.size)}</td><td class="hash">${e.sha256}</td><td>${badge(e.status)}</td><td>${e.created_at}</td><td>${act(e)}</td></tr>`).join('')+`</table>`;
const evOptions=async()=>(await api('/api/evidence')).map(e=>`<option value="${e.id}">${e.evidence_code} – ${esc(e.name)}</option>`).join('');

const V={
async dashboard(){const d=await api('/api/dashboard');const s=(n,l)=>`<div class="card stat"><b>${n}</b><span>${l}</span></div>`;
 $('#view').innerHTML=`<div class="grid">${s(d.evidence,'Evidence items')}${s(d.cases,'Cases')}${s(d.verified,'Verified')}${s(d.tampered,'Tampered')}${s(d.missing,'Missing')}${s(d.custody,'Custody records')}</div>
 <div class="card"><h3>Recent activity</h3><table>${d.recent.map(a=>`<tr><td>${a.created_at}</td><td>${esc(a.action)}</td><td>${esc(a.detail)}</td></tr>`).join('')}</table></div>`},
async vault(){$('#view').innerHTML=`<div class="card"><input id="q" placeholder="Search name, ID, hash, description…" oninput="vaultLoad()"><div id="vl"></div></div>`;vaultLoad()},
async acquire(){$('#view').innerHTML=`<div class="card" style="max-width:560px"><input type="file" id="f"><input id="d" placeholder="Description"><input id="s" placeholder="Source (device, location, URL…)"><input id="c" placeholder="Collected by">
 <button onclick="upload()">Acquire evidence</button><div id="m" class="msg"></div></div>`},
async verify(){const o=await evOptions();$('#view').innerHTML=`<div class="card" style="max-width:640px"><select id="e">${o}</select><button onclick="runVerify()">Verify integrity</button><div id="m" class="msg"></div></div>`},
async hash(){$('#view').innerHTML=`<div class="two"><div class="card"><h3>Generate SHA-256</h3><input type="file" id="hf"><textarea id="ht" rows="3" placeholder="…or paste text"></textarea>
 <button onclick="genHash()">Generate</button><div id="ho" class="hash msg"></div></div>
 <div class="card"><h3>Compare hashes</h3><input id="ha" placeholder="Hash A"><input id="hb" placeholder="Hash B"><button onclick="cmpHash()">Compare</button><div id="hc" class="msg"></div></div></div>`},
async custody(){const o=await evOptions();$('#view').innerHTML=`<div class="two"><div class="card"><select id="e" onchange="custLoad()">${o}</select><div id="cl"></div></div>
 <div class="card"><h3>Add record</h3><input id="ca" placeholder="Action (e.g. TRANSFERRED, ANALYSED)"><input id="cf" placeholder="From"><input id="ct" placeholder="To"><input id="cloc" placeholder="Location"><textarea id="cn" placeholder="Notes"></textarea><button onclick="custAdd()">Record</button><div id="m" class="msg"></div></div></div>`;custLoad()},
async cases(){const c=await api('/api/cases'),o=await evOptions();$('#view').innerHTML=`<div class="two"><div class="card"><h3>New case</h3><input id="t" placeholder="Title"><textarea id="d" placeholder="Description"></textarea><button onclick="newCase()">Create</button>
 <h3>Assign evidence</h3><select id="cs">${c.map(x=>`<option value="${x.id}">${x.case_number} – ${esc(x.title)}</option>`).join('')}</select><select id="ce">${o}</select><button onclick="assign()">Assign</button><div id="m" class="msg"></div></div>
 <div class="card"><table><tr><th>Case</th><th>Title</th><th>Status</th><th>Evidence</th></tr>${c.map(x=>`<tr><td>${x.case_number}</td><td>${esc(x.title)}</td><td>${x.status}</td><td>${x.evidence_count}</td></tr>`).join('')}</table></div></div>`},
async audit(){const a=await api('/api/audit-logs');$('#view').innerHTML=`<div class="card"><table><tr><th>Time (UTC)</th><th>User</th><th>Action</th><th>Detail</th><th>IP</th></tr>${a.map(x=>`<tr><td>${x.created_at}</td><td>${esc(x.user)}</td><td>${esc(x.action)}</td><td>${esc(x.detail)}</td><td>${esc(x.ip)}</td></tr>`).join('')}</table></div>`},
async reports(){const o=await evOptions();$('#view').innerHTML=`<div class="card" style="max-width:560px"><h3>PDF report</h3><select id="e"><option value="">All evidence</option>${o}</select><button onclick="location='/api/reports'+($('#e').value?'?evidence_id='+$('#e').value:'')">Download PDF</button></div>`}};

async function vaultLoad(){const r=await api('/api/evidence?q='+encodeURIComponent($('#q')?.value||''));
 $('#vl').innerHTML=evTable(r,e=>`<button class="sm" onclick="location='/api/evidence/${e.id}/download'">Download</button>`)}
async function upload(){const f=$('#f').files[0];if(!f)return $('#m').textContent='Choose a file';const fd=new FormData();fd.append('file',f);fd.append('description',$('#d').value);fd.append('source',$('#s').value);fd.append('collected_by',$('#c').value);
 try{const e=await api('/api/evidence',{method:'POST',body:fd});$('#m').innerHTML=`Stored as <b>${e.evidence_code}</b><div class="hash">${e.sha256}</div>`}catch(x){$('#m').textContent=x.message}}
async function runVerify(){try{const r=await post('/api/evidence/'+$('#e').value+'/verify',{});$('#m').innerHTML=`${badge(r.result)}<div class="hash">Original: ${r.original_hash}<br>Computed: ${r.computed_hash||'—'}</div>`}catch(x){$('#m').textContent=x.message}}
async function genHash(){const f=$('#hf').files[0];try{let r;if(f){const fd=new FormData();fd.append('file',f);r=await api('/api/hash/generate',{method:'POST',body:fd})}else r=await post('/api/hash/generate',{text:$('#ht').value});$('#ho').textContent=r.sha256}catch(x){$('#ho').textContent=x.message}}
async function cmpHash(){const r=await post('/api/hash/compare',{a:$('#ha').value,b:$('#hb').value});$('#hc').innerHTML=badge(r.match?'Verified':'Tampered')+(r.match?' Hashes match':' Hashes differ')}
async function custLoad(){const id=$('#e').value;if(!id)return;const r=await api(`/api/evidence/${id}/custody`);$('#cl').innerHTML=`<table>${r.map(x=>`<tr><td>${x.created_at}</td><td><b>${esc(x.action)}</b><br>${esc(x.from_person)} → ${esc(x.to_person)} ${esc(x.location)}<br><small>${esc(x.notes)}</small></td></tr>`).join('')}</table>`}
async function custAdd(){try{await post(`/api/evidence/${$('#e').value}/custody`,{action:$('#ca').value,from_person:$('#cf').value,to_person:$('#ct').value,location:$('#cloc').value,notes:$('#cn').value});custLoad();$('#m').textContent='Recorded'}catch(x){$('#m').textContent=x.message}}
async function newCase(){try{await post('/api/cases',{title:$('#t').value,description:$('#d').value});go('cases')}catch(x){$('#m').textContent=x.message}}
async function assign(){try{await post(`/api/cases/${$('#cs').value}/evidence`,{evidence_id:+$('#ce').value});go('cases')}catch(x){$('#m').textContent=x.message}}
boot();

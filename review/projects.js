"use strict";
const $=id=>document.getElementById(id),el=(t,s)=>{const e=document.createElement(t);if(s!==undefined)e.textContent=s;return e};
let doc,schema,tab="scenes",dirty=false,busy=false;
const tabs=[["scenes","Scenes"],["shots","Shots"],["assets","Assets"],["materials","Materials"],["settings","Render settings"],["brief","Brief"]];
async function api(path,data){const r=await fetch(path,data===undefined?{cache:"no-store"}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});const d=await r.json();if(!r.ok)throw Error(d.error||r.status);return d}
function status(t){$("status").textContent=t}
function changed(){dirty=true;$("revisionInfo").textContent="Unsaved changes · save a new revision before rendering";$("render").disabled=true}
function defValue(d){if("const" in d)return d.const;if(d.enum)return d.enum[0];if(d.type==="array")return Array.from({length:d.minItems||0},()=>defValue(d.items));if(d.type==="object")return Object.fromEntries((d.required||[]).map(k=>[k,defValue(d.properties[k])]));if(d.type==="boolean")return false;if(d.type==="integer"||d.type==="number")return d.minimum===undefined?0:Math.max(0,d.minimum);return ""}
function control(parent,key,value,d,set,required=true,depth=0){
 if(d.type==="object"||d.type==="array"){
  const details=el("details"),title=el("summary",key.replaceAll("_"," ")+(Array.isArray(value)?" · "+value.length:""));details.append(title);details.open=depth<2;parent.append(details);
  if(value===undefined){const b=el("button","Enable "+key);b.onclick=()=>{set(defValue(d));changed();details.open=true;draw()};details.append(b);return}
  if(!required){const b=el("button","Remove "+key);b.className="danger";b.onclick=()=>{set(undefined);changed();draw()};details.append(b)}
  if(d.type==="object"){for(const [k,p] of Object.entries(d.properties||{})){control(details,k,value[k],p,v=>{if(v===undefined)delete value[k];else value[k]=v},(d.required||[]).includes(k),depth+1)}}
  else if(d.items.type==="object"){value.forEach((v,i)=>{const box=el("div");control(box,v.id||v.instance||String(i+1),v,d.items,x=>value[i]=x,true,depth+1);const b=el("button","Remove item");b.className="danger";b.onclick=()=>{value.splice(i,1);changed();draw()};box.append(b);details.append(box)});const b=el("button","Add item");b.onclick=()=>{value.push(defValue(d.items));changed();draw()};details.append(b)}
  else{const a=el("textarea");a.rows=3;a.value=JSON.stringify(value);a.onchange=()=>{try{const v=JSON.parse(a.value);if(!Array.isArray(v))throw Error("Expected array");set(v);a.setCustomValidity("");changed()}catch(e){a.setCustomValidity(e.message);a.reportValidity()}};a.style.width="100%";details.append(a)}
  return;
 }
 const l=el("label");l.className="field";l.append(el("span",key.replaceAll("_"," ")));let input;
 if(d.enum||d.type==="boolean"){input=el("select");for(const v of [...(required?[]:[""]),...(d.enum||[true,false])])input.add(new Option(v===""?"Default":String(v),String(v)));input.value=value===undefined?"":String(value)}
 else{input=el("input");input.type=["integer","number"].includes(d.type)?"number":"text";input.step=d.type==="integer"?"1":"any";if(d.minimum!==undefined)input.min=d.minimum;if(d.maximum!==undefined)input.max=d.maximum;input.value=value??"";input.required=required;input.placeholder=required?"Required":"Default"}
 input.onchange=()=>{const v=input.value;set(v===""&&!required?undefined:d.type==="boolean"?v==="true":["integer","number"].includes(d.type)?Number(v):v);changed()};l.append(input);parent.append(l)
}
function draw(){const p=$("fields");p.replaceChildren();$("tabs").replaceChildren();for(const [k,t] of tabs){const b=el("button",t);b.classList.toggle("active",tab===k);b.onclick=()=>{if(valid()){tab=k;draw()}};$("tabs").append(b)}
 if(tab==="brief"){const a=el("textarea");a.value=JSON.stringify(doc.brief,null,2);a.rows=12;a.style.width="100%";a.onchange=()=>{try{doc.brief=JSON.parse(a.value);a.setCustomValidity("");changed()}catch(e){a.setCustomValidity(e.message);a.reportValidity()}};p.append(a);return}
 if(tab==="settings"){for(const k of ["fps","resolution","render"])control(p,k,doc.production[k],schema.production.properties[k],v=>{doc.production[k]=v},k!=="render");return}
 const source=["assets","materials"].includes(tab)?doc.assets:doc.production,def=source===doc.assets?schema.assets:schema.production;control(p,tab,source[tab],def.properties[tab],v=>source[tab]=v)
}
function valid(){return [...$("fields").querySelectorAll("input,textarea,select")].every(x=>x.checkValidity()||x.reportValidity())}
function discard(){return !dirty||confirm("Discard unsaved changes?")}
async function list(id){const projects=await api("/api/projects");$("projects").replaceChildren(new Option("Select a project",""));for(const p of projects)$("projects").add(new Option(p.title,p.id));if(id)$("projects").value=id}
async function open(id,rev){if(!id)return;doc=await api("/api/projects/document?id="+encodeURIComponent(id)+(rev?"&revision="+rev:""));dirty=false;$("workspace").hidden=false;$("create").hidden=true;$("name").textContent=doc.project.title;$("revisions").replaceChildren();for(const r of [...doc.project.revisions].reverse())$("revisions").add(new Option(r.id.slice(0,8)+" · "+r.note,r.id));$("revisions").value=doc.revision;$("revisionInfo").textContent="Revision "+doc.revision.slice(0,8)+(doc.revision===doc.project.head?" · Latest":" · Historical revision (read only)");$("save").disabled=doc.revision!==doc.project.head;$("render").disabled=false;$("result").hidden=true;draw()}
async function action(fn){if(busy)return;busy=true;try{await fn()}catch(e){status(e.message)}finally{busy=false}}
$("new").onclick=()=>{$("create").hidden=!$("create").hidden};
$("projectTitle").oninput=()=>{$("projectId").value=$("projectTitle").value.toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"").slice(0,64)};
$("create").onsubmit=e=>{e.preventDefault();action(async()=>{if(!discard())return;const p=await api("/api/projects/create",{id:$("projectId").value,title:$("projectTitle").value,template:$("template").value});await list(p.id);await open(p.id);status("Project created")})};
$("open").onclick=()=>action(async()=>{if(discard())await open($("projects").value)});
$("loadRevision").onclick=()=>action(async()=>{if(discard())await open(doc.project.id,$("revisions").value)});
$("latest").onclick=()=>action(async()=>{if(discard())await open(doc.project.id)});
$("save").onclick=()=>action(async()=>{if(!valid())return;const p=await api("/api/projects/save",{id:doc.project.id,base:doc.revision,production:doc.production,assets:doc.assets,brief:doc.brief,note:$("note").value||"Edited scene"});await open(p.id);status("Saved new revision")});
$("render").onclick=()=>action(async()=>{if(dirty)return;const j=await api("/api/projects/render",{id:doc.project.id,revision:doc.revision});status("Render submitted · "+j.id.slice(0,8));$("render").disabled=true;try{for(;;){await new Promise(r=>setTimeout(r,2000));const job=(await api("/api/jobs")).find(x=>x.id===j.id);if(!job)continue;status(job.stage+(job.error?" — "+job.error:""));if(job.status==="complete"||job.status==="failed"){if(job.review){$("result").href="/"+job.review;$("result").hidden=false}break}}}finally{$("render").disabled=dirty}});
window.addEventListener("beforeunload",e=>{if(dirty){e.preventDefault();e.returnValue=""}});
action(async()=>{schema=await api("/api/projects/schema");for(const n of await api("/api/projects/templates"))$("template").add(new Option(n,n));await list();status("Select or create a project.")});

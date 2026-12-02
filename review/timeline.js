import {dims,validate,sample} from './timeline-model.js';
const el=id=>document.getElementById(id);
let doc={frames:62,fps:24,tracks:[]},selected=null,frame=1,timer=null;
const message=s=>el('status').textContent=s;
function save(){localStorage.setItem('studio:timeline',JSON.stringify(doc))}
function button(label,fn){const b=document.createElement('button');b.textContent=label;b.onclick=fn;return b}
function pct(f){return 100*(f-1)/Math.max(1,doc.frames-1)+'%'}
function setFrame(f){frame=Math.max(1,Math.min(doc.frames,f));el('scrub').value=frame;el('current').textContent=frame;document.querySelectorAll('.cursor').forEach(c=>c.style.left=pct(frame));el('viewport').contentWindow.postMessage({timelineFrame:frame},location.origin)}
function inspector(){
 const p=el('inspector');p.replaceChildren();if(!selected){p.textContent='Select a keyframe';return}
 const {t,k}=selected;const n=document.createElement('span');n.textContent=t.target+' · '+t.property+' · F'+k.frame;p.append(n);
 k.value.forEach((v,i)=>{const a=document.createElement('input');a.type='number';a.step=t.property==='visibility'?1:.01;a.value=v;a.setAttribute('aria-label',['X','Y','Z'][i]);a.onchange=()=>{let x=Number(a.value);if(a.value!==''&&Number.isFinite(x)&&(t.property!=='visibility'||[0,1].includes(x))){k.value[i]=x;save()}else a.value=k.value[i]};p.append(a)});
 const s=document.createElement('select');for(const mode of t.property==='visibility'?['step']:['step','linear','smooth'])s.add(new Option(mode,mode));s.value=k.interpolation??'linear';s.onchange=()=>{k.interpolation=s.value;save()};
 p.append(s,button('Delete key',()=>{if(t.keys.length===1)return message('Remove the track instead');t.keys=t.keys.filter(x=>x!==k);selected=null;save();render()}))
}
function render(){
 el('frames').value=doc.frames;el('fps').value=doc.fps;el('scrub').max=doc.frames;el('tracks').replaceChildren();
 for(const t of doc.tracks){
  const row=document.createElement('div');row.className='track';const label=document.createElement('label');label.textContent=t.target+' · '+t.property+' ';
  label.append(button('+ key',()=>{if(t.keys.some(k=>k.frame===frame))return message('A key already exists at this frame');const k={frame,value:sample(t,frame),interpolation:t.property==='visibility'?'step':'linear'};t.keys.push(k);t.keys.sort((a,b)=>a.frame-b.frame);selected={t,k};save();render()}),button('Remove',()=>{doc.tracks=doc.tracks.filter(x=>x!==t);selected=null;save();render()}));
  const lane=document.createElement('div');lane.className='lane';const cursor=document.createElement('div');cursor.className='cursor';lane.append(cursor);
  const position=e=>Math.round(1+(e.clientX-lane.getBoundingClientRect().left)/lane.clientWidth*(doc.frames-1));
  lane.onclick=e=>{if(e.target===lane)setFrame(position(e))};
  for(const k of t.keys){
   const b=button('',()=>{});b.className='key'+(selected?.k===k?' active':'');b.title='Frame '+k.frame;b.setAttribute('aria-label',b.title);b.style.left=pct(k.frame);
   b.onpointerdown=e=>{e.stopPropagation();selected={t,k};setFrame(k.frame);b.setPointerCapture(e.pointerId);inspector()};
   b.onpointermove=e=>{if(!b.hasPointerCapture(e.pointerId))return;const f=Math.max(1,Math.min(doc.frames,position(e)));if(!t.keys.some(x=>x!==k&&x.frame===f)){k.frame=f;b.style.left=pct(f);setFrame(f)}};
   b.onpointerup=b.onpointercancel=()=>{t.keys.sort((a,b)=>a.frame-b.frame);save();render()};lane.append(b)
  }
  row.append(label,lane);el('tracks').append(row)
 }
 setFrame(frame);inspector()
}
el('add').onclick=()=>{const target=el('target').value.trim(),property=el('property').value;if(!target||doc.tracks.some(t=>t.target===target&&t.property===property))return message('Enter a unique object/property pair');const t={target,property,keys:[{frame,value:Array(dims[property]).fill(['scale','visibility'].includes(property)?1:0),interpolation:property==='visibility'?'step':'linear'}]};doc.tracks.push(t);selected={t,k:t.keys[0]};save();render()};
el('scrub').oninput=e=>setFrame(Number(e.target.value));
for(const key of ['frames','fps'])el(key).onchange=()=>{try{doc=validate({...doc,[key]:Number(el(key).value)});save()}catch(e){message(e.message)}render()};
el('play').onclick=()=>{if(timer){clearInterval(timer);timer=null;el('play').textContent='Play'}else{timer=setInterval(()=>setFrame(frame===doc.frames?1:frame+1),1000/doc.fps);el('play').textContent='Pause'}};
el('export').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(doc,null,2)],{type:'application/json'}));a.download='timeline.json';a.click();URL.revokeObjectURL(a.href)};
el('import').onclick=()=>el('file').click();
el('file').onchange=async()=>{try{doc=validate(JSON.parse(await el('file').files[0].text()));selected=null;save();render()}catch(e){message(e.message)}el('file').value=''};
try{doc=validate(JSON.parse(localStorage.getItem('studio:timeline')||'null'))}catch{}
render();fetch('/api/jobs').then(r=>r.json()).then(j=>{for(const b of j.filter(x=>x.status==='complete'))el('builds').add(new Option(b.module+' · '+b.id.slice(0,8),b.id))});
message('Choose a source build and apply timeline changes.');el('apply').disabled=false;

el('apply').onclick=async()=>{
 const b=el('apply');b.disabled=true;
 try{
  const r=await fetch('/api/timeline',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({source:el('builds').value,timeline:validate(doc)})});
  const data=await r.json();if(!r.ok)throw Error(data.error);
  let j;
  do{await new Promise(resolve=>setTimeout(resolve,700));j=(await fetch('/api/jobs').then(r=>r.json())).find(x=>x.id===data.id);message(j?.stage||'Queued')}while(j&&['queued','running'].includes(j.status));
  if(j?.status!=='complete')throw Error(j?.error||'Build failed');
  el('viewport').contentWindow.postMessage({geometryJob:data.id},location.origin);
  el('reference').textContent='Applied timeline · '+data.id.slice(0,8);
  message('Timeline applied successfully');
 }catch(e){message(e.message)}finally{b.disabled=false}
};

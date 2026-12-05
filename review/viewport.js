const el=id=>document.getElementById(id),canvas=el('view'),gl=canvas.getContext('webgl2');
if(!gl)throw Error('WebGL 2 unavailable');
function shader(type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s}
const program=gl.createProgram();
gl.attachShader(program,shader(gl.VERTEX_SHADER,`#version 300 es
in vec3 pos;uniform vec3 right,up,forward,center;uniform vec2 scale;out vec3 world;
void main(){world=pos;vec3 p=pos-center;gl_Position=vec4(dot(p,right)*scale.x,dot(p,up)*scale.y,dot(p,forward)*.12,1.);}`));
gl.attachShader(program,shader(gl.FRAGMENT_SHADER,`#version 300 es
precision highp float;in vec3 world;uniform vec3 color;out vec4 pixel;
void main(){vec3 n=normalize(cross(dFdx(world),dFdy(world)));float light=.38+.62*abs(dot(n,normalize(vec3(.4,-.6,.7))));pixel=vec4(pow(max(color*light,vec3(0.)),vec3(.4545)),1.);}`));
gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));gl.useProgram(program);
const u=Object.fromEntries(['right','up','forward','center','scale','color'].map(n=>[n,gl.getUniformLocation(program,n)]));
const vb=gl.createBuffer(),ib=gl.createBuffer(),vao=gl.createVertexArray();gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,vb);const loc=gl.getAttribLocation(program,'pos');gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,3,gl.FLOAT,false,0,0);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ib);
let previewEdits=[],loadedConfig={},morphRegions=null;
let mesh,positions,frame=0,yaw=0,pitch=.08,zoom=1,pan=[0,0],playing=false,last=0,carry=0;
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>{const l=Math.hypot(...a);return a.map(x=>x/l)};
function previewData(source){
 if(!previewEdits.length||!mesh)return source;
 const data=new Float32Array(source);
 for(const edit of previewEdits){
  let offset=0;
  for(const part of mesh.parts){
   if(part.name===edit.part){
    const start=offset*3,end=(offset+part.count)*3;
    // The world-space evaluated mesh moves with the root. Locate shoulders
    // relative to the current garment center, not the world origin.
    let minY=Infinity,maxY=-Infinity,minX=Infinity,maxX=-Infinity;
    for(let i=start;i<end;i+=3){minX=Math.min(minX,source[i]);maxX=Math.max(maxX,source[i]);minY=Math.min(minY,source[i+1]);maxY=Math.max(maxY,source[i+1])}
    const shift=[(minX+maxX)/2,(minY+maxY)/2,0];
    const ratio=edit.value/(loadedConfig[edit.id]||edit.default)-1;
    for(let i=start;i<end;i+=3){
     let delta=0;
     for(const c of edit.centers){
      const d=c.map((v,j)=>source[i+j]-v-shift[j]);
      const w=Math.exp(-1.5*d.reduce((sum,v,j)=>sum+(v/edit.radius[j])**2,0));
      delta+=d[edit.axis]*ratio*w;
     }
     data[i+edit.axis]+=delta;
    }
   }
   offset+=part.count;
  }
 }
 return data;
}
function draw(){if(!mesh)return;const w=Math.round(canvas.clientWidth*devicePixelRatio),h=Math.round(canvas.clientHeight*devicePixelRatio);if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}gl.viewport(0,0,w,h);gl.clearColor(.07,.105,.15,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.useProgram(program);gl.bindVertexArray(vao);
const data=previewData(positions.subarray(frame*mesh.vertices*3,(frame+1)*mesh.vertices*3));gl.bindBuffer(gl.ARRAY_BUFFER,vb);gl.bufferData(gl.ARRAY_BUFFER,data,gl.DYNAMIC_DRAW);
let mn=[Infinity,Infinity,Infinity],mx=[-Infinity,-Infinity,-Infinity];for(let i=0;i<data.length;i+=3)for(let j=0;j<3;j++){mn[j]=Math.min(mn[j],data[i+j]);mx[j]=Math.max(mx[j],data[i+j])}
const center=mn.map((x,i)=>(x+mx[i])/2),eye=[Math.cos(yaw)*Math.cos(pitch),Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch)],forward=eye.map(x=>-x),right=norm(cross(forward,[0,0,1])),up=cross(right,forward);for(let i=0;i<3;i++)center[i]+=right[i]*pan[0]+up[i]*pan[1];
gl.uniform3fv(u.center,center);gl.uniform3fv(u.forward,forward);gl.uniform3fv(u.right,right);gl.uniform3fv(u.up,up);gl.uniform2f(u.scale,zoom*2/2.15*h/w,zoom*2/2.15);for(const part of mesh.parts){gl.uniform3fv(u.color,part.color);gl.drawElements(gl.TRIANGLES,part.length,gl.UNSIGNED_INT,part.first*4)}el('timeline').value=frame;el('frame').textContent='Frame '+mesh.frames[frame]+' / '+mesh.frames.length}
let loadGeneration=0;
async function load(id){const generation=++loadGeneration;playing=false;el('play').textContent='Play';el('status').textContent='Loading evaluated mesh…';const base='/runs/'+id+'/viewport/';const get=async name=>{const r=await fetch(base+name,{cache:'no-store'});if(!r.ok)throw Error(name+' unavailable');return r};const [m,p,i,cfg]=await Promise.all([get('mesh.json').then(r=>r.json()),get('positions.bin').then(r=>r.arrayBuffer()),get('indices.bin').then(r=>r.arrayBuffer()),fetch('/runs/'+id+'/configuration.json',{cache:'no-store'}).then(r=>r.ok?r.json():{})]);if(generation!==loadGeneration)return;if(p.byteLength!==m.vertices*m.frames.length*12)throw Error('Invalid vertex data');mesh=m;loadedConfig=cfg;positions=new Float32Array(p);gl.bindVertexArray(vao);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ib);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint32Array(i),gl.STATIC_DRAW);frame=Math.min(frame,m.frames.length-1);el('timeline').max=m.frames.length-1;el('status').textContent=m.vertices.toLocaleString()+' evaluated vertices · '+m.frames.length+' frames · '+m.fps+' fps · Build '+id.slice(0,8);draw();window.parent.postMessage({geometryLoaded:id},location.origin)}
function camera(y,p){yaw=y;pitch=p;pan=[0,0];zoom=1;draw()}
el('side').onclick=()=>camera(0,.08);el('front').onclick=()=>camera(-Math.PI/2,.08);el('quarter').onclick=()=>camera(-Math.PI/3,.16);el('reset').onclick=()=>camera(0,.08);
el('timeline').oninput=e=>{playing=false;el('play').textContent='Play';frame=Number(e.target.value);draw()};el('play').onclick=()=>{playing=!playing;last=0;carry=0;el('play').textContent=playing?'Pause':'Play'};
let drag=null;canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)};canvas.onpointerup=canvas.onpointercancel=()=>drag=null;canvas.onpointermove=e=>{if(!drag)return;let dx=e.clientX-drag[0],dy=e.clientY-drag[1];drag=[e.clientX,e.clientY];if(e.shiftKey){pan[0]-=dx/250/zoom;pan[1]+=dy/250/zoom}else{yaw-=dx*.008;pitch=Math.max(-1.45,Math.min(1.45,pitch+dy*.008))}draw()};canvas.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(.35,Math.min(8,zoom*Math.exp(-e.deltaY*.001)));draw()},{passive:false});new ResizeObserver(draw).observe(canvas);
function tick(t){if(playing&&mesh){if(last)carry+=(t-last)/1000*mesh.fps*Number(el('speed').value);if(carry>=1){frame=(frame+Math.floor(carry))%mesh.frames.length;carry%=1;draw()}last=t}requestAnimationFrame(tick)}requestAnimationFrame(tick);
async function init(){const jobs=await fetch('/api/jobs').then(r=>r.json());for(const j of jobs){if(j.status!=='complete')continue;const r=await fetch('/runs/'+j.id+'/viewport/mesh.json');if(!r.ok)continue;const o=document.createElement('option');o.value=j.id;o.textContent=j.module+' · '+j.id.slice(0,8);el('jobs').append(o)}const id=new URL(location.href).searchParams.get('job');if(id)el('jobs').value=id;if(!el('jobs').value)throw Error('No completed geometry exports yet');if(loadGeneration===0)await load(el('jobs').value)}
window.addEventListener('message',e=>{if(e.origin!==location.origin||e.source!==window.parent)return;if(Array.isArray(e.data?.previewEdits)){previewEdits=e.data.previewEdits;draw();return}if(Number.isInteger(e.data?.timelineFrame)&&mesh){playing=false;el('play').textContent='Play';frame=Math.max(0,Math.min(mesh.frames.length-1,e.data.timelineFrame-1));draw();return}const id=e.data?.geometryJob;if(typeof id!=='string'||! /^[a-f0-9]{32}$/.test(id))return;let option=[...el('jobs').options].find(o=>o.value===id);if(!option){option=document.createElement('option');option.value=id;option.textContent='Live · '+id.slice(0,8);el('jobs').append(option)}el('jobs').value=id;load(id).catch(e=>{el('status').textContent=e.message;window.parent.postMessage({geometryError:id,error:e.message},location.origin)})});
el('open').onclick=()=>load(el('jobs').value).catch(e=>el('status').textContent=e.message);init().catch(e=>el('status').textContent=e.message);

import {useState} from "react";
type ObjectProxy={id:string;asset:string;transform?:{location?:number[];rotation?:number[];scale?:number[]}};
export function SceneViewport({objects,onMove}:{objects:ObjectProxy[];onMove:(i:number,location:number[])=>void}){
 const [selected,setSelected]=useState(0),[yaw,setYaw]=useState(35),[pitch,setPitch]=useState(25),[zoom,setZoom]=useState(75);
 const project=(p:number[])=>{const a=yaw*Math.PI/180,b=pitch*Math.PI/180;const x=p[0]*Math.cos(a)-p[1]*Math.sin(a),y=p[0]*Math.sin(a)+p[1]*Math.cos(a);return [240+x*zoom,160-(p[2]*Math.cos(b)-y*Math.sin(b))*zoom,y];};
 const current=objects[selected];
 const items=objects.map((o,i)=>({o,i,p:project(o.transform?.location??[0,0,0])})).sort((a,b)=>a.p[2]-b.p[2]);
 return <section><h3>Interactive scene layout</h3><p>Position proxies, not evaluated Blender geometry.</p><div className="rw-context"><label>Orbit<input type="range" min="-180" max="180" value={yaw} onChange={e=>setYaw(+e.target.value)}/></label><label>Elevation<input type="range" min="0" max="80" value={pitch} onChange={e=>setPitch(+e.target.value)}/></label><label>Zoom<input type="range" min="10" max="250" value={zoom} onChange={e=>setZoom(+e.target.value)}/></label></div><svg viewBox="0 0 480 320" role="img" aria-label="Scene position proxies" style={{width:"100%",maxHeight:400,background:"#20282c",borderRadius:8}}>
 {Array.from({length:11},(_,i)=>i-5).map(n=>{const a=project([n,-5,0]),b=project([n,5,0]),c=project([-5,n,0]),d=project([5,n,0]);return <g key={n} stroke="#536168"><line x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]}/><line x1={c[0]} y1={c[1]} x2={d[0]} y2={d[1]}/></g>;})}
 {items.map(({o,i,p})=><g key={o.id} onClick={()=>setSelected(i)} style={{cursor:"pointer"}}><circle cx={p[0]} cy={p[1]} r={i===selected?10:7} fill={i===selected?"#f3bd7b":"#8bc4cd"}/><text x={p[0]+12} y={p[1]} fill="white" fontSize="11">{o.id}</text></g>)}</svg>
 <label>Object<select value={selected} onChange={e=>setSelected(+e.target.value)}>{objects.map((o,i)=><option key={o.id} value={i}>{o.id}</option>)}</select></label>{current&&<div className="rw-context">{(current.transform?.location??[0,0,0]).map((v,axis)=><label key={axis}>Object {["X","Y","Z"][axis]} (m)<input type="number" step=".01" value={v} onChange={e=>{const p=[...(current.transform?.location??[0,0,0])];p[axis]=+e.target.value;onMove(selected,p);}}/></label>)}</div>}</section>;
}

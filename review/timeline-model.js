export const dims={location:3,rotation_deg:3,scale:3,visibility:1};
export function validate(d){
 if(!d||!Number.isInteger(d.frames)||d.frames<1||d.frames>100000||!Number.isFinite(d.fps)||d.fps<1||d.fps>240||!Array.isArray(d.tracks))throw Error('Invalid timeline');
 const seen=new Set();
 for(const t of d.tracks){
  const id=JSON.stringify([t.target,t.property]);
  if(typeof t.target!=='string'||!t.target.trim()||!Object.hasOwn(dims,t.property)||seen.has(id)||!Array.isArray(t.keys)||!t.keys.length)throw Error('Invalid track');
  seen.add(id);let prev=0;
  for(const k of t.keys){
   if(!Number.isInteger(k.frame)||k.frame<=prev||k.frame>d.frames||!Array.isArray(k.value)||k.value.length!==dims[t.property]||!k.value.every(Number.isFinite)||!['step','linear','smooth'].includes(k.interpolation??'linear'))throw Error('Invalid keyframe');
   if(t.property==='visibility'&&(k.interpolation!=='step'||![0,1].includes(k.value[0])))throw Error('Invalid visibility');prev=k.frame;
  }
 }
 return d;
}
export function sample(track,f){
 const i=track.keys.findIndex(k=>k.frame>f);
 if(i===0)return [...track.keys[0].value];
 if(i<0)return [...track.keys.at(-1).value];
 const a=track.keys[i-1],b=track.keys[i];let t=(f-a.frame)/(b.frame-a.frame);
 if(a.interpolation==='step')t=0;
 if(a.interpolation==='smooth')t=t*t*(3-2*t);
 return a.value.map((v,j)=>v+(b.value[j]-v)*t);
}

import {useEffect,useState} from "react";
type Artifact={path:string;bytes:number};
type Job={id:string;project:string;revision:string;state:string;result?:{manifest:Artifact[]}};
type Issue={code:string;severity:string;frame:number;object?:string;objects?:string[]};
type Vision={model:string;observations:{frame_index:number;severity:string;observation:string;recommendation:string}[]};
type Report={version:number;issues:Issue[];expected_frames:number;sampled_frames:number;passed:boolean;limitations:string[]};
const url=(id:string,path:string)=>"/api/production/jobs/artifact?"+new URLSearchParams({id,path});
const guidance:Record<string,string>={
 invalid_frame:"Check render output and rerender the affected shot.",
 frame_decode_failed:"Check frame encoding and decoder availability.",
 near_black_frame:"Review lighting, world illumination, exposure and intentional fades.",
 low_exposure_candidate:"Check subject readability before increasing light or exposure.",
 high_exposure_candidate:"Review highlights and exposure before reducing light.",
 duplicate_sample_candidate:"Check whether the hold is intentional; inspect animation keyframes.",
 abrupt_image_change:"Check camera and object motion around this frame.",
 exposure_flicker_candidate:"Check animated lighting, exposure and motion.",
 outside_camera_candidate:"Check whether this object is intended to be visible.",
 partial_framing_candidate:"Review composition and camera clipping.",
 degenerate_face:"Inspect mesh topology and remove unintended zero-area faces.",
 mesh_surface_intersection_candidate:"Inspect the pair; intentional contact and overlapping design elements may be valid.",
 occlusion_candidate:"Review visibility from the active camera; verify intended foreground elements."
};
export function VisualQuality({jobs,onEdit}:{jobs:Job[];onEdit:(project:string,revision:string)=>void}){
 const reports=jobs.filter(j=>j.state==="complete").flatMap(j=>(j.result?.manifest??[]).filter(a=>a.path.endsWith("/visual-quality.json")).map(a=>({job:j,path:a.path,key:j.id+":"+a.path})));
 const [selected,setSelected]=useState(""),[severity,setSeverity]=useState("all"),[report,setReport]=useState<Report|null>(null),[error,setError]=useState(""),[loading,setLoading]=useState(false),[frame,setFrame]=useState<number|null>(null);
 const [vision,setVision]=useState<Vision|null>(null),[reviewing,setReviewing]=useState(false);
 const entry=reports.find(r=>r.key===selected)??reports[0];
 const key=entry?.key;
 useEffect(()=>{let active=true;setReport(null);setVision(null);setError("");setFrame(null);if(!entry){setLoading(false);return;}setLoading(true);fetch(url(entry.job.id,entry.path)).then(async r=>{if(!r.ok)throw new Error("Could not load verified QA report");return r.json() as Promise<Report>}).then(r=>{if(active)setReport(r)}).catch(e=>{if(active)setError(String(e))}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[key]);
 const framePath=entry&&frame!==null?entry.path.replace(/visual-quality\.json$/,String(frame).padStart(6,"0")+".png"):"";
 async function reviewFrame(){
  if(!entry||!framePath||reviewing)return;
  setReviewing(true);setVision(null);setError("");
  try{const response=await fetch("/api/production/quality/vision",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({job:entry.job.id,frames:[framePath]})});const result=await response.json();if(!response.ok)throw new Error(result.error||"Vision review failed");setVision(result);}catch(e){setError(String(e));}finally{setReviewing(false);}
 }
 return <section className="rw-card"><h2>Visual quality assurance</h2><p>Automated findings are evidence for review, not visual approval. Corrective edits create a separate immutable revision.</p>
 {!entry?<p>No verified QA reports yet. Render a native production with the current worker.</p>:<>
 <label>Production and shot<select value={entry.key} disabled={reviewing} onChange={e=>setSelected(e.target.value)}>{reports.map(r=><option key={r.key} value={r.key}>{r.job.project} · {r.job.revision.slice(0,8)} · {r.path.split("/")[0]} · {r.job.id.slice(0,8)}</option>)}</select></label>
 {loading&&<p role="status">Loading QA report…</p>}{error&&<p role="alert">{error}</p>}
 {report&&<><p>{report.passed?"Integrity checks passed":"Integrity checks failed"} · {report.sampled_frames}/{report.expected_frames} frames sampled · {report.issues.length} findings</p>
 <label>Severity<select value={severity} onChange={e=>setSeverity(e.target.value)}>{["all","error","warning","info"].map(s=><option key={s}>{s}</option>)}</select></label>
 <div style={{maxHeight:420,overflow:"auto"}}>{report.issues.filter(i=>severity==="all"||i.severity===severity).map((i,n)=><article key={n} style={{padding:10,borderBottom:"1px solid var(--border,#8884)"}}><strong>{i.severity.toUpperCase()} · {i.code.replaceAll("_"," ")}</strong><p>Frame {i.frame} {i.object??i.objects?.join(" / ")}</p><p>{guidance[i.code]??"Inspect the affected geometry or frame before revising."}</p><button disabled={reviewing} onClick={()=>{setFrame(i.frame);setVision(null)}}>Inspect frame</button></article>)}{!report.issues.filter(i=>severity==="all"||i.severity===severity).length&&<p>No findings at this severity.</p>}</div>
 {framePath&&entry.job.result?.manifest.some(a=>a.path===framePath)&&<div className="rw-preview"><img src={url(entry.job.id,framePath)} alt={"QA evidence frame "+frame}/><p>Optional: send this verified frame to the configured free Kilo Nemotron vision model.</p><button disabled={reviewing} onClick={()=>void reviewFrame()}>{reviewing?"Reviewing…":"Request AI visual review"}</button>{vision&&<div><h3>AI observations</h3>{vision.observations.map((v,n)=><p key={n}><strong>{v.severity}: {v.observation}</strong> — {v.recommendation}</p>)}</div>}</div>}
 <details><summary>Coverage and limitations</summary>{report.limitations.map(l=><p key={l}>{l}</p>)}</details>
 <button onClick={()=>onEdit(entry.job.project,entry.job.revision)}>Open source revision for corrective edits</button></>}
 </>}</section>
}

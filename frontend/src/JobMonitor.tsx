import { useEffect, useState } from "react";

type Job = { id: string; project: string; task: string; state: string; result?: {approval?:string; cache_hit?:boolean; manifest?:{path:string; bytes:number}[]} };

export function JobMonitor() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState("");
  const [open, setOpen] = useState(false);
  const [projects,setProjects] = useState<{id:string;mode:string;head:string}[]>([]);
  const [selected,setSelected] = useState('');
  async function submit() {
    const project = projects.find(p=>p.id===selected);
    if (!project) return;
    try {
      const response = await fetch('/api/production/jobs/submit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({project:project.id,revision:project.head})});
      if (!response.ok) throw new Error('Submission failed or revision already queued.');
      setError('');
    } catch(e) {setError(e instanceof Error ? e.message : 'Submission failed.');}
  }
  useEffect(() => {
    if (!open) return;
    void fetch('/api/production/projects').then(r=>{if(!r.ok) throw new Error('Projects unavailable');return r.json();}).then(b=>setProjects(b.projects.filter((p:{mode:string})=>p.mode==='native'))).catch(()=>setProjects([]));
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    async function refresh() {
      try {
        const response = await fetch("/api/production/jobs/list");
        if (!response.ok) throw new Error(response.status === 404 ? "No durable job store yet." : "Job status unavailable.");
        const body = await response.json();
        if (active) { setJobs(body.jobs); setError(""); }
      } catch (e) {
        if (active) setError(e instanceof Error ? e.message : "Job status unavailable.");
      } finally {
        if (active) timer = setTimeout(refresh, 3000);
      }
    }
    void refresh();
    return () => { active = false; clearTimeout(timer); };
  }, [open]);
  async function control(id: string, action: 'cancel' | 'retry') {
    try {
      if (action === "retry" && !window.confirm("Confirm the previous worker has stopped and all external charges and side effects have been reconciled.")) return;
      const response = await fetch("/api/production/jobs/" + action, {
        method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({id, reconciled: action === 'retry'}),
      });
      if (!response.ok) throw new Error("Job control request rejected.");
      setJobs(old => old.map(job => job.id === id ? {...job, state: action === "retry" ? "queued" : job.state === "queued" ? "canceled" : "canceling"} : job));
    } catch (e) { setError(e instanceof Error ? e.message : "Job control failed."); }
  }
  return <section className="workspace-job-monitor">
    <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>Production jobs</button>
    {open && <div>
      <p>Durable native jobs. Workers run explicitly from the CLI.</p>
      <label>Native project <select value={selected} onChange={e=>setSelected(e.target.value)}><option value="">Choose imported project</option>{projects.map(p=><option key={p.id} value={p.id}>{p.id}</option>)}</select></label><button disabled={!selected} onClick={()=>void submit()}>Queue render</button>
      {error && <p role="status">{error}</p>}
      {!error && !jobs.length && <p>No jobs yet.</p>}
      {jobs.map(job => <div key={job.id} style={{display:"flex",gap:12,alignItems:"center",flexWrap:"wrap"}}>
        <span>{job.project} / {job.task} — {job.state}</span>
        {["queued","running"].includes(job.state) && <button type="button" onClick={() => void control(job.id, "cancel")}>Cancel</button>}
        {["failed","canceled"].includes(job.state) && <button type="button" onClick={() => void control(job.id, "retry")}>Retry</button>}
        {job.result && <details><summary>Verified artifacts · {job.result.approval || "pending"}</summary>{job.result.cache_hit && <p>Cached media</p>}<ul>{job.result.manifest?.map(item => <li key={item.path}>{/\.(png|jpe?g|webp|mp4|wav)$/i.test(item.path) ? <a href={"/api/production/jobs/artifact?id="+encodeURIComponent(job.id)+"&path="+encodeURIComponent(item.path)} target="_blank" rel="noopener noreferrer">{item.path}</a> : item.path} ({Math.ceil(item.bytes/1024)} KB)</li>)}</ul></details>}
      </div>)}
    </div>}
  </section>;
}

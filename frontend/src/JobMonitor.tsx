import { useEffect, useState } from "react";

type Job = { id: string; project: string; task: string; state: string };

export function JobMonitor() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState("");
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (!open) return;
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
  async function cancel(id: string) {
    try {
      const response = await fetch("/api/production/jobs/cancel", {
        method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({id}),
      });
      if (!response.ok) throw new Error("Cancellation request rejected.");
      setJobs(old => old.map(job => job.id === id ? {...job, state: job.state === "queued" ? "canceled" : "canceling"} : job));
    } catch (e) { setError(e instanceof Error ? e.message : "Cancellation failed."); }
  }
  return <section className="workspace-job-monitor">
    <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>Production jobs</button>
    {open && <div>
      <p>Durable native jobs. Workers run explicitly from the CLI.</p>
      {error && <p role="status">{error}</p>}
      {!error && !jobs.length && <p>No jobs yet.</p>}
      {jobs.map(job => <div key={job.id} style={{display:"flex",gap:12,alignItems:"center",flexWrap:"wrap"}}>
        <span>{job.project} / {job.task} — {job.state}</span>
        {["queued","running"].includes(job.state) && <button type="button" onClick={() => void cancel(job.id)}>Cancel</button>}
      </div>)}
    </div>}
  </section>;
}

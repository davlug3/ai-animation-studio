(function(){
 const duration=s=>{if(s===null||s===undefined)return "—";s=Math.max(0,Math.round(s));return [Math.floor(s/3600),Math.floor(s%3600/60),s%60].map((v,i)=>i===0?String(v):String(v).padStart(2,"0")).join(":")};
 window.renderStatus=function(container,job){container.replaceChildren();const p=job.progress;const title=document.createElement("strong");title.textContent=p?.stage||job.stage;container.append(title);
 if(p){const bar=document.createElement("progress");bar.max=Math.max(1,p.total_frames);bar.value=p.completed_frames;bar.setAttribute("aria-label","Rendered frames");container.append(bar);const line=document.createElement("div");line.textContent=p.completed_frames+" / "+p.total_frames+" frames · "+p.percent+"%";container.append(line);if(p.shot){const shot=document.createElement("div");shot.textContent="Shot: "+p.shot+" · "+p.shot_completed+"/"+p.shot_total;container.append(shot)}}
 const info=document.createElement("small");info.textContent="Elapsed "+duration(job.elapsed_seconds)+(p?.eta_seconds!=null?" · Frame ETA "+duration(p.eta_seconds):" · Remaining time not yet available");container.append(info)
 };
})();

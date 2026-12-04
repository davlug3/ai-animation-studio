"""Generate a portable static production review from verified artifacts."""
from html import escape
import json
import shutil
from pathlib import Path
from urllib.parse import quote


def publish_review(output, plan):
    output=Path(output)
    if plan["status"]!="ready_for_review":
        raise ValueError("only completed runs can be reviewed")
    approved={a["path"]:a["bytes"] for a in plan["artifacts"]}
    def artifact(path):
        p=output/path
        if path not in approved or not p.is_file() or p.stat().st_size!=approved[path]:
            raise ValueError("missing or changed artifact: "+path)
        return quote("../"+path,safe="/")
    review=output/"review"
    review.mkdir(exist_ok=True)
    previous={item["path"] for item in plan.get("comparison",{}).get("frames",[])}
    sections=[]
    shots=[]
    for shot in plan["shots"]:
        sid=shot["id"]
        frames=sorted({1,(shot["frames"]+1)//2,shot["frames"]})
        media=[]
        gallery=[]
        for frame in frames:
            path=f"{sid}/{frame:06d}.png"
            url=artifact(path)
            media.append({"frame":frame,"path":path})
            if path in previous:
                old=quote("../comparison/"+path,safe="/")
                gallery.append(f'<figure><a href="{old}"><img loading="lazy" src="{old}" alt="Previous {escape(sid)} frame {frame}"></a><figcaption>Previous · Frame {frame}</figcaption></figure>')
            gallery.append(f'<figure><a href="{url}"><img loading="lazy" src="{url}" alt="{escape(sid)} frame {frame}"></a><figcaption>Current · Frame {frame}</figcaption></figure>')
        blend=f"{sid}/scene.blend"
        link=artifact(blend)
        video=f"{sid}/preview.mp4"
        player=""
        if video in approved:
            url=artifact(video)
            player=f'<video controls loop muted playsinline preload="metadata" src="{url}" style="width:100%" onloadedmetadata="this.playbackRate=0.5"></video><p>Looping preview · half-speed playback</p>'
        shots.append({"id":sid,"frames":media,"blend":blend,"video":video if player else None})
        sections.append(f'<section><h2>{escape(sid.replace("_"," ").title())}</h2><p>{shot["frames"]} rendered frame(s) · <a href="{link}">Editable Blender scene</a></p>{player}<div class="gallery">{"".join(gallery)}</div></section>')
    reports="".join(f'<li>{escape(item["shot"])}: structural {"pass" if item["structural_pass"] else "fail"} · {len(item["issues"])} issue(s) · <a href="../{quote(item["path"],safe="/")}">Inspection JSON</a></li>' for item in plan.get("inspections",[]))
    quality="".join(f'<li>{escape(r["shot"])}: {"pass" if r["passed"] else "fail"} · {r["frames"]} frames · {r["collision_candidates"]} overlap candidates · <a href="../{quote(r["path"],safe="/")}">Quality report</a></li>' for r in plan.get("quality",[]))
    limitations="".join(f"<li>{escape(str(x))}</li>" for x in plan["brief"].get("limitations",[]))
    page=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Production review</title><style>
    :root{{color-scheme:dark}}body{{font:16px/1.6 system-ui,sans-serif;background:#17191d;color:#e7e9ed;max-width:1200px;margin:auto;padding:32px 20px}}h1,h2{{line-height:1.2}}a{{color:#9bc4f7}}section{{border-top:1px solid #3c4048;margin-top:28px;padding-top:16px}}.gallery{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:20px}}figure{{margin:0}}img{{width:100%;display:block;border-radius:6px}}figcaption{{color:#b9bfc9}}.muted{{color:#b9bfc9}}</style></head><body><header><p class="muted">AI ANIMATION STUDIO / PRODUCTION REVIEW</p><h1>{escape(output.name)}</h1><p>{escape(plan["brief"]["prompt"])}</p><p>Artifact verification passed · Visual approval pending</p><a href="../run.json">Execution manifest</a></header>{"".join(sections)}<section><h2>Structural inspection</h2><ul>{reports or "<li>Not run</li>"}</ul><h2>Production quality gates</h2><ul>{quality or "<li>No explicit policy</li>"}</ul><h2>Review criteria</h2><p>Check composition, geometry, lighting, material response, and consistency with the brief. Frame galleries do not establish temporal motion quality.</p><h2>Known limitations</h2><ul>{limitations}</ul></section></body></html>"""
    (review/"index.html").write_text(page,encoding="utf-8")
    (review/"review.json").write_text(json.dumps({"status":"pending_visual_approval","shots":shots,"comparison":plan.get("comparison"),"limitations":plan["brief"].get("limitations",[])},indent=2)+"\n",encoding="utf-8")
    return "review/index.html"


def load_comparison(previous, plan):
    previous=Path(previous).resolve()
    old=json.loads((previous/"run.json").read_text())
    if old.get("status")!="ready_for_review":
        raise ValueError("Baseline must be a completed production")
    if old["shots"]!=plan["shots"]:
        raise ValueError("Comparison requires matching shot IDs and frame counts")
    if old["brief"]["prompt"]!=plan["brief"]["prompt"]:
        raise ValueError("Comparison requires matching production briefs")
    approved={a["path"]:a["bytes"] for a in old["artifacts"]}
    frames=[]
    for shot in plan["shots"]:
        for frame in sorted({1,(shot["frames"]+1)//2,shot["frames"]}):
            path=f'{shot["id"]}/{frame:06d}.png'
            source=previous/path
            if not source.is_file() or source.stat().st_size!=approved.get(path):
                raise ValueError("Missing or changed baseline frame: "+path)
            frames.append({"path":path,"bytes":approved[path]})
    return {"source":str(previous),"inputs":old["inputs"],"frames":frames}


def attach_comparison(output, comparison):
    """Copy only representative baseline frames for a portable review."""
    output=Path(output)
    previous=Path(comparison["source"])
    for frame in comparison["frames"]:
        source=previous/frame["path"]
        if source.stat().st_size!=frame["bytes"]:
            raise ValueError("Baseline changed during execution")
        dest=output/"comparison"/frame["path"]
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,dest)
    return comparison

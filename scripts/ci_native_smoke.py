"""Small CPU render through the durable runtime, not a final production benchmark."""
import json
import shutil
from pathlib import Path
from studio.production_runtime import Runtime
from studio.artifact_integrity import verify

def main():
    root = Path("output/ci-runtime").resolve()
    source = root / "fixture"
    shutil.copytree("benchmarks/d1-two-shot", source)
    spec = json.loads((source / "production.json").read_text())
    spec["resolution"] = [160, 90]
    spec["render"]["samples"] = 2
    for shot in spec["shots"]:
        shot["frames"] = 2
        shot["camera"]["keys"][-1]["frame"] = 2
    (source / "production.json").write_text(json.dumps(spec))
    runtime = Runtime(root)
    revision = runtime.import_native("ci-native", source)
    from studio.asset_library_api import publish_native
    from studio.asset_reuse import reuse
    catalog=publish_native(runtime,"ci-native",revision,"ci-catalog","CI catalog")
    from studio.asset_derivatives import convert,generate_preview,attribution
    from studio.asset_library import AssetLibrary
    from studio.asset_media import preview
    model=root/"model-fixture";model.mkdir()
    (model/"triangle.obj").write_text("\n".join(["v 0 0 0","v 1 0 0","v 0 1 0","f 1 2 3",""]))
    assert (model/"triangle.obj").read_text().splitlines()==["v 0 0 0","v 1 0 0","v 0 1 0","f 1 2 3"]
    library=AssetLibrary(root)
    raw=library.publish(model,"ci-raw","model","Triangle",["triangle.obj"],{"source":"CI fixture","author":"CI","license":"CC0-1.0"})
    converted=convert(root,raw["asset"],raw["version"],"triangle.obj","ci-converted")
    rendered=generate_preview(root,converted["asset"],converted["version"],"ImportedModel","ci-thumbnail")
    for name in ("thumbnail.png","workspace-mesh.json"):
        path,_=preview(root,rendered["asset"],rendered["version"],name)
        assert path.stat().st_size>0
        if name=="workspace-mesh.json":
            geometry=json.loads(path.read_text())
            assert sum(len(p["triangles"]) for p in geometry["parts"])==1,geometry
    report=attribution(root,rendered["asset"],rendered["version"])
    assert len(report["assets"])==3
    revision=reuse(runtime,"ci-native",revision,catalog["asset"],catalog["version"],"bottle",spec["scenes"][0]["id"],"reused_bottle")
    revision=reuse(runtime,"ci-native",revision,converted["asset"],converted["version"],"ImportedModel",spec["scenes"][0]["id"],"converted_triangle")
    # Compile an approved director plan through the real native engine.
    from studio import director_planning as planning
    from studio.director_handoff import compile_native
    b={"prompt":"CI director proof","audience":"general","tone":"cinematic","language":"English","seconds":1,"fps":4,"aspect":"16:9","mode":"native","factual_status":"fiction"}
    authored=json.loads((source/"production.json").read_text())
    authored["fps"]=4
    shots=[{"id":x["id"],"frames":x["frames"],"scene":x["scene"],"action":"Show product","narration":"","camera":{"size":"wide" if i==0 else "close","angle":"eye level","movement":"push","lens_mm":x["camera"]["lens_mm"]},"characters":[],"assets":[],"continuity_in":str(i),"continuity_out":str(i+1),"executor":"native"} for i,x in enumerate(authored["shots"])]
    director=planning.save(root,"ci-director",b,{"story":"Product demonstration","characters":[],"shots":shots,"claims":[],"limitations":[]})
    director=planning.approve(root,"ci-director",director,"CI reviewed fixture")
    authored_response={"brief":{"prompt":b["prompt"],"required_capabilities":[],"limitations":[]},"production":authored,"assets":json.loads((source/"assets.json").read_text())}
    compiled=compile_native(runtime,"ci-director",director,"ci-compiled",authored_response)
    compiled_job=runtime.submit_native("ci-compiled",compiled)
    finished=runtime.run_native_once()
    assert finished["id"]==compiled_job["render"] and finished["state"]=="complete",finished
    ids = runtime.submit_native("ci-native", revision)
    job = runtime.run_native_once()
    evidence = Path("output/ci-evidence")
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "job.json").write_text(json.dumps(job, indent=2))
    assert job["id"] == ids["render"] and job["state"] == "complete", job
    result = job["result"]
    assert result["approval"] == "pending"
    assert verify(root / "production-attempts" / result["output"], result["manifest"])
    base=root/"production-attempts"/result["output"]
    meshes=[a for a in result["manifest"] if a["path"].endswith("/workspace-mesh.json")]
    assert len(meshes)==len(spec["shots"])
    for entry in meshes:
        mesh=json.loads((base/entry["path"]).read_text())
        assert mesh["parts"] and 0<sum(len(p["triangles"]) for p in mesh["parts"])<=60000
    from studio.workspace_api import create_linked
    from studio.hybrid_assembly import create_assembly,submit
    session=root/"assisted"/"ci-session"/"session.json"
    session.parent.mkdir(parents=True)
    session.write_text("{}")
    hybrid=create_linked(runtime,"ci-hybrid","hybrid","ci-session","ci-native")
    clips=[{"job":job["id"],"path":a["path"]} for a in result["manifest"] if a["path"].endswith(".mp4")]
    assert len(clips)==2,clips
    assembly=create_assembly(runtime,"ci-hybrid",hybrid,clips)
    queued=submit(runtime,"ci-hybrid",assembly)
    exported=runtime.run_shared_once()
    assert exported["id"]==queued["assemble"] and exported["state"]=="complete",exported
    assert verify(root/"production-attempts"/exported["result"]["output"],exported["result"]["manifest"])
    (evidence/"assembly-job.json").write_text(json.dumps(exported,indent=2))
    from studio.editorial import save as save_edit,submit as submit_edit
    edit={"fps":24,"resolution":[160,90],"tracks":[{"id":"video","kind":"video","clips":[{"id":"first","source":{"kind":"job","job":job["id"],"path":clips[0]["path"]},"start":0,"in":0,"frames":2,"fade":0,"gain":1},{"id":"second","source":{"kind":"job","job":job["id"],"path":clips[1]["path"]},"start":2,"in":0,"frames":2,"fade":0,"gain":1}]}]}
    edit_rev=save_edit(runtime,"ci-edit",edit)
    edit_jobs=submit_edit(runtime,"ci-edit",edit_rev)
    edited=runtime.run_shared_once()
    assert edited["id"]==edit_jobs["editorial"] and edited["state"]=="complete",edited
    assert verify(root/"production-attempts"/edited["result"]["output"],edited["result"]["manifest"])
    (evidence/"editorial-job.json").write_text(json.dumps(edited,indent=2))

if __name__ == "__main__":
    main()

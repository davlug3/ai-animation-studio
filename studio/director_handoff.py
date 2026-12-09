"""Explicit provider generation and reviewed production handoff."""
import json
import os
import tempfile
from pathlib import Path
from . import director_planning as planning
from .planner import planning_request,validate_response
from .media_contracts import identifier
from .providers import create_provider,ProviderError

def configured_provider():
    # Server operator config only: never accept URLs, keys or commands from browser.
    kind=os.environ.get("REELER_DIRECTOR_PROVIDER","ollama")
    model=os.environ.get("REELER_DIRECTOR_MODEL","")
    if not model:raise ValueError("Configure REELER_DIRECTOR_MODEL on the local server")
    return create_provider(kind,model,os.environ.get("REELER_DIRECTOR_BASE_URL"),timeout=60)

def generate(root,data,provider=None):
    if data.get("authorize") is not True:raise ValueError("Explicit provider authorization required")
    req=planning.request(root,data["brief"])
    previous=data.get("previous")
    if previous:
        row=planning.store(root).get(previous["name"],previous["revision"])
        if row["project"]["head"]!=previous["revision"]:raise ValueError("Stale plan")
        req["previous_plan"]=row["revision"]["document"]["plan"]
        req["revision_instruction"]=data.get("instruction","Revise for the updated brief")
    provider=provider or configured_provider()
    for attempt in range(2):
        result=provider.generate(req)
        try:
            report=planning.validate(root,req["brief"],result)
            return {"plan":result,"report":report,"attempts":attempt+1}
        except (ValueError,KeyError,TypeError) as exc:
            if attempt:
                # Diagnostic detail remains in local server logs; do not echo provider content.
                import logging
                logging.getLogger(__name__).warning("Director validation failed: %s; %s",req["repair"]["error"],str(exc)[:1000])
                raise ValueError("Provider plan failed validation twice") from exc
            req["repair"]={"invalid_plan":result,"error":str(exc)[:1000],"instruction":"Correct the contract violation; preserve brief."}

def approved(root,name,revision):
    row=planning.store(root).get(name,revision)
    if row["project"]["head"]!=revision:raise ValueError("Stale plan revision")
    doc=row["revision"]["document"]
    if doc["approval"]!="approved":raise ValueError("Approved plan required")
    planning.validate(root,doc["brief"],doc["plan"])
    return doc

def native_request(root,name,revision):
    doc=approved(root,name,revision)
    shots=[s for s in doc["plan"]["shots"] if s["executor"]=="native"]
    if not shots:raise ValueError("No native shots")
    req=planning_request(doc["brief"]["prompt"])
    req["approved_director_plan"]={"name":name,"revision":revision,"brief":doc["brief"],"shots":shots}
    req["instructions"] += ["Preserve approved native shot IDs, order, scene IDs, frame counts, camera lenses, frame rate and aspect ratio.","Return original procedural geometry only. Pinned library assets require explicit mappings in separate asset_bindings array; do not fabricate asset files."]
    return req

def compile_native(runtime,name,revision,project,response,bindings=()):
    from .asset_library import AssetLibrary
    from .asset_reuse import reuse
    from .artifact_integrity import artifact
    from .spec import safe_path
    doc=approved(runtime.root,name,revision)
    req=native_request(runtime.root,name,revision)
    shots=req["approved_director_plan"]["shots"]
    b=doc["brief"]
    spec=response["production"]
    actual=[(s["id"],s["scene"],s["frames"],s["camera"]["lens_mm"]) for s in spec["shots"]]
    expected=[(s["id"],s["scene"],s["frames"],s["camera"]["lens_mm"]) for s in shots]
    if actual!=expected or spec["fps"]!=b["fps"]:raise ValueError("Native response diverges from approved shot contract")
    w,h=spec["resolution"];a,c=map(int,b["aspect"].split(":"))
    if w*c!=h*a:raise ValueError("Aspect ratio mismatch")
    if not isinstance(bindings,(list,tuple)) or len(bindings)>100:raise ValueError("Invalid asset bindings")
    required={(s["scene"],a["asset"],a["version"]) for s in shots for a in s["assets"]}
    supplied={(x["scene"],x["asset"],x["version"]) for x in bindings}
    if required!=supplied:raise ValueError("Explicit bindings required for all approved native assets")
    for x in bindings:
        if set(x)!={"scene","asset","version","entry","instance"}:raise ValueError("Invalid binding")
    # Stage all imports in an isolated runtime. Publish only the final verified snapshot.
    from .production_runtime import Runtime
    import shutil
    with tempfile.TemporaryDirectory(dir=runtime.root) as tmp:
        work=Path(tmp);source=work/"source";source.mkdir()
        validate_response(req,response,source)
        evidence=source/"director-plan.json"
        evidence.write_text(json.dumps({"name":name,"revision":revision,"document":doc},allow_nan=False))
        (source/"provenance.json").write_text(json.dumps({"version":1,"files":[{"path":evidence.name,"sha256":artifact(source,evidence.name)["sha256"],"source":"Approved director revision","author":"Project contributors","license":"Original project asset"}]}))
        if bindings:
            scratch=Runtime(work/"runtime")
            # Copy only verified requested closures; never mutate the actual library.
            original=AssetLibrary(runtime.root);local=AssetLibrary(scratch.root)
            copied=set()
            for x in bindings:
                for row in original.closure(x["asset"],x["version"]):
                    key=(row["asset"],row["version"])
                    if key in copied:continue
                    bundle,_=original.resolve(*key)
                    d=row["document"]
                    published=local.publish(bundle,row["asset"],row["kind"],row["title"],[i["path"] for i in d["manifest"]],d["provenance"],d["dependencies"],d["tags"])
                    if published["version"]!=row["version"]:raise ValueError("Asset pin mismatch")
                    copied.add(key)
            rev=scratch.import_native("staged",source)
            for x in bindings:
                rev=reuse(scratch,"staged",rev,x["asset"],x["version"],x["entry"],x["scene"],x["instance"])
            source=scratch.resolve_native({"project":"staged","revision":rev})
        approved(runtime.root,name,revision)
        return runtime.import_native(project,source)

def assisted_handoff(runtime,name,revision,project,session,native_project=None):
    from .assisted import new_session,load_session
    from .workspace_api import create_linked
    doc=approved(runtime.root,name,revision);b=doc["brief"]
    shots=[s for s in doc["plan"]["shots"] if s["executor"]=="assisted"]
    if not shots:raise ValueError("No assisted shots")
    identifier(session);identifier(project)
    if b["mode"]=="hybrid":
        if not native_project:raise ValueError("Compiled native project required")
        native=runtime.projects.get(native_project)
        source=runtime.resolve_native({"project":native_project,"revision":native["revision"]["id"]})
        evidence=json.loads((source/"director-plan.json").read_text())
        if evidence["name"]!=name or evidence["revision"]!=revision:raise ValueError("Native component must match approved plan")
    base=(runtime.root/"assisted").resolve()
    path=(base/session).resolve()
    if not path.is_relative_to(base) or path.exists():raise ValueError("Session already exists or invalid")
    # Retain explicit handoff JSON; the assisted pipeline must still review its own stages.
    duration=max(1,round(sum(s["frames"] for s in shots)/b["fps"]))
    new_session(b["prompt"],path/"session.json",style=b["tone"],duration_seconds=duration,aspect_ratio=b["aspect"],session_id=session)
    (path/"director-handoff.json").write_text(json.dumps({"name":name,"revision":revision,"brief":b,"shots":shots},indent=2))
    return {"session":session,"revision":create_linked(runtime,project,b["mode"],session,native_project)}

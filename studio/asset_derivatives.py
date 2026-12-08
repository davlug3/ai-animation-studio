"""Explicit local Blender conversion and preview derivatives, separately versioned."""
import json
import shutil
import tempfile
from pathlib import Path
from threading import Event
from .asset_library import AssetLibrary
from .asset_reuse import require_license
from .artifact_integrity import artifact
from .blender_runtime import command
from .process_runner import run_bounded
from .spec import safe_path
from .media_contracts import identifier

FORMATS={".obj",".fbx",".gltf",".glb",".stl"}
SCRIPT=Path(__file__).with_name("asset_preview_blender.py").resolve()

def _run(args,root,cancel):
    import logging
    logfile=root/"blender.log"
    try:
        with logfile.open("a") as log:
            run_bounded(command("blender",args,[root,SCRIPT.parent.parent]),log,cancel,180,max_file_bytes=512*1024**2)
    except Exception:
        # Temporary directories are removed on failure. Keep bounded diagnostics
        # in local process logs, never return them through the HTTP API.
        if logfile.is_file():
            with logfile.open("rb") as stream:
                stream.seek(max(0,logfile.stat().st_size-8192))
                logging.getLogger(__name__).error("Blender derivative failed: %s",stream.read().decode("utf-8",errors="replace"))
        raise

def convert(root,asset,version,path,derived,cancel=None):
    library=AssetLibrary(root);bundle,row=library.resolve(asset,version)
    library.closure(asset,version)
    identifier(derived);require_license(row["document"]["provenance"]["license"])
    if row["kind"] not in ("model","character","environment") or Path(path).suffix.lower() not in FORMATS:
        raise ValueError("Supported static model format required")
    if path not in {a["path"] for a in row["document"]["manifest"]}:raise ValueError("Unknown source file")
    cancel=cancel or Event()
    with tempfile.TemporaryDirectory(dir=library.root) as tmp:
        work=Path(tmp);inputs=work/"inputs";shutil.copytree(bundle,inputs)
        # Only import explicitly published files. External resource references
        # are constrained by the local-only trusted input model; no remote fetch.
        target=work/"converted.blend"
        _run(["-b","--disable-autoexec","--python-exit-code","1","--python",SCRIPT,"--","convert",safe_path(inputs,path),target],work,cancel)
        if cancel.is_set():raise ValueError("Conversion canceled")
        catalog={"schema_version":2,"materials":[],"assets":[{"id":"ImportedModel","kind":"blend_collection","source":"converted.blend","collection":"ImportedAsset","license":row["document"]["provenance"]["license"]}]}
        spec={"schema_version":2,"fps":24,"resolution":[256,256],"asset_catalog":"assets.json","render":{"samples":8,"denoise":False},"scenes":[{"id":"Preview","instances":[{"id":"model","asset":"ImportedModel","transform":{}}],"lights":[]}],"shots":[{"id":"PreviewShot","scene":"Preview","frames":1,"camera":{"lens_mm":50,"keys":[{"frame":1,"location":[3,-3,2],"target":[0,0,0]}]},"animation":[]}]}
        rights=row["document"]["provenance"]
        (work/"assets.json").write_text(json.dumps(catalog))
        (work/"production.json").write_text(json.dumps(spec))
        (work/"brief.json").write_text(json.dumps({"prompt":"Static converted model","required_capabilities":[]}))
        (work/"provenance.json").write_text(json.dumps({"version":1,"files":[dict(rights,path="converted.blend",sha256=artifact(work,"converted.blend")["sha256"])]}))
        from .director import inspect_plan
        plan=inspect_plan(work)
        return library.publish(work,derived,"catalog",row["title"]+" (static conversion)",sorted(plan["inputs"]),rights,[{"asset":asset,"version":version}],["converted","static"])

def generate_preview(root,asset,version,entry,derived,cancel=None):
    library=AssetLibrary(root);bundle,row=library.resolve(asset,version);library.closure(asset,version)
    identifier(derived);cancel=cancel or Event()
    if row["kind"]!="catalog":raise ValueError("Native catalog required")
    with tempfile.TemporaryDirectory(dir=library.root) as tmp:
        work=Path(tmp);source=work/"source";shutil.copytree(bundle,source)
        spec=json.loads((source/"production.json").read_text())
        cat_path=safe_path(source,spec["asset_catalog"]);catalog=json.loads(cat_path.read_text())
        item=next((a for a in catalog["assets"] if a["id"]==entry),None)
        if item is None:raise ValueError("Unknown asset entry")
        require_license(item["license"])
        catalog["assets"]=[item]
        cat_path.write_text(json.dumps(catalog))
        spec["scenes"]=[{"id":"Preview","instances":[{"id":"model","asset":entry,"transform":{}}],"lights":[]}]
        spec["shots"]=[{"id":"PreviewShot","scene":"Preview","frames":1,"camera":{"lens_mm":50,"keys":[{"frame":1,"location":[3,-3,2],"target":[0,0,0]}]},"animation":[]}]
        spec["resolution"]=[256,256];spec["render"]={"samples":8,"denoise":False}
        (source/"production.json").write_text(json.dumps(spec))
        import sys
        build=work/"build"
        with (work/"build.log").open("w") as log:
            run_bounded([sys.executable,"-m","studio","build",str(source/"production.json"),"--output",str(build)],log,cancel,180,max_file_bytes=512*1024**2)
        _run(["-b","--disable-autoexec",build/"PreviewShot"/"scene.blend","--python-exit-code","1","--python",SCRIPT,"--","preview",str(build),work],work,cancel)
        if cancel.is_set():raise ValueError("Preview canceled")
        return library.publish(work,derived,"image",row["title"]+" / "+entry+" preview",["thumbnail.png","workspace-mesh.json"],{"source":f"Generated from {asset}/{version}/{entry}","author":"Local Blender preview","license":item["license"]},[{"asset":asset,"version":version}],["preview"])

def attribution(root,asset,version):
    library=AssetLibrary(root);rows=library.closure(asset,version)
    report=[]
    for row in rows:
        doc=row["document"]
        bundle,_=library.resolve(row["asset"],row["version"])
        native=[]
        if (bundle/"provenance.json").is_file():
            native=json.loads((bundle/"provenance.json").read_text()).get("files",[])
        report.append({"asset":row["asset"],"version":row["version"],"title":row["title"],"kind":row["kind"],**doc["provenance"],"files":doc["manifest"],"dependencies":doc["dependencies"],"native_provenance":native})
    return {"version":1,"root":{"asset":asset,"version":version},"rights_notice":"Declared rights only; verify attribution and license conditions before distribution.","assets":report}

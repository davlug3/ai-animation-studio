"""Verified local media intake and passive previews; no remote URL fetching."""
from pathlib import Path
from .asset_library import AssetLibrary
from .artifact_integrity import artifact
from .media_contracts import identifier
from .asset_reuse import require_license

MEDIA={"image":{".png",".jpg",".jpeg",".webp"},"video":{".mp4"},"audio":{".wav",".mp3",".m4a",".flac",".ogg"}}
def preview(root,asset,version,path):
    bundle,row=AssetLibrary(root).resolve(asset,version)
    if Path(path).suffix.lower() not in set().union(*MEDIA.values()) and not (Path(path).name=="workspace-mesh.json" and row["kind"]=="image" and "preview" in row["document"]["tags"]):raise ValueError("Unsupported preview")
    expected=next((x for x in row["document"]["manifest"] if x["path"]==path),None)
    if not expected or artifact(bundle,path)!=expected:raise ValueError("Unverified asset")
    return bundle/path,expected

def import_assisted(root,data):
    from .assisted import load_session
    base=(Path(root)/"assisted").resolve()
    session=(base/identifier(data["session"])).resolve()
    if not session.is_relative_to(base):raise ValueError("Unconfined session")
    doc=load_session(session/"session.json")
    output=next((o for o in doc["outputs"] if o["id"]==data["output"]),None)
    if not output or output["kind"] not in MEDIA or not output.get("path") or output.get("approved") is not True:raise ValueError("Approved local media required")
    if output.get("rights") not in ("original","licensed","public-domain","generated-provider-terms","approved") or output.get("consent") not in ("approved","script-provided","not-required"):raise ValueError("Rights and consent must be reviewed")
    require_license(data["license"])
    path=output["path"]
    if Path(path).suffix.lower() not in MEDIA[output["kind"]]:raise ValueError("Unsupported media")
    record=artifact(session,path)
    if record["sha256"]!=output.get("sha256") or record["bytes"]!=output.get("bytes"):raise ValueError("Media integrity mismatch")
    source=output.get("source") or output.get("source_url") or ("Assisted output "+output["id"])
    return AssetLibrary(root).publish(session,data["asset"],output["kind"],data["title"],[path],{"source":source,"author":data["author"],"license":data["license"]},tags=["assisted",data["session"]])

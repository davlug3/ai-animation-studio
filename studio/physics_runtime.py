"""Validated runtime physics revisions; production JSON is the shared contract."""
import argparse
import json
import shutil
import uuid
from pathlib import Path
from .spec import load_v2
from .director import inspect_plan, execute

def definition():
    path=Path(__file__).with_name("schemas")/"production.schema.json"
    return json.loads(path.read_text())["properties"]["scenes"]["items"]["properties"]["physics"]

def snapshot(source, changes, root):
    source=Path(source).resolve()
    plan=inspect_plan(source)
    data=json.loads((source/"production.json").read_text())
    scenes={s["id"]:s for s in data["scenes"]}
    if not isinstance(changes,dict) or not changes or changes.keys()-scenes.keys():
        raise ValueError("Expected physics settings keyed by existing scene ID")
    for key,value in changes.items():
        if not isinstance(value,dict):raise ValueError("Expected physics object")
        scenes[key]["physics"]=value
    dest=Path(root).resolve()/("physics-"+uuid.uuid4().hex)
    dest.mkdir(parents=True)
    try:
        for rel in plan["inputs"]:
            target=dest/rel;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source/rel,target)
        (dest/"production.json").write_text(json.dumps(data,indent=2)+"\n")
        inspect_plan(dest)
    except Exception:
        shutil.rmtree(dest)
        raise
    return dest

def main():
    p=argparse.ArgumentParser()
    p.add_argument("project");p.add_argument("configuration");p.add_argument("--root",default="output/physics-revisions");p.add_argument("--render",action="store_true")
    args=p.parse_args()
    revision=snapshot(args.project,json.loads(Path(args.configuration).read_text()),args.root)
    print(revision,flush=True)
    if args.render:execute(revision)

if __name__=="__main__":main()

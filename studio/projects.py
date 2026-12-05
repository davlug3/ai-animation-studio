"""Immutable production revisions shared by the UI and external director."""
import json
import re
import shutil
import uuid
from pathlib import Path
from datetime import datetime, timezone
from .director import inspect_plan
from .spec import safe_path

def read(p):
    return json.loads(p.read_text())

def write(p,data):
    tmp=p.with_name(p.name+".tmp")
    tmp.write_text(json.dumps(data,indent=2)+"\n")
    tmp.replace(p)

def identifier(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}",value):
        raise ValueError("Invalid project identifier")
    return value

class Projects:
    def __init__(self,root,templates):
        self.root=Path(root);self.templates=Path(templates)
    def template_status(self):
        result=[]
        for p in sorted(self.templates.iterdir()):
            if not p.is_dir() or not (p/"brief.json").is_file() or not (p/"production.json").is_file():continue
            try:
                inspect_plan(p)
                result.append({"id":p.name,"available":True})
            except (ValueError,OSError,KeyError,TypeError) as exc:
                result.append({"id":p.name,"available":False,"reason":str(exc)})
        return result
    def templates_list(self):
        return [t["id"] for t in self.template_status() if t["available"]]
    def path(self,name):
        return self.root/identifier(name)
    def list(self):
        return [read(p) for p in sorted(self.root.glob("*/project.json"))]
    def metadata(self,name):
        p=self.path(name)/"project.json"
        if not p.is_file():raise ValueError("Unknown project")
        return read(p)
    def revision(self,name,rev):
        if not isinstance(rev,str) or not re.fullmatch(r"[a-f0-9]{32}",rev):raise ValueError("Invalid revision")
        if rev not in [x["id"] for x in self.metadata(name)["revisions"]]:raise ValueError("Unknown revision")
        return self.path(name)/"revisions"/rev
    def create(self,name,title,template):
        identifier(name)
        if not isinstance(title,str) or not title.strip() or len(title)>120:raise ValueError("Invalid title")
        if not isinstance(template,str):raise ValueError("Invalid template")
        selected=next((t for t in self.template_status() if t["id"]==template),None)
        if selected is None:raise ValueError("Unknown template")
        if not selected["available"]:raise ValueError("Template unavailable: "+selected["reason"])
        source=self.templates/template
        plan=inspect_plan(source)
        p=self.path(name);p.mkdir(parents=True,exist_ok=False)
        try:
            rev=uuid.uuid4().hex;dest=p/"revisions"/rev;dest.mkdir(parents=True)
            for rel in plan["inputs"]:
                target=dest/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/rel,target)
            inspect_plan(dest)
            info={"id":name,"title":title.strip(),"template":template,"head":rev,"revisions":[{"id":rev,"parent":None,"created":datetime.now(timezone.utc).isoformat(),"note":"Initial project"}]}
            write(p/"project.json",info);return info
        except Exception:
            shutil.rmtree(p);raise
    def document(self,name,rev=None):
        info=self.metadata(name);rev=rev or info["head"];p=self.revision(name,rev)
        prod=read(p/"production.json")
        return {"project":info,"revision":rev,"production":prod,"assets":read(safe_path(p,prod["asset_catalog"])),"brief":read(p/"brief.json")}
    def save(self,name,base,production,assets,brief,note="Edited scene"):
        info=self.metadata(name)
        if base!=info["head"]:raise ValueError("Project changed; reload the latest revision")
        src=self.revision(name,base)
        if not all(isinstance(x,dict) for x in (production,assets,brief)):raise ValueError("Expected document objects")
        if production.get("asset_catalog")!=read(src/"production.json")["asset_catalog"]:raise ValueError("Asset catalog path cannot change")
        if not isinstance(note,str) or len(note)>200:raise ValueError("Invalid revision note")
        rev=uuid.uuid4().hex;dest=self.path(name)/"revisions"/rev
        try:
            shutil.copytree(src,dest)
            write(dest/"production.json",production)
            write(safe_path(dest,production["asset_catalog"]),assets)
            write(dest/"brief.json",brief)
            inspect_plan(dest)
            info["head"]=rev;info["revisions"].append({"id":rev,"parent":base,"created":datetime.now(timezone.utc).isoformat(),"note":note})
            write(self.path(name)/"project.json",info)
        except Exception:
            shutil.rmtree(dest,ignore_errors=True);raise
        return info

"""Local immutable asset bundles with content-addressed storage and version dependencies."""
import json
import shutil
import sqlite3
import tempfile
from pathlib import Path
from .artifact_integrity import artifact, fingerprint, verify
from .media_contracts import identifier

KINDS={"model","character","material","environment","animation","texture","image","video","audio","catalog"}
MAX_BYTES=2*1024**3

class AssetLibrary:
    def __init__(self, root):
        self.root=Path(root).resolve()/"asset-library"
        self.root.mkdir(parents=True,exist_ok=True)
        self.blobs=self.root/"bundles"
        self.blobs.mkdir(exist_ok=True)
        self.db=self.root/"index.sqlite"
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS versions (
                asset TEXT NOT NULL, version TEXT NOT NULL, kind TEXT NOT NULL,
                title TEXT NOT NULL, document TEXT NOT NULL,
                created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(asset,version))""")

    def connect(self):
        db=sqlite3.connect(self.db,timeout=30)
        db.row_factory=sqlite3.Row
        return db

    def get(self, asset, version):
        identifier(asset);identifier(version)
        with self.connect() as db:
            row=db.execute("SELECT * FROM versions WHERE asset=? AND version=?",(asset,version)).fetchone()
        if row is None:raise ValueError("Unknown asset version")
        return {**dict(row),"document":json.loads(row["document"])}

    def list(self, query="", kind="", limit=100, offset=0):
        if kind and kind not in KINDS:raise ValueError("Unknown asset kind")
        if not isinstance(query,str) or len(query)>200 or type(limit) is not int or not 1<=limit<=200 or type(offset) is not int or not 0<=offset<=1000000:
            raise ValueError("Invalid search")
        with self.connect() as db:
            rows=db.execute("""SELECT * FROM versions WHERE (?='' OR kind=?)
                AND (instr(lower(asset),lower(?))>0 OR instr(lower(title),lower(?))>0 OR instr(lower(document),lower(?))>0)
                ORDER BY created DESC,asset,version LIMIT ? OFFSET ?""",(kind,kind,query,query,query,limit,offset)).fetchall()
        return [{**dict(row),"document":json.loads(row["document"])} for row in rows]

    def publish(self, source, asset, kind, title, paths, provenance, dependencies=(), tags=()):
        identifier(asset)
        if kind not in KINDS or not isinstance(title,str) or not title.strip() or len(title)>200:raise ValueError("Invalid asset metadata")
        if not isinstance(paths,list) or not 1<=len(paths)<=500 or any(not isinstance(p,str) for p in paths) or len(set(paths))!=len(paths):raise ValueError("Invalid bundle paths")
        if not isinstance(provenance,dict) or set(provenance)!={"source","author","license"} or any(not isinstance(v,str) or not v.strip() or len(v)>2000 for v in provenance.values()):raise ValueError("Source, author and license required")
        if not isinstance(tags,(list,tuple)) or len(tags)>30 or any(not isinstance(t,str) or not t.strip() or len(t)>80 for t in tags):raise ValueError("Invalid tags")
        if not isinstance(dependencies,(list,tuple)) or len(dependencies)>100:raise ValueError("Invalid dependencies")
        deps=[]
        for dep in dependencies:
            if not isinstance(dep,dict) or set(dep)!={"asset","version"}:raise ValueError("Invalid dependency")
            self.resolve(dep["asset"],dep["version"])
            if dep not in deps:deps.append(dict(dep))
        source=Path(source).resolve()
        manifest=[artifact(source,p) for p in sorted(paths)]
        if sum(a["bytes"] for a in manifest)>MAX_BYTES:raise ValueError("Bundle exceeds size budget")
        doc={"manifest":manifest,"provenance":provenance,"dependencies":sorted(deps,key=lambda d:(d["asset"],d["version"])),"tags":sorted(set(tags))}
        version=fingerprint(doc,{},{"asset":asset,"kind":kind,"title":title})
        bundle=self.blobs/version
        if not bundle.resolve().is_relative_to(self.blobs):raise ValueError("Unconfined bundle")
        if not bundle.exists():
            with tempfile.TemporaryDirectory(dir=self.blobs) as tmp:
                staged=Path(tmp)/"bundle";staged.mkdir()
                for item in manifest:
                    dest=staged/item["path"];dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(source/item["path"],dest)
                verify(staged,manifest)
                try:staged.rename(bundle)
                except OSError:
                    if not bundle.is_dir():raise
        verify(bundle,manifest)
        with self.connect() as db:
            db.execute("INSERT OR IGNORE INTO versions(asset,version,kind,title,document) VALUES(?,?,?,?,?)",(asset,version,kind,title,json.dumps(doc,sort_keys=True,allow_nan=False)))
        return self.get(asset,version)

    def resolve(self, asset, version):
        row=self.get(asset,version)
        doc=row["document"]
        if fingerprint(doc,{},{"asset":asset,"kind":row["kind"],"title":row["title"]})!=version:raise ValueError("Asset metadata changed")
        bundle=(self.blobs/version).resolve()
        if not bundle.is_relative_to(self.blobs):raise ValueError("Unconfined bundle")
        verify(bundle,doc["manifest"])
        return bundle,row

    def closure(self, asset, version):
        done={}
        def visit(a,v,active):
            key=(a,v)
            if key in active:raise ValueError("Dependency cycle")
            if key in done:return
            _,row=self.resolve(a,v)
            for dep in row["document"]["dependencies"]:visit(dep["asset"],dep["version"],active|{key})
            done[key]=row
        visit(asset,version,set())
        return list(done.values())

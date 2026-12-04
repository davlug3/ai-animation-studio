"""Verify downloads, rebuild derived collections only when inputs change, write provenance."""
import hashlib,json,subprocess,sys,os
from pathlib import Path
from download_realism_assets import PROJECT,ROOT
sys.path.insert(0,str(ROOT))
from studio.blender_runtime import command

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def write(path,data):
    temp=path.with_suffix(".tmp");temp.write_text(json.dumps(data,indent=2)+"\n");os.replace(temp,path)

def main():
    blender=os.environ.get("BLENDER","blender")
    subprocess.run([sys.executable,str(ROOT/"scripts/download_realism_assets.py")],check=True)
    lock=json.loads((PROJECT/"downloads.lock.json").read_text())
    script=ROOT/"scripts/prepare_realism_assets.py"
    signature=hashlib.sha256((sha(script)+sha(PROJECT/"downloads.lock.json")+subprocess.check_output(command(blender,["--version"]),text=True).splitlines()[0]).encode()).hexdigest()
    folder=PROJECT/"prepared";folder.mkdir(exist_ok=True)
    state=folder/"state.json"
    names=["rock_07","fern_02","grass_bermuda_01"]
    old=json.loads(state.read_text()) if state.exists() else {}
    if old.get("signature")!=signature or not all((folder/(n+".blend")).is_file() and sha(folder/(n+".blend"))==old.get("hashes",{}).get(n) for n in names):
        subprocess.run(command(blender,["-b","--disable-autoexec","--python-exit-code","1","--python",str(script),"--",str(PROJECT)],[ROOT]),check=True)
        write(state,dict(signature=signature,hashes={n:sha(folder/(n+".blend")) for n in names}))
    else:print("Prepared collections verified; no rebuild")
    files=lock["files"][:]
    for n in names:
        p=folder/(n+".blend")
        files.append(dict(path=str(p.relative_to(PROJECT)),source="Derived from pinned Poly Haven "+n+" by scripts/prepare_realism_assets.py",author="Poly Haven contributors; local preparation",license="CC0-1.0",sha256=sha(p)))
    write(PROJECT/"provenance.json",dict(version=1,files=files))
if __name__=="__main__":main()

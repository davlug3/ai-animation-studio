import argparse, json, subprocess, sys, os, shutil
from pathlib import Path

def validate(p):
    d=json.loads(p.read_text())
    if d.get('schema_version') == 2:
        from .spec import load_v2
        return load_v2(p)[0]
    if d.get('schema_version',1) != 1: raise ValueError('Unsupported schema version')
    assert isinstance(d['fps'],int) and d['fps']>0
    assert len(d['resolution'])==2 and all(isinstance(x,int) and x>0 for x in d['resolution'])
    ids=set()
    for s in d['shots']:
        import re
        assert re.fullmatch(r'[a-zA-Z0-9_-]+',s['id']) and s['id'] not in ids
        ids.add(s['id']); assert isinstance(s['frames'],int) and s['frames']>0
        for k in ('camera_start','camera_end'):
            assert len(s[k])==3 and all(isinstance(x,(int,float)) for x in s[k])
    assert ids
    return d

def main():
    a=argparse.ArgumentParser(); a.add_argument('action',choices=['validate','build','render']); a.add_argument('spec',type=Path); a.add_argument('--blender',default='blender'); a.add_argument('--device',choices=['CPU','CUDA','OPTIX'],default='CPU'); a.add_argument('--output',type=Path,default=Path('output')); n=a.parse_args()
    d=validate(n.spec); print('Validated',len(d['shots']),'shots',flush=True)
    if n.action=='validate': return
    script=Path(__file__).with_name('blender_worker.py').resolve()
    output=n.output.resolve()
    prefix=[n.blender]
    spec=n.spec.resolve()
    if n.blender=='blender' and not shutil.which('blender'):
        if os.environ.get('PREFIX','').startswith('/data/data/com.termux/') and shutil.which('proot-distro'):
            output.mkdir(parents=True,exist_ok=True)
            prefix=['proot-distro','login','ubuntu','--bind',str(script.parent)+':/studio-engine','--bind',str(spec.parent)+':/studio-project','--bind',str(output)+':/studio-output','--','/usr/bin/blender']
            script=Path('/studio-engine')/script.name
            spec=Path('/studio-project')/spec.name
            output=Path('/studio-output')
        else:
            a.error('Blender not found. Install Blender or specify --blender PATH.')
    for shot in d['shots']:
        subprocess.run(prefix+['-b','--factory-startup','--python-exit-code','1','--python',str(script),'--',n.action,str(spec),shot['id'],str(output),n.device],check=True)
if __name__=='__main__': main()

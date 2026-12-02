"""Loopback-only runtime editor with registered pipelines and immutable run snapshots."""
import json
import re
import subprocess
import threading
import uuid
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from studio.parameter_spec import load_parameters
from studio.timeline import validate_timeline

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'output'
RUNS=OUTPUT/'runs'
REGISTRY=ROOT/'studio'/'parameters'
LOCK=threading.Lock()
ACTIVE=set()

def modules():
    return sorted(p.name.removesuffix('.pipeline.json') for p in REGISTRY.glob('*.pipeline.json'))

def write_json(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2))
    tmp.replace(path)

def run_job(module,folder):
    state={'id':folder.name,'module':module,'status':'running','stage':'Starting'}
    def update(**kw):
        state.update(kw);write_json(folder/'status.json',state)
    try:
        spec=json.loads((folder/'pipeline.json').read_text())
        with (folder/'job.log').open('w') as log:
            for step in spec['steps']:
                if step.get('video_only') and spec.get('mode')=='geometry':continue
                update(stage=step['label'])
                args=[a.replace('@run',str(folder)).replace('@root',str(ROOT)) for a in step['args']]
                subprocess.run(args,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=1800)
            for angle in spec.get('views',[]):
                update(stage='Encoding '+angle)
                base=folder/'preview'/angle
                def win(p):
                    return subprocess.check_output(['wslpath','-w',str(p)],text=True).strip()
                subprocess.run(['/mnt/c/msys64/mingw64/bin/ffmpeg.exe','-v','error','-y','-framerate','24','-i',win(base/'frame-%04d.png'),'-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',win(base/'demo.mp4')],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=300)
                if not (base/'demo.mp4').stat().st_size:raise RuntimeError('Empty preview')
        update(status='complete',stage='Complete',views=spec.get('views',[]),geometry=(folder/'viewport/mesh.json').exists())
    except Exception as e:
        update(status='failed',stage='Failed',error=str(e))
    finally:
        with LOCK:ACTIVE.discard(folder.name)

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kw):super().__init__(*args,directory=str(OUTPUT),**kw)
    def reply(self,data,code=200):
        b=json.dumps(data).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def do_GET(self):
        if self.path=='/api/modules':return self.reply(modules())
        if self.path=='/api/jobs':
            jobs=[]
            for p in sorted(RUNS.glob('*/status.json'),key=lambda p:p.stat().st_mtime,reverse=True):
                try:jobs.append(json.loads(p.read_text()))
                except ValueError:pass
            return self.reply(jobs[:100])
        return super().do_GET()
    def do_POST(self):
        if self.path not in ('/api/jobs','/api/timeline'):return self.reply({'error':'Unknown endpoint'},404)
        if self.headers.get('Origin') not in ('http://localhost:8088','http://127.0.0.1:8088') or self.headers.get('Content-Type')!='application/json':
            return self.reply({'error':'Invalid origin or content type'},403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=16384:raise ValueError('Invalid request size')
            data=json.loads(self.rfile.read(n))
            if self.path=='/api/timeline':return self.submit_timeline(data)
            module=data['module']
            if module not in modules():raise ValueError('Unknown module')
            mode=data.get('mode','video')
            if mode not in ('geometry','video'):raise ValueError('Unknown build mode')
            values=data['values']
            if not isinstance(values,dict):raise ValueError('Expected parameter object')
            with LOCK:
                if ACTIVE:return self.reply({'error':'A build is already running'},409)
                ident=uuid.uuid4().hex;folder=RUNS/ident;folder.mkdir(parents=True)
                try:
                    write_json(folder/'configuration.json',values)
                    clean=load_parameters(REGISTRY/(module+'.json'),folder/'configuration.json')
                    write_json(folder/'configuration.json',clean)
                except Exception:
                    (folder/'configuration.json').unlink(missing_ok=True);folder.rmdir();raise
                pipeline=json.loads((REGISTRY/(module+'.pipeline.json')).read_text())
                pipeline['mode']=mode
                if mode=='geometry':pipeline['views']=[]
                write_json(folder/'pipeline.json',pipeline)
                write_json(folder/'status.json',{'id':ident,'module':module,'status':'queued','stage':'Queued'})
                ACTIVE.add(ident)
                threading.Thread(target=run_job,args=(module,folder),daemon=True).start()
            return self.reply({'id':ident},202)
        except (ValueError,KeyError,TypeError) as e:return self.reply({'error':str(e)},400)

    def submit_timeline(self,data):
        source=data['source']
        if not isinstance(source,str) or not re.fullmatch(r'[a-f0-9]{32}',source):
            raise ValueError('Invalid source build')
        base=RUNS/source
        if not (base/'body/body.blend').is_file():
            raise ValueError('Source scene unavailable')
        status=json.loads((base/'status.json').read_text())
        if status['status']!='complete':raise ValueError('Source build incomplete')
        timeline=validate_timeline(data['timeline'])
        if timeline['frames']>600 or len(timeline['tracks'])>100:
            raise ValueError('Interactive build limit: 600 frames and 100 tracks')
        with LOCK:
            if ACTIVE:return self.reply({'error':'A build is already running'},409)
            ident=uuid.uuid4().hex;folder=RUNS/ident;folder.mkdir(parents=True)
            (folder/'body').mkdir()
            write_json(folder/'timeline.json',timeline)
            write_json(folder/'configuration.json',json.loads((base/'configuration.json').read_text()))
            write_json(folder/'pipeline.json',{'mode':'geometry','views':[],'source':source,'steps':[
                {'label':'Apply timeline','args':['blender','-b',str(base/'body/body.blend'),'--python-exit-code','1','--python','@root/scripts/apply_timeline.py','--','@run/timeline.json','@run/body/body.blend']},
                {'label':'Export geometry','args':['blender','-b','@run/body/body.blend','--python-exit-code','1','--python','@root/scripts/export_viewport.py','--','@run/viewport']}
            ]})
            write_json(folder/'status.json',{'id':ident,'module':status['module'],'status':'queued','stage':'Queued'})
            ACTIVE.add(ident)
            threading.Thread(target=run_job,args=(status['module'],folder),daemon=True).start()
        return self.reply({'id':ident},202)

if __name__=='__main__':
    RUNS.mkdir(parents=True,exist_ok=True)
    for p in RUNS.glob('*/status.json'):
        s=json.loads(p.read_text())
        if s['status'] in ('queued','running'):
            s.update(status='failed',stage='Interrupted by server restart');write_json(p,s)
    ThreadingHTTPServer(('127.0.0.1',8088),Handler).serve_forever()

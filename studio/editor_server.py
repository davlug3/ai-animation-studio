"""Loopback-only runtime editor with registered pipelines and immutable run snapshots."""
import json
import mimetypes
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime,timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from studio.parameter_spec import load_parameters
from studio.projects import Projects
from studio.render_progress import progress
from studio.timeline import validate_timeline

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'output'
RUNS=OUTPUT/'runs'
REGISTRY=ROOT/'studio'/'parameters'
LOCK=threading.Lock()
ACTIVE=set()
PROJECTS=Projects(ROOT/"workspace",ROOT/"benchmarks")

def physics_projects():
    return sorted(p.name for p in (ROOT/'benchmarks').iterdir() if p.is_dir() and (p/'production.json').is_file() and any('physics' in s for s in json.loads((p/'production.json').read_text())['scenes']))


def pipeline_project_path(name):
    if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9_-]+",name):raise ValueError("Invalid pipeline project")
    path=(OUTPUT/name/"project.json").resolve();output=OUTPUT.resolve()
    if not path.is_relative_to(output) or not path.is_file():raise ValueError("Unknown pipeline project")
    return path

def pipeline_projects():
    if not OUTPUT.exists():return []
    return [p.parent.name for p in sorted(OUTPUT.glob("*/project.json")) if p.is_file()]

def pipeline_document(name):
    path=pipeline_project_path(name);project=json.loads(path.read_text())
    return {"id":name,"project":project,"qa":project.get("qa",{}),"context":project.get("context",{})}

def pipeline_stage(name,stage,output=None,shot=None,approve=False):
    from studio.pipeline import run_stage
    path=pipeline_project_path(name);root=path.parent
    stage=stage or "research"
    if stage=="mockups":
        target=root/"mockups"
    elif stage=="render":
        target=root/f"rendered-{int(time.time())}"
    elif stage=="render-shot":
        target=root/f"shot-{shot or 'p1'}-{int(time.time())}"
    elif stage=="export":
        target=root/"export"
    else: target=None
    kwargs={"probe":False,"shot":shot,"research":approve,"rights":approve,"visual":approve}
    return run_stage(path,stage,target,**kwargs)


def physics_source(name):
    if name not in physics_projects():raise ValueError('Unknown physics project')
    return ROOT/'benchmarks'/name


def modules():
    return sorted(p.name.removesuffix('.pipeline.json') for p in REGISTRY.glob('*.pipeline.json'))

def write_json(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2))
    tmp.replace(path)

TERMINAL_JOB_STATUSES={'complete','failed','cancelled'}

def read_status(path):
    try:
        data=json.loads(path.read_text())
        return data if isinstance(data,dict) else None
    except (OSError,ValueError,TypeError):
        return None

def cancel_requested(folder):
    status=read_status(folder/'status.json') or {}
    return status.get('status')=='cancel_requested' or (folder/'cancel.flag').is_file()

def reconcile_runs(runs=RUNS):
    runs=Path(runs)
    runs.mkdir(parents=True,exist_ok=True)
    recovered=[]
    for p in sorted(runs.glob('*/status.json')):
        s=read_status(p)
        if s is None:
            recovered.append({'id':p.parent.name,'status':'corrupt'})
            continue
        if s.get('status') in ('queued','running','cancel_requested'):
            s.update(status='failed',stage='Interrupted by server restart',error=s.get('error') or 'Interrupted by server restart',finished_at=time.time())
            write_json(p,s)
            recovered.append({'id':s.get('id',p.parent.name),'status':'failed'})
    return recovered

def run_job(module,folder):
    state={'id':folder.name,'module':module,'status':'running','stage':'Starting','started_at':time.time()}
    def update(**kw):
        state.update(kw)
        if state['status'] in TERMINAL_JOB_STATUSES:state['finished_at']=time.time()
        write_json(folder/'status.json',state)
    def ensure_not_cancelled():
        if cancel_requested(folder):
            raise RuntimeError('Cancelled by user')
    try:
        if cancel_requested(folder):
            raise RuntimeError('Cancelled by user')
        spec=json.loads((folder/'pipeline.json').read_text())
        with (folder/'job.log').open('w') as log:
            for step in spec['steps']:
                if step.get('video_only') and spec.get('mode')=='geometry':continue
                ensure_not_cancelled()
                update(stage=step['label'])
                args=[a.replace('@run',str(folder)).replace('@root',str(ROOT)) for a in step['args']]
                subprocess.run(args,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=1800)
            ensure_not_cancelled()
            ffmpeg=shutil.which("ffmpeg")
            if not ffmpeg:
                win_ffmpeg='/mnt/c/msys64/mingw64/bin/ffmpeg.exe'
                if Path(win_ffmpeg).exists():
                    ffmpeg=win_ffmpeg
            if not ffmpeg:
                raise RuntimeError("FFmpeg required for editor preview encoding")
            def native(p):
                return subprocess.check_output(['wslpath','-w',str(p)],text=True).strip() if ffmpeg.endswith('.exe') else str(p)
            for angle in spec.get('views',[]):
                ensure_not_cancelled()
                update(stage='Encoding '+angle)
                base=folder/'preview'/angle
                subprocess.run([ffmpeg,'-v','error','-nostdin','-y','-framerate','24','-i',native(base/'frame-%04d.png'),'-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',native(base/'demo.mp4')],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=300)
                if not (base/'demo.mp4').stat().st_size:raise RuntimeError('Empty preview')
        reviews=list(folder.glob('director-*/review/index.html'))
        update(status='complete',stage='Complete',video=str((folder/'production.mp4').relative_to(OUTPUT)) if (folder/'production.mp4').is_file() else None,views=spec.get('views',[]),geometry=(folder/'viewport/mesh.json').exists(),review=str(reviews[0].relative_to(OUTPUT)) if reviews else None)
    except Exception as e:
        if str(e)=='Cancelled by user' or cancel_requested(folder):
            update(status='cancelled',stage='Cancelled',error='Cancelled by user')
        else:
            update(status='failed',stage='Failed',error=str(e))
    finally:
        with LOCK:ACTIVE.discard(folder.name)

def production_library():
    paths=list(OUTPUT.glob("director-*/run.json"))+list(RUNS.glob("*/director-*/run.json"))
    entries=[]
    for p in paths:
        try:
            d=json.loads(p.read_text());base=p.parent;prefix=base.relative_to(OUTPUT).as_posix()
            shots=[]
            for shot in d.get("shots",[]):
                sid=shot["id"];folder=base/sid
                if not folder.resolve().is_relative_to(base.resolve()):continue
                media=lambda name: "/"+prefix+"/"+sid+"/"+name if (folder/name).is_file() else None
                shots.append({"id":sid,"frames":shot["frames"],"rendered":len(list(folder.glob("[0-9][0-9][0-9][0-9][0-9][0-9].png"))),"poster":media("000001.png"),"video":media("preview.mp4"),"blend":media("scene.blend")})
            entries.append({"id":prefix,"name":base.name,"status":d.get("status","unknown"),"prompt":d.get("brief",{}).get("prompt",""),"approval":d.get("visual_approval","pending"),"shots":shots,"updated":datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat(),"review":"/"+prefix+"/review/index.html" if (base/"review/index.html").is_file() else None,"manifest":"/"+prefix+"/run.json","error":d.get("error")})
        except (ValueError,OSError,KeyError,TypeError):continue
    return sorted(entries,key=lambda x:x["updated"],reverse=True)

def legacy_media():
    items=[]
    for p in OUTPUT.glob("*"):
        if not p.is_dir() or p.name.startswith("director-") or p.name in ("runs","physics-revisions"):continue
        files=sorted(p.rglob("*.mp4"))+sorted(p.glob("*.png"))
        for f in files:
            if f.is_file() and f.stat().st_size:items.append({"group":p.name,"name":f.name,"url":"/"+f.relative_to(OUTPUT).as_posix(),"type":f.suffix[1:]})
    return items

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kw):super().__init__(*args,directory=str(OUTPUT),**kw)
    def reply(self,data,code=200):
        b=json.dumps(data).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def do_GET(self):
        path=urlsplit(self.path).path
        if path in ("/","/studio","/studio/"):
            return self.ui_file(ROOT/"review"/"studio.html")
        if path in ("/pipeline","/pipeline.html","/reeler"):
            return self.ui_file(ROOT/"review"/"pipeline.html")
        if path=="/api/pipeline/projects":return self.reply(pipeline_projects())
        if path=="/api/pipeline/document":
            query=parse_qs(urlsplit(self.path).query);name=(query.get("id") or query.get("project") or [""])[0]
            return self.reply(pipeline_document(name))
        if path=="/api/pipeline/context":
            query=parse_qs(urlsplit(self.path).query);name=(query.get("id") or query.get("project") or [""])[0]
            from studio.context import context_packet
            return self.reply(context_packet(pipeline_project_path(name)))
        if path=="/api/pipeline/mockups":
            query=parse_qs(urlsplit(self.path).query);name=(query.get("id") or query.get("project") or [""])[0];root=pipeline_project_path(name).parent
            return self.reply({"mockups":json.loads((root/"mockups"/"mockups.json").read_text()) if (root/"mockups"/"mockups.json").is_file() else []})
        if path=="/api/projects":return self.reply(PROJECTS.list())
        if path=="/api/projects/templates":return self.reply(PROJECTS.templates_list())
        if path=="/api/projects/template-status":return self.reply(PROJECTS.template_status())
        if path=="/api/projects/schema":
            return self.reply({n:json.loads((ROOT/"studio"/"schemas"/(n+".schema.json")).read_text()) for n in ("production","assets")})
        if path=="/api/projects/document":
            try:
                q=parse_qs(urlsplit(self.path).query)
                return self.reply(PROJECTS.document(q["id"][0],q.get("revision",[None])[0]))
            except (ValueError,KeyError,OSError) as e:return self.reply({"error":str(e)},400)
        if path=="/api/assembly/sources":
            from studio.assembly import load_run
            sources=[]
            for entry in production_library():
                if entry["status"]!="ready_for_review":continue
                try:
                    folder,manifest=load_run(OUTPUT,entry["id"])
                    sources.append(entry)
                except (ValueError,OSError,KeyError):continue
            audio=[p.name for p in (OUTPUT/"audio").glob("*") if p.is_file() and p.suffix.lower() in (".wav",".mp3",".m4a",".flac",".ogg")]
            return self.reply({"runs":sources,"audio":sorted(audio)})
        if path=="/api/library":return self.reply(production_library())
        if path=="/api/media":return self.reply(legacy_media())
        if path.startswith("/tools/"):
            name=path.removeprefix("/tools/")
            if name in {"editor.html","editor.js","timeline.html","timeline.js","timeline-model.js","timeline.css","viewport.html","viewport.js","theme.css","physics.html","index.html","review.js","review.json","studio.css","studio.js","studio.html","projects.html","projects.js","projects.css","pipeline.html","pipeline.js","render-status.js","scene-view.js","shot-sequence.js","assembly.html","assembly.js"}:
                return self.ui_file(ROOT/"review"/name)
            return self.reply({"error":"Unknown tool"},404)
        if path.startswith("/parameters/"):
            name=path.removeprefix("/parameters/")
            if re.fullmatch(r"[a-z_-]+\.json",name) and (REGISTRY/name).is_file():return self.ui_file(REGISTRY/name)
            return self.reply({"error":"Unknown parameter definition"},404)
        if urlsplit(self.path).path.rstrip('/')=='/physics':
            page=(ROOT/'review'/'physics.html').read_bytes()
            self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(page)));self.end_headers();self.wfile.write(page);return
        if self.path=='/api/physics/projects':return self.reply(physics_projects())
        if urlsplit(self.path).path=='/api/physics/project':
            try:
                from studio.physics_runtime import definition
                name=parse_qs(urlsplit(self.path).query)['name'][0]
                data=json.loads((physics_source(name)/'production.json').read_text())
                return self.reply({'schema':definition(),'scenes':{s['id']:s['physics'] for s in data['scenes'] if 'physics' in s}})
            except (ValueError,KeyError) as e:return self.reply({'error':str(e)},400)
        if self.path=='/api/modules':return self.reply(modules())
        if path=="/api/providers":
            query=parse_qs(urlsplit(self.path).query);name=(query.get("id") or query.get("project") or [""])[0]
            from studio.provider_registry import load_provider_registry
            if name: return self.reply(load_provider_registry(pipeline_project_path(name)))
            return self.reply({k:{"provider":"manual"} for k in []})
        if self.path=='/api/jobs':
            jobs=[]
            for p in sorted(RUNS.glob('*/status.json'),key=lambda p:p.stat().st_mtime,reverse=True):
                try:
                    job=read_status(p)
                    if not isinstance(job,dict):
                        jobs.append({'id':p.parent.name,'status':'corrupt','stage':'Corrupt status file'})
                        continue
                    if job.get('status') in ('running','complete','failed','cancel_requested','cancelled'):
                        detail=progress(p.parent)
                        if detail:job['progress']=detail
                    if job.get('started_at'):job['elapsed_seconds']=round(max(0,job.get('finished_at',time.time())-job['started_at']))
                    jobs.append(job)
                except OSError:pass
            return self.reply(jobs[:100])
        if path.startswith("/api/"):return self.reply({"error":"API endpoint not found. Reload the studio after updating."},404)
        return super().do_GET()
    def ui_file(self,path):
        if not path.is_file():self.send_error(404);return
        b=path.read_bytes();self.send_response(200);self.send_header("Content-Type",mimetypes.guess_type(str(path))[0] or "application/octet-stream");self.send_header("Content-Length",str(len(b)));self.send_header("Cache-Control","no-cache");self.end_headers();self.wfile.write(b)

    def do_POST(self):
        if self.path not in ('/api/jobs','/api/jobs/cancel','/api/timeline','/api/physics/jobs','/api/projects/create','/api/projects/save','/api/projects/render','/api/assembly/export','/api/pipeline/chat','/api/pipeline/chat-apply','/api/pipeline/stage','/api/pipeline/mockups','/api/pipeline/approve','/api/providers'):return self.reply({'error':'Unknown endpoint'},404)
        if self.headers.get('Origin') not in tuple(f'http://{host}:{self.server.server_port}' for host in ('localhost','127.0.0.1')) or self.headers.get('Content-Type')!='application/json':
            return self.reply({'error':'Invalid origin or content type'},403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=(16*1024*1024 if self.path=="/api/projects/save" else 16384):raise ValueError('Invalid request size')
            data=json.loads(self.rfile.read(n))
            if self.path=="/api/pipeline/chat":
                name=data["id"];request=data["request"];project=pipeline_project_path(name);proposal=project.with_suffix(".proposal.json")
                from studio.chat import propose_change
                result=propose_change(project,request);proposal.write_text(json.dumps(result,indent=2)+"\n")
                return self.reply(result)
            if self.path=="/api/pipeline/chat-apply":
                name=data["id"];project=pipeline_project_path(name);proposal=project.with_suffix(".proposal.json")
                from studio.chat import apply_chat_proposal
                return self.reply(apply_chat_proposal(project,proposal,approve=bool(data.get("approve"))))
            if self.path=="/api/pipeline/stage":
                name=data["id"];stage=data.get("stage","research");shot=data.get("shot");approve=bool(data.get("approve"))
                return self.reply(pipeline_stage(name,stage,shot=shot,approve=approve))
            if self.path=="/api/pipeline/mockups":
                name=data["id"];return self.reply(pipeline_stage(name,"mockups"))
            if self.path=="/api/pipeline/approve":
                name=data["id"];project=pipeline_project_path(name);doc=json.loads(project.read_text())
                from studio.pipeline import approve_project,write_project
                approve_project(doc,research=bool(data.get("research")),rights=bool(data.get("rights")),visual=bool(data.get("visual")));write_project(doc,project);return self.reply(doc["qa"])
            if self.path=="/api/providers":
                name=data["id"];project=pipeline_project_path(name);root=project.parent
                from studio.provider_registry import load_provider_registry,save_provider_registry
                registry=load_provider_registry(project);registry[data["stage"]].update({k:v for k,v in data.items() if k in ("provider","model","base_url","voice")});save_provider_registry(project,registry);return self.reply(registry)
            if self.path=='/api/jobs/cancel':
                job_id=data.get('id')
                if not isinstance(job_id,str) or not re.fullmatch(r'[a-f0-9]{32}',job_id):raise ValueError('Invalid job id')
                folder=(RUNS/job_id).resolve()
                if not folder.is_relative_to(RUNS.resolve()):raise ValueError('Invalid job path')
                status_path=folder/'status.json'
                status=read_status(status_path)
                if status is None:raise ValueError('Unknown job')
                if status.get('status') in ('queued','running'):
                    status.update(status='cancel_requested',stage='Cancelling')
                    write_json(status_path,status)
                    (folder/'cancel.flag').write_text('cancelled\n')
                    return self.reply({'id':job_id,'status':'cancel_requested'})
                return self.reply({'id':job_id,'status':status.get('status')})
            if self.path=='/api/assembly/export':
                from studio.assembly import validate
                with LOCK:
                    if ACTIVE:return self.reply({'error':'A render or export is already running'},409)
                    _,config=validate(OUTPUT,data)
                    ident=uuid.uuid4().hex;folder=RUNS/ident;folder.mkdir(parents=True)
                    write_json(folder/'assembly-input.json',config)
                    write_json(folder/'pipeline.json',{'steps':[{'label':'Assembling final video','args':[sys.executable,'-m','studio.assembly',str(OUTPUT),str(folder/'assembly-input.json'),str(folder)]}]})
                    write_json(folder/'status.json',{'id':ident,'module':'assembly','status':'queued','stage':'Queued'})
                    ACTIVE.add(ident)
                    threading.Thread(target=run_job,args=('assembly',folder),daemon=True).start()
                    return self.reply({'id':ident},202)
            if self.path.startswith('/api/projects/'):
                with LOCK:
                    if self.path.endswith('/create'):
                        return self.reply(PROJECTS.create(data['id'],data['title'],data['template']),201)
                    if self.path.endswith('/save'):
                        return self.reply(PROJECTS.save(data['id'],data['base'],data['production'],data['assets'],data['brief'],data.get('note','Edited scene')))
                    if ACTIVE:return self.reply({'error':'A build is already running'},409)
                    revision=PROJECTS.revision(data['id'],data['revision'])
                    ident=uuid.uuid4().hex;folder=RUNS/ident;folder.mkdir(parents=True)
                    write_json(folder/'pipeline.json',{'steps':[{'label':'Render project revision','args':[sys.executable,'-m','studio.director','execute',str(revision),'--root',str(folder)]}]})
                    write_json(folder/'status.json',{'id':ident,'module':'project:'+data['id'],'status':'queued','stage':'Queued'})
                    ACTIVE.add(ident)
                    threading.Thread(target=run_job,args=('project:'+data['id'],folder),daemon=True).start()
                    return self.reply({'id':ident},202)
            if self.path=='/api/physics/jobs':return self.submit_physics(data)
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
        except (ValueError,KeyError,TypeError,OSError) as e:return self.reply({'error':str(e)},400)

    def submit_physics(self,data):
        from studio.physics_runtime import snapshot
        source=physics_source(data['project'])
        with LOCK:
            if ACTIVE:return self.reply({'error':'A build is already running'},409)
            revision=snapshot(source,data['scenes'],OUTPUT/'physics-revisions')
            ident=uuid.uuid4().hex;folder=RUNS/ident;folder.mkdir(parents=True)
            write_json(folder/'pipeline.json',{'steps':[{'label':'Build and render physics revision','args':[sys.executable,'-m','studio.director','execute',str(revision),'--root',str(folder)]}]})
            write_json(folder/'status.json',{'id':ident,'module':'physics','status':'queued','stage':'Queued'})
            ACTIVE.add(ident)
            threading.Thread(target=run_job,args=('physics',folder),daemon=True).start()
        return self.reply({'id':ident},202)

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
    reconcile_runs(RUNS)
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8088);args=parser.parse_args()
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()

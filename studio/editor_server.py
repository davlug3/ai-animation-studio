"""Loopback-only runtime editor with registered pipelines and immutable run snapshots."""
import json
import mimetypes
import os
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
from urllib.parse import parse_qs, quote, urlsplit

from studio.parameter_spec import load_parameters
from studio.projects import Projects
from studio.render_progress import progress
from studio.timeline import validate_timeline

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=Path(os.environ.get('REELER_OUTPUT_ROOT',str(ROOT/'output'))).resolve()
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


def _pipeline_media_url(project_id: str, root: Path, value: str | None) -> str | None:
    if not value:
        return None
    try:
        path = Path(value)
        if not path.is_absolute():
            path = root / path
        relative = path.resolve().relative_to(root.resolve())
    except (ValueError, OSError):
        return None
    if not path.is_file():
        return None
    return "/" + quote(project_id, safe="") + "/" + quote(relative.as_posix(), safe="/")


def _rendered_shot(root: Path, beat_id: str) -> tuple[Path | None, list[Path]]:
    rendered_shot = "beat_" + beat_id
    roots = [
        root / "rendered",
        root / "render",
        root / ("rendered-" + beat_id),
        root / ("shot-" + beat_id),
    ]
    roots.extend(root.glob("rendered*"))
    roots.extend(root.glob("shot-*"))
    matches = []
    for base in roots:
        if not base.is_dir():
            continue
        candidates = [base / rendered_shot, base / "render" / rendered_shot, base / rendered_shot / "render"]
        for shot_dir in candidates:
            if not shot_dir.is_dir():
                continue
            frames = sorted(shot_dir.glob("*.png"))
            scene = shot_dir / "scene.blend"
            has_scene = scene.is_file()
            if not has_scene and not frames:
                continue
            timestamps = [p.stat().st_mtime for p in frames if p.exists()]
            if has_scene: timestamps.append(scene.stat().st_mtime)
            matches.append((max(timestamps or [0]), scene if has_scene else None, frames))
    if not matches:
        return None, []
    _, scene, frames = max(matches, key=lambda item: item[0])
    return scene, frames


def shot_grid(project: dict, root: Path, project_id: str = "") -> list:
    """Merge canonical storyboard, shotlist, mockup and rendered-shot evidence."""
    root = Path(root); project_id = project_id or root.name
    script_beats = {b.get("id"): b for b in project.get("script", {}).get("beats", []) if b.get("id")}
    storyboard_by_beat = {p.get("beat"): p for p in project.get("storyboard", []) if p.get("beat")}
    mockups_by_beat = {m.get("beat"): m for m in project.get("mockups", []) if m.get("beat")}
    mockups_file = root / "mockups" / "mockups.json"
    if mockups_file.is_file():
        try:
            saved_mockups = json.loads(mockups_file.read_text())
            if isinstance(saved_mockups, list):
                for mockup in saved_mockups:
                    if mockup.get("beat"): mockups_by_beat[mockup["beat"]] = mockup
        except (ValueError, OSError):
            pass
    # Disk mockups are authoritative when project JSON has not been refreshed.
    shotlist = project.get("shotlist") or []
    if not shotlist:
        shotlist = [
            {"id": f"shot-sb-{beat_id}", "storyboard": f"sb-{beat_id}", "frames": 1}
            for beat_id in script_beats
        ]
    fps = float(project.get("fps", 24) or 24)
    elapsed_frames = 0
    cards = []
    for index, shot in enumerate(shotlist, 1):
        storyboard_id = shot.get("storyboard", "")
        beat_id = storyboard_by_beat and next(
            (beat for beat, panel in storyboard_by_beat.items() if panel.get("id") == storyboard_id),
            None,
        )
        if not beat_id:
            sid = str(shot.get("id", ""))
            for prefix in ("shot-sb-", "shot-", "sb-", "beat_"):
                if sid.startswith(prefix): sid = sid.removeprefix(prefix); break
            beat_id = sid or next(iter(script_beats), f"p{index}")
        # Storyboard IDs conventionally begin `sb-`; stable script IDs are authoritative.
        for candidate, panel in storyboard_by_beat.items():
            if panel.get("id") == storyboard_id or panel.get("id") == f"sb-{beat_id}":
                beat_id = candidate; break
        beat = script_beats.get(beat_id, {})
        panel = storyboard_by_beat.get(beat_id, {})
        frames = max(1, int(shot.get("frames", 1) or 1))
        start_frame = elapsed_frames + 1
        end_frame = elapsed_frames + frames
        elapsed_frames += frames
        seconds = float(beat.get("seconds", panel.get("seconds", frames / fps)) or 0)
        mockup = mockups_by_beat.get(beat_id)
        mockup_card = None
        if mockup:
            source_url = _pipeline_media_url(project_id, root, mockup.get("path"))
            ai_url = _pipeline_media_url(project_id, root, mockup.get("ai_path"))
            mockup_card = dict(mockup)
            mockup_card["source_url"] = source_url
            mockup_card["ai_url"] = ai_url
            mockup_card["url"] = ai_url or source_url
            if mockup_card["url"] and mockup.get("path", "").endswith(".svg"):
                mockup_card["format"] = "png" if ai_url else mockup.get("format", "svg")
        scene, rendered_frames = _rendered_shot(root, beat_id)
        rendered_frame = None
        if rendered_frames:
            middle = rendered_frames[len(rendered_frames) // 2]
            rendered_frame = {"path": str(middle), "url": _pipeline_media_url(project_id, root, str(middle))}
        scene_url = _pipeline_media_url(project_id, root, str(scene) if scene else None)
        cards.append({
            "stable_id": shot.get("id") or f"shot-sb-{beat_id}",
            "shotlist_id": shot.get("id") or f"shot-sb-{beat_id}",
            "render_shot": "beat_" + beat_id,
            "rendered_shot": "beat_" + beat_id,
            "beat": beat_id,
            "storyboard": storyboard_id or f"sb-{beat_id}",
            "shot_number": index,
            "shot_total": len(shotlist),
            "title": beat.get("on_screen", panel.get("visual", beat_id)),
            "on_screen": beat.get("on_screen", ""),
            "voiceover": beat.get("vo", ""),
            "role": beat.get("role", ""),
            "visual": panel.get("visual", ""),
            "camera": shot.get("camera") or panel.get("camera") or "",
            "transition": panel.get("transition", "cut"),
            "scene": shot.get("scene", "main"),
            "seconds": seconds,
            "frames": frames,
            "fps": fps,
            "start_frame": start_frame,
            "end_frame": end_frame,
            "start_s": round((start_frame - 1) / fps, 3),
            "end_s": round(end_frame / fps, 3),
            "audio": shot.get("audio", beat_id),
            "animation": shot.get("animation") or shot.get("animation_tracks") or [],
            "camera_animation": shot.get("camera_keys") or shot.get("camera_animation") or [],
            "mockup": mockup_card,
            "rendered_frame": rendered_frame,
            "rendered_frame_count": len(rendered_frames),
            "rendered_scene": str(scene) if scene else None,
            "rendered_scene_url": scene_url,
            "open_in_blender": scene_url,
            "visual_approval": project.get("qa", {}).get("visual_approval", "pending"),
        })
    return cards


def pipeline_shots(name):
    path = pipeline_project_path(name)
    project = json.loads(path.read_text())
    return shot_grid(project, path.parent, name)


def assisted_path(name, create_root=False):
    if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9_-]+",name):raise ValueError("Invalid assisted session")
    output=OUTPUT.resolve();root=(output/"assisted").resolve()
    if create_root:root.mkdir(parents=True,exist_ok=True)
    path=(root/name/"session.json").resolve()
    if not path.is_relative_to(root):raise ValueError("Invalid assisted session path")
    return path


def assisted_projects():
    root=OUTPUT/"assisted"
    if not root.is_dir():return []
    return [p.parent.name for p in sorted(root.glob("*/session.json")) if p.is_file()]


def assisted_artifact_source(name, value):
    """Keep the browser API from reading arbitrary local files."""
    if not value:return ""
    local=Path(value).expanduser().resolve()
    roots=[OUTPUT.resolve(),(OUTPUT/"assisted"/name).resolve(),(Path.home()/"Downloads").resolve(),(Path.home()/".cache/opencode/tmp/opencode").resolve()]
    if not any(local.is_relative_to(root) for root in roots):
        raise ValueError("Artifact paths must be under output/, Downloads/, or the session")
    return str(local)


def assisted_document(name):
    from studio.assisted import evaluate, load_session, questions, next_step
    path=assisted_path(name)
    if not path.is_file():raise ValueError("Unknown assisted session")
    session=load_session(path)
    outputs=[]
    for output in session.get("outputs",[]):
        item=dict(output)
        if output.get("path"):
            item["url"]="/assisted/"+name+"/"+str(output["path"]).replace("\\","/").lstrip("/")
        outputs.append(item)
    session["outputs"]=outputs
    evaluation=evaluate(path)
    evaluation.pop("session",None)
    return {
        "id":name,"session":session,"evaluation":evaluation,
        "questions":questions(session,session.get("current_stage","intent")),
        "next":next_step(path),
        "review_url":("/assisted/"+name+"/"+str(session.get("review_page")).lstrip("/")) if session.get("review_page") else None,
    }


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
    def list_directory(self, path):
        self.send_error(404)
        return None

    def do_HEAD(self):
        if urlsplit(self.path).path == '/api/production/assets/preview':
            return self.asset_preview(head=True)
        if urlsplit(self.path).path == '/api/production/jobs/artifact':
            return self.production_media(head=True)
        return super().do_HEAD()

    def asset_preview(self, head=False):
        from studio.asset_media import preview
        from studio.review_stream import serve
        try:
            q=parse_qs(urlsplit(self.path).query)
            media,record=preview(OUTPUT,q["asset"][0],q["version"][0],q["path"][0])
            serve(self,media,head=head,expected=record)
        except (ValueError,KeyError,OSError,TypeError):
            self.send_error(404)

    def production_media(self, head=False):
        from studio.job_api import resolve_review_artifact
        from studio.review_stream import serve
        try:
            media, record = resolve_review_artifact(self.path, OUTPUT, with_record=True)
        except (ValueError, KeyError, OSError, TypeError):
            self.send_error(404)
            return
        try:
            serve(self, media, head=head, expected=record)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def send_head(self):
        # Protect both GET and HEAD, including decoded paths and symlink aliases.
        target = Path(self.translate_path(self.path)).resolve()
        root = OUTPUT.resolve()
        private = {'production-jobs.sqlite','production-projects.sqlite','production-costs.sqlite','production-reviews.sqlite','production-snapshots','production-attempts','native-cache','asset-library','asset-inbox','director-plans.sqlite','render-preferences.sqlite'}
        if not target.is_relative_to(root) or any(part == name or part.startswith(name+'-') for part in target.relative_to(root).parts for name in private):
            self.send_error(404)
            return None
        return super().send_head()

    def do_GET(self):
        path=urlsplit(self.path).path
        from urllib.parse import unquote
        private = {'production-jobs.sqlite','production-projects.sqlite','production-costs.sqlite','production-reviews.sqlite','production-snapshots','production-attempts','native-cache','asset-library','asset-inbox','director-plans.sqlite','render-preferences.sqlite'}
        if any(part.split('-sqlite')[0] in private or any(part.startswith(name + '-') for name in private) for part in unquote(path).split('/')):
            return self.reply({'error':'Private production storage'},404)
        from studio.job_api import dispatch_get, resolve_review_artifact
        if path == '/api/production/jobs/artifact':
            return self.production_media()
        if path == '/api/production/render-settings':
            from .render_preferences import load
            return self.reply(load(OUTPUT))
        if path in ('/api/production/sources' ,'/api/production/document','/api/production/revisions'):
            from studio import workspace_api
            from studio.production_runtime import Runtime
            try:
                if path.endswith('/sources'):
                    return self.reply({'sources':workspace_api.sources(ROOT)})
                q=parse_qs(urlsplit(self.path).query)
                runtime=Runtime(OUTPUT)
                if path.endswith('/revisions'):
                    return self.reply({'revisions':workspace_api.revisions(runtime,q['project'][0])})
                return self.reply(workspace_api.document(runtime,q['project'][0],q.get('revision',[None])[0]))
            except (ValueError,KeyError,OSError,TypeError):
                return self.reply({'error':'Project or revision unavailable'},404)
        if path == '/api/production/assets/preview':
            return self.asset_preview()
        if path.startswith('/api/production/editorial/'):
            from studio.production_runtime import Runtime
            from studio.editorial import sources
            try:
                q=parse_qs(urlsplit(self.path).query)
                runtime=Runtime(OUTPUT)
                if path.endswith('/sources'):return self.reply({'sources':sources(runtime)})
                if path.endswith('/list'):return self.reply({'projects':[p for p in runtime.projects.list_projects() if p['mode']=='hybrid' and runtime.projects.get(p['id'])['revision']['document'].get('kind')=='editorial']})
                if path.endswith('/document'):
                    doc=runtime.projects.get(q['project'][0])
                    if doc['revision']['document'].get('kind')!='editorial':raise ValueError('Editorial project required')
                    return self.reply(doc)
                return self.reply({'error':'Unknown editorial endpoint'},404)
            except (ValueError,KeyError,OSError,TypeError):
                return self.reply({'error':'Editorial request failed'},400)
        if path.startswith('/api/production/director/'):
            from studio.director_planning import store
            try:
                q=parse_qs(urlsplit(self.path).query)
                db=store(OUTPUT)
                if path.endswith('/list'):return self.reply({'plans':db.list_projects()})
                if path.endswith('/revisions'):
                    db.get(q['name'][0])
                    with db.transaction() as conn:
                        rows=[dict(row) for row in conn.execute('SELECT id,parent FROM revisions WHERE project=? ORDER BY rowid DESC',(q['name'][0],))]
                    return self.reply({'revisions':rows})
                if path.endswith('/document'):return self.reply(db.get(q['name'][0],q.get('revision',[None])[0]))
                return self.reply({'error':'Unknown director endpoint'},404)
            except (ValueError,KeyError,OSError,TypeError):
                return self.reply({'error':'Director plan unavailable'},400)
        if path.startswith('/api/production/assets/'):
            from studio.asset_library import AssetLibrary
            from studio.asset_library_api import sources,source_files
            try:
                q=parse_qs(urlsplit(self.path).query)
                library=AssetLibrary(OUTPUT)
                if path.endswith('/list'):
                    return self.reply({'assets':library.list(q.get('q',[''])[0],q.get('kind',[''])[0],int(q.get('limit',['100'])[0]),int(q.get('offset',['0'])[0]))})
                if path.endswith('/sources'):
                    return self.reply({'sources':sources(OUTPUT)})
                if path.endswith('/files'):
                    return self.reply({'files':source_files(OUTPUT,q['source'][0])})
                if path.endswith('/entries'):
                    bundle,row=library.resolve(q['asset'][0],q['version'][0])
                    if row['kind']!='catalog':raise ValueError('Catalog required')
                    from studio.spec import safe_path
                    spec=json.loads((bundle/'production.json').read_text())
                    catalog=json.loads(safe_path(bundle,spec['asset_catalog']).read_text())
                    return self.reply({'assets':[{'id':a['id'],'license':a['license']} for a in catalog['assets']],'materials':[m['id'] for m in catalog['materials']]})
                if path.endswith('/attribution'):
                    from studio.asset_derivatives import attribution
                    return self.reply(attribution(OUTPUT,q['asset'][0],q['version'][0]))
                if path.endswith('/closure'):
                    return self.reply({'assets':library.closure(q['asset'][0],q['version'][0])})
                return self.reply({'error':'Unknown asset endpoint'},404)
            except (ValueError,KeyError,OSError,TypeError):
                return self.reply({'error':'Asset request invalid or integrity check failed'},400)
        if path == '/api/production/modules':
            from studio.workspace_parameters import module_registry
            return self.reply({'modules':module_registry(REGISTRY)})
        if path == '/api/production/parameters':
            from studio.workspace_parameters import fields
            return self.reply({'fields':fields()})
        if path == '/api/production/sessions':
            return self.reply({'sessions':assisted_projects()})
        if path == '/api/production/review':
            from studio.visual_review import history
            q=parse_qs(urlsplit(self.path).query)
            return self.reply({'reviews':history(OUTPUT,q.get('id',[''])[0])})
        if path == '/api/production/projects':
            from studio.project_store import ProjectStore
            db = OUTPUT / 'production-projects.sqlite'
            return self.reply({'projects':ProjectStore(db).list_projects() if db.is_file() else []})
        durable = dispatch_get(self.path, OUTPUT / 'production-jobs.sqlite')
        if durable is not None:
            return self.reply(*durable)
        if path in ("/","/workspace","/workspace/"):
            return self.ui_file(ROOT/"review"/"assisted.html")
        if path in ("/studio","/studio/"):
            return self.ui_file(ROOT/"review"/"studio.html")
        if path in ("/pipeline","/pipeline.html","/reeler"):
            return self.ui_file(ROOT/"review"/"pipeline.html")
        if path in ("/assisted","/assist","/external-ai","/assisted.html"):
            return self.ui_file(ROOT/"review"/"assisted.html")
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
        if path=="/api/pipeline/shots":
            query=parse_qs(urlsplit(self.path).query);name=(query.get("id") or query.get("project") or [""])[0]
            return self.reply(pipeline_shots(name))
        if path=="/api/assisted/projects":return self.reply(assisted_projects())
        if path=="/api/assisted/document":
            query=parse_qs(urlsplit(self.path).query);name=(query.get("id") or query.get("project") or [""])[0]
            return self.reply(assisted_document(name))
        if path=="/api/assisted/prompt":
            query=parse_qs(urlsplit(self.path).query);name=(query.get("id") or query.get("project") or [""])[0];stage=(query.get("stage") or ["intent"])[0];shot=(query.get("shot") or [""])[0];app=(query.get("app") or [""])[0] or None;mode=(query.get("mode") or ["handoff"])[0]
            from studio.assisted import load_session,prompt_pack
            session_path=assisted_path(name);session=load_session(session_path);return self.reply(prompt_pack(session,stage,shot,app,mode))
        if path=="/api/assisted/shots":
            query=parse_qs(urlsplit(self.path).query);name=(query.get("id") or query.get("project") or [""])[0];app=(query.get("app") or [""])[0] or None
            from studio.assisted import load_session,shot_prompts
            return self.reply(shot_prompts(load_session(assisted_path(name)),app))
        if path=="/api/assisted/questions":
            query=parse_qs(urlsplit(self.path).query);name=(query.get("id") or query.get("project") or [""])[0];stage=(query.get("stage") or [None])[0]
            from studio.assisted import load_session,questions
            return self.reply(questions(load_session(assisted_path(name)),stage))
        if path=="/api/assisted/next":
            query=parse_qs(urlsplit(self.path).query);name=(query.get("id") or query.get("project") or [""])[0]
            from studio.assisted import next_step
            return self.reply(next_step(assisted_path(name)))
        if path=="/api/assisted/schema":
            query=parse_qs(urlsplit(self.path).query);stage=(query.get("stage") or ["shotlist"])[0];kind=(query.get("kind") or ["output"])[0]
            from studio.assisted_contracts import stage_input_schema, stage_output_schema
            if kind=="input":return self.reply(stage_input_schema(stage))
            if kind=="data":return self.reply(stage_output_schema(stage)["properties"]["data"])
            return self.reply(stage_output_schema(stage))
        if path=="/api/assisted/suggestions":
            from studio.assisted_suggestions import provider_status
            return self.reply(provider_status())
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
            if name in {"editor.html","editor.js","timeline.html","timeline.js","timeline-model.js","timeline.css","viewport.html","viewport.js","theme.css","physics.html","index.html","review.js","review.json","studio.css","studio.js","studio.html","projects.html","projects.js","projects.css","pipeline.html","pipeline.js","render-status.js","scene-view.js","shot-sequence.js","assembly.html","assembly.js","assisted.html","assisted.js","assisted.css"}:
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
        if path=="/api/settings/keys":
            from studio.secrets import list_status
            return self.reply(list_status())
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
        from studio.job_api import POST_ROUTES, dispatch_post
        if self.path not in ('/api/jobs','/api/jobs/cancel','/api/timeline','/api/physics/jobs','/api/projects/create','/api/projects/save','/api/projects/render','/api/assembly/export','/api/pipeline/chat','/api/pipeline/chat-apply','/api/pipeline/stage','/api/pipeline/mockups','/api/pipeline/approve','/api/providers','/api/assisted/new','/api/assisted/chat','/api/assisted/output','/api/assisted/stage-output','/api/assisted/stage-output/validate','/api/assisted/suggestions','/api/assisted/answer','/api/assisted/rights','/api/assisted/advance','/api/assisted/approve-output','/api/assisted/assemble','/api/assisted/package','/api/assisted/revise','/api/assisted/approve','/api/assisted/revision','/api/settings/keys') and not self.path.startswith('/api/settings/keys/') and self.path not in POST_ROUTES:return self.reply({'error':'Unknown endpoint'},404)
        if self.headers.get('Origin') not in tuple(f'http://{host}:{self.server.server_port}' for host in ('localhost','127.0.0.1')) or self.headers.get('Content-Type')!='application/json':
            return self.reply({'error':'Invalid origin or content type'},403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if self.path in ("/api/projects/save","/api/production/revise","/api/production/director/compile"):limit=16*1024*1024
            elif self.path in ("/api/production/director/save","/api/production/editorial/save"):limit=4*1024*1024
            elif self.path in ('/api/assisted/output','/api/assisted/stage-output','/api/assisted/stage-output/validate'):limit=4*1024*1024
            elif self.path in ('/api/assisted/chat','/api/assisted/revise','/api/assisted/revision'):limit=256*1024
            elif self.path=='/api/assisted/suggestions':limit=64*1024
            else:limit=16384
            if not 0<n<=limit:raise ValueError('Invalid request size')
            data=json.loads(self.rfile.read(n))
            if self.path in POST_ROUTES:
                return self.reply(*dispatch_post(self.path, data, OUTPUT, repository=ROOT))
            if self.path=="/api/assisted/suggestions":
                from studio.assisted_suggestions import suggest
                try:
                    return self.reply(suggest(data))
                except ValueError as exc:
                    return self.reply({"ok":False,"code":"invalid","message":str(exc)},400)
            if self.path=="/api/assisted/new":
                name=data.get("id") or data.get("name") or uuid.uuid4().hex
                session_path=assisted_path(name,create_root=True);session_path.parent.mkdir(parents=True,exist_ok=True)
                from studio.assisted import new_session
                with LOCK:
                    new_session(
                        data.get("prompt") or data.get("message") or "",session_path,
                        app=data.get("app","chatgpt"),style=data.get("style",""),
                        duration_seconds=int(data.get("duration_seconds") or data.get("duration") or 30),
                        aspect_ratio=data.get("aspect_ratio") or data.get("aspect") or "9:16",
                        output_type=data.get("output_type","video"),session_id=name,
                    )
                return self.reply(assisted_document(name))
            if self.path=="/api/assisted/chat":
                name=data["id"];session_path=assisted_path(name)
                from studio.assisted import handle_message
                with LOCK:
                    result=handle_message(session_path,data.get("message") or data.get("request") or "",stage=data.get("stage"),app=data.get("app"),mode=data.get("mode","handoff"))
                result.pop("session",None);return self.reply(result)
            if self.path=="/api/assisted/answer":
                name=data["id"];session_path=assisted_path(name)
                from studio.assisted import answer_question
                with LOCK:
                    result=answer_question(session_path,data.get("question_id") or data.get("question") or "",data.get("value"))
                return self.reply(result)
            if self.path=="/api/assisted/rights":
                name=data["id"];session_path=assisted_path(name)
                from studio.assisted import set_rights
                values={key:value for key,value in data.items() if key!="id"}
                with LOCK:result=set_rights(session_path,**values)
                result["evaluation"].pop("session",None)
                return self.reply(result)
            if self.path in ("/api/assisted/stage-output","/api/assisted/stage-output/validate"):
                name=data["id"];session_path=assisted_path(name)
                from studio.assisted import import_stage_output, validate_stage_output_import
                payload=data.get("payload")
                if payload is None and data.get("json") not in (None,""):
                    payload=json.loads(data["json"]) if isinstance(data["json"],str) else data["json"]
                artifact_path=assisted_artifact_source(name,data.get("path",""))
                with LOCK:
                    if self.path.endswith("/validate"):
                        result=validate_stage_output_import(session_path,data.get("stage","shotlist"),data.get("content",""),payload,path=artifact_path)
                    else:
                        result=import_stage_output(
                            session_path,data.get("stage","shotlist"),data.get("content",""),payload,
                            path=artifact_path,shot=data.get("shot",""),provider=data.get("provider",""),
                            model=data.get("model",""),rights=data.get("rights","pending"),consent=data.get("consent","pending"),
                            source=data.get("source",""),notes=data.get("notes",""),audio_kind=data.get("audio_kind",""),
                        )
                result.pop("session",None);return self.reply(result)
            if self.path=="/api/assisted/output":
                name=data["id"];session_path=assisted_path(name)
                from studio.assisted import add_output
                with LOCK:
                    result=add_output(
                        session_path,data.get("stage","production"),data.get("kind","text"),data.get("content",""),
                        assisted_artifact_source(name,data.get("path","")),data.get("source_url",""),data.get("shot",""),data.get("provider",""),
                        data.get("model",""),data.get("rights","pending"),data.get("consent","pending"),data.get("source",""),data.get("notes",""),data.get("audio_kind",""),
                    )
                return self.reply(result)
            if self.path=="/api/assisted/approve-output":
                name=data["id"];session_path=assisted_path(name)
                from studio.assisted import approve_output
                with LOCK:
                    result=approve_output(session_path,data.get("output_id") or data.get("output") or "",not bool(data.get("reject")),data.get("note",""),data.get("reviewer",""))
                result["evaluation"].pop("session",None);return self.reply(result)
            if self.path=="/api/assisted/advance":
                name=data["id"];session_path=assisted_path(name)
                from studio.assisted import advance_session
                with LOCK:result=advance_session(session_path,bool(data.get("force")))
                result.pop("session",None);return self.reply(result)
            if self.path=="/api/assisted/assemble":
                name=data["id"];session_path=assisted_path(name)
                from studio.assisted import assemble_session
                with LOCK:result=assemble_session(session_path)
                result["evaluation"].pop("session",None);return self.reply(result)
            if self.path=="/api/assisted/package":
                name=data["id"];session_path=assisted_path(name)
                from studio.assisted import package_session
                dest=OUTPUT/"assisted-packages"/(name+"-"+uuid.uuid4().hex)
                with LOCK:result=package_session(session_path,dest,bool(data.get("require_release")))
                result["url"]="/"+dest.relative_to(OUTPUT).as_posix()
                return self.reply(result)
            if self.path in ("/api/assisted/revise","/api/assisted/revision"):
                name=data["id"];session_path=assisted_path(name)
                from studio.assisted import revise
                with LOCK:
                    result=revise(session_path,data.get("message") or data.get("request") or "",data.get("stage","review"),data.get("shot",""),data.get("mode","handoff"))
                return self.reply(result)
            if self.path=="/api/assisted/approve":
                name=data["id"];session_path=assisted_path(name)
                from studio.assisted import approve
                with LOCK:
                    result=approve(
                        session_path,research=bool(data.get("research")),factual=bool(data.get("factual")),rights=bool(data.get("rights")),
                        voice_consent=bool(data.get("voice_consent")),music=bool(data.get("music")),visual=bool(data.get("visual")),audio=bool(data.get("audio")),
                        render=bool(data.get("render")),captions=bool(data.get("captions")),release=bool(data.get("release")),shot=data.get("shot",""),
                        reviewer=data.get("reviewer",""),note=data.get("note",""),
                    )
                result.pop("session",None);return self.reply(result)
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
                registry=load_provider_registry(project);registry[data["stage"]].update({k:v for k,v in data.items() if k in ("provider","model","base_url","voice","command")});save_provider_registry(project,registry);return self.reply(registry)
            if self.path=="/api/settings/keys" or self.path.startswith("/api/settings/keys/"):
                from studio.secrets import set_key, delete_key, get_key, list_status, PROVIDERS
                from studio.provider_registry import test_provider
                path_rest=self.path.removeprefix("/api/settings/keys")
                parts=path_rest.split("/")
                provider=parts[1] if len(parts)>1 else None
                # For POST /api/settings/keys (no provider in path), read from body
                if not provider and isinstance(data, dict):
                    provider=data.get("provider")
                if provider and provider not in PROVIDERS:return self.reply({"error":"Unknown provider"},400)
                if path_rest.endswith("/delete"):
                    if not provider:return self.reply({"error":"Provider required"},400)
                    delete_key(provider);return self.reply({"ok":True,"provider":provider})
                if path_rest.endswith("/test"):
                    if not provider:return self.reply({"error":"Provider required"},400)
                    key=get_key(provider)
                    base=data.get("base_url") or PROVIDERS[provider]["base_url"]
                    default_models=PROVIDERS[provider]["models"]
                    model=data.get("model") or (default_models[0] if default_models else ("llama3.2" if provider=="ollama" else ""))
                    result=test_provider(provider,model=model,base_url=base)
                    result["keyConfigured"]=bool(key)
                    return self.reply(result)
                if not provider:return self.reply({"error":"Provider required"},400)
                key=data.get("key","")
                base_url=data.get("base_url") or None
                if key:
                    set_key(provider,key,base_url)
                elif base_url is not None:
                    # base_url-only update
                    from studio.secrets import _load,_save
                    d=_load();e=d.get(provider,{});e["base_url"]=base_url;d[provider]=e;_save(d)
                return self.reply(list_status())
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
        except (ValueError,KeyError,TypeError,OSError) as e:
            body={'error':str(e)}
            if getattr(e,'errors',None):body['errors']=e.errors
            return self.reply(body,400)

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

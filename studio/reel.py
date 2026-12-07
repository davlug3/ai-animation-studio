"""Prompt-to-finished-reel (faceless explainer, constrained template)."""
from __future__ import annotations
import json, os, re, subprocess, shutil
from pathlib import Path
from .audio_sync import audio_sync_report
from .director import execute
from .providers import create_provider, ProviderError
from .blender_runtime import command
from . import audio as audio_tools
from . import release as release_manifest

PROFILES = {
    "draft": {"resolution":[360,640], "fps":24, "samples":16, "denoise":True},
    "preview": {"resolution":[360,640], "fps":30, "samples":24, "denoise":True},
    "final": {"resolution":[1080,1920], "fps":30, "samples":64, "denoise":True},
}

def plan_script(prompt: str, max_seconds: float = 30.0) -> dict:
    raw = " ".join(prompt.replace("\n"," ").split()).strip()
    if not raw: raise ValueError("prompt required")
    parts = re.split(r'[.!?]\s+|;\s+|\n+', raw)
    parts = [p.strip(" -•") for p in parts if p.strip()]
    hook = parts[0][:42] if parts else raw[:42]
    points = parts[1:4] if len(parts) > 1 else [raw[:48], "Keep it simple", "Make it visual"]
    defaults = ["Keep it simple","Make it visual","Take action now"]
    while len(points) < 3: points.append(defaults[len(points)])
    points = [p[:48] for p in points[:3]]
    cta = parts[4][:36] if len(parts) > 4 else "Follow for more"
    # scale to max_seconds (default 14s, cap 30s for Reels)
    base = [2.5,3.0,3.0,3.0,2.5]
    target = min(max_seconds, 30.0)
    if target < sum(base):
        scale = target/sum(base)
        base = [max(1.0, round(x*scale,2)) for x in base]
    beats = [
        {"id":"hook","role":"hook","on_screen":hook,"vo":hook,"seconds":base[0]},
        {"id":"p1","role":"point","on_screen":points[0],"vo":points[0],"seconds":base[1]},
        {"id":"p2","role":"point","on_screen":points[1],"vo":points[1],"seconds":base[2]},
        {"id":"p3","role":"point","on_screen":points[2],"vo":points[2],"seconds":base[3]},
        {"id":"cta","role":"cta","on_screen":cta,"vo":cta,"seconds":base[4]},
    ]
    return {"schema_version":"0.1","mode":"template-nonfiction-unverified","prompt":raw,"title":hook[:48],"beats":beats,"total_seconds":sum(b["seconds"] for b in beats)}

SCRIPT_SCHEMA_HINT = {
    "schema_version":"0.1","mode":"template-nonfiction-unverified","prompt":"...","title":"...",
    "beats":[{"id":"hook","role":"hook","on_screen":"<=42 chars","vo":"short","seconds":2.5},
             {"id":"p1","role":"point","on_screen":"<=48 chars","vo":"short","seconds":3.0},
             {"id":"p2","role":"point","on_screen":"<=48 chars","vo":"short","seconds":3.0},
             {"id":"p3","role":"point","on_screen":"<=48 chars","vo":"short","seconds":3.0},
             {"id":"cta","role":"cta","on_screen":"<=36 chars","vo":"short","seconds":2.5}],
    "total_seconds":14.0
}

def normalize_script(data: dict, prompt: str, max_seconds: float = 30.0) -> dict:
    if not isinstance(data, dict): raise ValueError("script must be object")
    beats = data.get("beats")
    if not isinstance(beats, list) or len(beats) != 5: raise ValueError("script.beats must have 5 items")
    want = [("hook","hook"),("p1","point"),("p2","point"),("p3","point"),("cta","cta")]
    out=[]
    for (want_id, want_role), b in zip(want, beats):
        if not isinstance(b, dict): raise ValueError("beat must be object")
        on_screen = str(b.get("on_screen") or b.get("text") or "").strip()
        vo = str(b.get("vo") or on_screen).strip()
        if not on_screen: raise ValueError(f"beat {want_id} missing on_screen")
        sec = float(b.get("seconds") or 3.0)
        sec = max(1.0, min(8.0, sec))
        out.append({"id":want_id,"role":want_role,"on_screen":on_screen[:48],"vo":vo[:180],"seconds":sec})
    total = sum(b["seconds"] for b in out)
    cap = min(max_seconds, 30.0)
    if total > cap:
        scale = cap/total
        for b in out: b["seconds"] = max(1.0, round(b["seconds"]*scale,2))
        total = sum(b["seconds"] for b in out)
    title = str(data.get("title") or out[0]["on_screen"])[:48]
    return {"schema_version":"0.1","mode":"template-nonfiction-unverified","prompt":prompt,"title":title,"beats":out,"total_seconds":round(total,2)}

def rendered_script(script: dict, shotlist: list | None = None, fps: int = 24) -> dict:
    """Return a copy with per-shot seconds matching actual rendered frame counts; source is unchanged."""
    fps = max(1, int(fps))
    rendered_beats = []
    shotlist = shotlist or []
    for index, beat in enumerate(script.get("beats", [])):
        original_seconds = float(beat.get("seconds", 1.0) or 1.0)
        original_frames = max(1, int(round(original_seconds * fps)))
        frames = original_frames
        if index < len(shotlist) and isinstance(shotlist[index], dict):
            frames = max(1, int(shotlist[index].get("frames", frames) or 1))
        rendered = dict(beat)
        rendered["seconds"] = frames / fps
        rendered["_rendered_frames"] = frames
        rendered_beats.append(rendered)
    total_frames = sum(beat["_rendered_frames"] for beat in rendered_beats)
    return {
        **script,
        "beats": rendered_beats,
        "total_seconds": total_frames / fps,
        "_rendered_total_frames": total_frames,
    }


def plan_script_llm(prompt: str, provider, max_seconds: float = 30.0) -> dict:
    request = {
        "task": "faceless_explainer_script",
        "constraints": {"max_seconds": min(max_seconds,30.0), "beats":5, "roles":["hook","point","point","point","cta"], "no_factual_claims_without_source": True},
        "output_schema": SCRIPT_SCHEMA_HINT,
        "prompt": prompt,
    }
    data = provider.generate(request)
    return normalize_script(data, prompt=prompt, max_seconds=max_seconds)

def wrap_on_screen(text: str, max_chars: int = 16, max_lines: int = 3) -> tuple[str, bool]:
    """Wrap reel copy into at most max_lines lines. Returns (text, truncated)."""
    words = text.split()
    lines=[]; cur=""; overflow=False
    def clip(value):
        return value[:max_chars-1].rstrip(" ,.;:")+"…"
    for w in words:
        if not cur:
            cur = w if len(w)<=max_chars else clip(w)
            overflow = overflow or cur.endswith("…")
        elif len(cur)+1+len(w)<=max_chars:
            cur += " "+w
        else:
            lines.append(cur)
            if len(lines)==max_lines:
                overflow=True; cur=""
                break
            cur = w if len(w)<=max_chars else clip(w)
            overflow = overflow or cur.endswith("…")
    if cur: lines.append(cur)
    if not lines: lines=[""]
    if overflow:
        lines[-1] = lines[-1].rstrip(" ,.;:…")[:max_chars-1].rstrip(" ,.;:")+"…"
    return "\n".join(lines), overflow

def fit_text_size(lines: str, target_width: float = 0.88, frame_width: float = 1.73, per_char: float = 0.48, low: float = 0.09, high: float = 0.30) -> float:
    """Estimate Blender text size so the longest line spans target_width of frame width.

    per_char is the measured glyph advance factor; 0.48 was set from
    studio.reel probe renders so 16-char lines land inside the horizontal
    safe area instead of overflowing it."""
    longest=max((len(l) for l in lines.split("\n")), default=1) or 1
    return max(low, min(high, (target_width*frame_width)/(longest*per_char)))

def _text_asset(asset_id, value, size=0.14, extrude=0.02, material="white"):
    return {"id":asset_id,"kind":"procedural","license":"original","parts":[
        {"id":"body","primitive":"text","material":material,
         "transform":{"location":[0,0,0],"rotation_deg":[90,0,0],"scale":[1,1,1]},
         "text":{"value":value,"size":size,"extrude":extrude,"align_x":"CENTER","align_y":"CENTER"}}
    ]}

def _box_asset(asset_id, material, width, depth, height):
    return {"id":asset_id,"kind":"procedural","license":"original","parts":[
        {"id":"body","primitive":"cube","material":material,"transform":{"location":[0,0,0],"scale":[width,depth,height]}}
    ]}

def _emissive(color, strength=1.0):
    return {"base_color":color,"metallic":0.0,"roughness":0.5,"surface":{"kind":"emissive","emission_strength":strength}}

def _hex_rgb(value, fallback):
    try:
        text=str(value).lstrip("#")
        if len(text)!=6: raise ValueError
        return [int(text[i:i+2],16)/255.0 for i in (0,2,4)]
    except Exception:
        return list(fallback)

def compile_reel(script: dict, profile_name="preview", shotlist=None, storyboard=None, style_pack=None) -> tuple[dict, dict, dict]:
    profile = PROFILES[profile_name]
    fps = profile["fps"]; res = profile["resolution"]
    rendered = rendered_script(script, shotlist=shotlist, fps=fps)
    beats = rendered["beats"]
    style = dict(style_pack or {})
    palette = list(style.get("palette") or [])
    p0=_hex_rgb(palette[0] if len(palette)>0 else "#0b1020",[0.030,0.036,0.058])
    p1=_hex_rgb(palette[1] if len(palette)>1 else "#1d4ed8",[0.18,0.72,1.0])
    p2=_hex_rgb(palette[2] if len(palette)>2 else "#22c55e",[0.35,1.0,0.72])
    p3=_hex_rgb(palette[3] if len(palette)>3 else "#f8fafc",[0.97,0.98,1.0])
    materials = [
        dict(id="bg", **_emissive(p0,0.6)),
        dict(id="panel", **_emissive([x*0.8 for x in p0],0.45)),
        dict(id="accent", **_emissive(p1,2.4)),
        dict(id="accent2", **_emissive(p2,2.4)),
        dict(id="white", **_emissive(p3,3.0)),
        dict(id="muted", **_emissive([x*0.85 for x in p3],1.6)),
        dict(id="track", **_emissive([x*0.5 for x in p0],0.8)),
    ]
    assets=[
        _box_asset("bg_plane","bg",1.9,0.02,3.4),
        _box_asset("panel_card","panel",1.52,0.02,1.02),
        _box_asset("accent_bar","accent",0.50,0.02,0.028),
        _box_asset("track","track",1.44,0.02,0.022),
        _box_asset("fill","accent2",1.44,0.02,0.022),
    ]
    storyboard_by_beat = {p.get("beat"): p for p in (storyboard or []) if p.get("beat")}
    for b in beats:
        mat = "accent" if b["role"]=="hook" else "accent2" if b["role"]=="cta" else "white"
        panel = storyboard_by_beat.get(b["id"], {})
        visual = str(panel.get("visual", "")).lower()
        if "diagram" in visual:
            mat = "accent2"
        elif "cinematic" in visual or "accent" in visual:
            mat = "accent"
        elif "text" in visual:
            mat = "white"
        wrapped, truncated = wrap_on_screen(b["on_screen"])
        if truncated:
            script.setdefault("_warnings",[]).append(f"{b['id']}: on_screen copy truncated to fit 3 lines")
        size = fit_text_size(wrapped)
        assets.append(_text_asset(f"txt_{b['id']}", wrapped, size=size, extrude=0.015, material=mat))
        assets.append(_text_asset(f"role_{b['id']}", b["role"].upper(), size=0.13, extrude=0.006, material="muted"))
    instances=[
        {"id":"bg","asset":"bg_plane","transform":{"location":[0,0.2,0],"rotation_deg":[90,0,0]}},
        {"id":"bar","asset":"accent_bar","transform":{"location":[0,-0.05,1.05]}},
        {"id":"panel","asset":"panel_card","transform":{"location":[0,-0.02,0.28]}},
        {"id":"track","asset":"track","transform":{"location":[0,-0.05,-0.85]}},
        {"id":"progress","asset":"fill","transform":{"location":[-0.72,-0.04,-0.85],"scale":[0.02,1,1]}},
    ]
    for b in beats:
        instances.append({"id":f"t_{b['id']}","asset":f"txt_{b['id']}","transform":{"location":[0,-0.09,3.2]}})
        instances.append({"id":f"r_{b['id']}","asset":f"role_{b['id']}","transform":{"location":[0,-0.09,3.4]}})
    shots=[]; frame_cursor=1
    total_frames=sum(b["_rendered_frames"] for b in beats)
    for index, b in enumerate(beats):
        frames=b["_rendered_frames"]
        pop=max(2,min(8,frames//3))
        anim=[]
        for ob in beats:
            show = ob["id"]==b["id"]
            z = 0.30 if show else 3.2
            zr = 0.94 if show else 3.4
            if show:
                keys=[{"frame":1,"location":[0,-0.09,z],"scale":[0.84,0.84,0.84]},
                      {"frame":pop,"location":[0,-0.09,z],"scale":[1.03,1.03,1.03]},
                      {"frame":min(pop+3,frames),"location":[0,-0.09,z],"scale":[1,1,1]},
                      {"frame":frames,"location":[0,-0.09,z],"scale":[1,1,1]}]
            else:
                keys=[{"frame":1,"location":[0,-0.09,z],"scale":[1,1,1]},{"frame":frames,"location":[0,-0.09,z],"scale":[1,1,1]}]
            anim.append({"instance":f"t_{ob['id']}","keys":keys})
            anim.append({"instance":f"r_{ob['id']}","keys":[{"frame":1,"location":[0,-0.09,zr]},{"frame":frames,"location":[0,-0.09,zr]}]})
        start_frac=(frame_cursor-1)/max(1,total_frames)
        end_frac=(frame_cursor-1+frames)/max(1,total_frames)
        anim.append({"instance":"progress","keys":[
            {"frame":1,"location":[-0.72+1.44*start_frac,-0.04,-0.85],"scale":[max(0.02,1.44*start_frac),1,1]},
            {"frame":frames,"location":[-0.72+1.44*end_frac,-0.04,-0.85],"scale":[max(0.02,1.44*end_frac),1,1]},
        ]})
        anim.append({"instance":"panel","keys":[{"frame":1,"location":[0,-0.02,0.28],"scale":[0.97,1,0.97]},{"frame":min(8,frames),"location":[0,-0.02,0.28],"scale":[1,1,1]},{"frame":frames,"location":[0,-0.02,0.28],"scale":[1,1,1]}]})
        camera_style=str(style.get("camera","")).lower()
        lens_mm=28 if "depth" in camera_style or "dolly" in camera_style else 35
        if "locked" in camera_style:
            push_amount=0.03
        elif "parallax" in camera_style or "drift" in camera_style:
            push_amount=0.18
        else:
            push_amount=0.13
        shots.append({"id":f"beat_{b['id']}","scene":"main","frames":frames,
            "camera":{"lens_mm":lens_mm,"keys":[{"frame":1,"location":[0,-3.05,0.0],"target":[0,0,0.2]},{"frame":frames,"location":[0,-3.05+push_amount,0.0],"target":[0,0,0.2]}]},
            "animation":anim})
        frame_cursor += frames
    production={"schema_version":2,"fps":fps,"resolution":res,"asset_catalog":"assets.json","render":{"samples":profile["samples"],"denoise":profile["denoise"]},
        "scenes":[{"id":"main","instances":instances,"world_strength":0.15,"lights":[
            {"id":"key","location":[0.8,-2.0,1.2],"target":[0,0,0.2],"power_w":25,"size_m":0.8,"color":[1,0.98,0.95]},
            {"id":"fill","location":[-1.0,-1.5,0.4],"target":[0,0,0],"power_w":8,"size_m":1.0,"color":[0.7,0.85,1.0]}
        ]}],"shots":shots}
    brief={"prompt":script["prompt"],"required_capabilities":["geometry.primitives","geometry.text","materials.principled","lighting.area","lighting.world_strength","camera.perspective","animation.transforms","render.cycles"],"storyboard":storyboard or [],"shotlist":shotlist or []}
    return brief, {"schema_version":2,"materials":materials,"assets":assets}, production

def write_srt(script: dict, path: Path, shotlist: list | None = None, fps: int = 24):
    """Write captions using actual rendered shot timing when `shotlist` overrides frames."""
    rendered = rendered_script(script, shotlist=shotlist, fps=fps)
    t=0.0; lines=[]
    def fmt(value):
        total_ms=int(round(float(value)*1000))
        h,rem=divmod(total_ms,3600000); m,rem=divmod(rem,60000); sec,ms=divmod(rem,1000)
        return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"
    for i,b in enumerate(rendered["beats"],1):
        start=t; end=t+float(b["seconds"]); t=end
        text=str(b.get("vo") or b.get("on_screen") or "").strip()
        lines += [str(i), f"{fmt(start)} --> {fmt(end)}", text, ""]
    path.write_text("\n".join(lines))

def burn_captions(master: Path, srt: Path, out: Path, ffmpeg="ffmpeg"):
    # Burn captions; if subtitle filter fails, keep master as-is.
    if not shutil.which(ffmpeg) and not Path(ffmpeg).exists(): return False
    cmd=[ffmpeg,"-v","error","-y","-i",str(master),"-vf",f"subtitles={srt}:fontsdir=/system/fonts:force_style='FontName=Droid Sans,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=1,Shadow=0,MarginV=30,Alignment=2'", "-map","0:v:0","-map","0:a:0?","-c:v","libx264","-pix_fmt","yuv420p","-c:a","copy","-movflags","+faststart",str(out)]
    r=subprocess.run(cmd,capture_output=True,text=True)
    return r.returncode==0 and out.exists() and out.stat().st_size>0

REELS_SAFE_AREA = {"x_min":0.05,"x_max":0.95,"y_min":0.20,"y_max":0.88,"min_height_fraction":0.025}

def probe_safe_area(render_dir: Path, production: dict, blender="blender", safe_area=None) -> dict:
    """Measure real projected text bounds per shot via Blender and check safe area."""
    safe = dict(REELS_SAFE_AREA); safe.update(safe_area or {})
    render_dir = Path(render_dir).resolve()
    probe_script = Path(__file__).with_name("reel_probe.py").resolve()
    shots = []
    violations = []
    for shot in production["shots"]:
        bid = shot["id"].removeprefix("beat_")
        folder = render_dir / shot["id"]
        blend = folder / "scene.blend"
        if not blend.is_file():
            shots.append({"shot":shot["id"],"probe":"missing-blend"})
            continue
        cfg_path = folder / "reel-probe.json"
        out_path = folder / "reel-probe-result.json"
        cfg_path.write_text(json.dumps({"frames":[1,shot["frames"]],"objects":[f"t_{bid}",f"r_{bid}"]}))
        subprocess.run(command(blender,["-b","--disable-autoexec",str(blend),"--python-exit-code","1","--python",str(probe_script),"--",str(cfg_path),str(out_path)],[probe_script.parent.parent, render_dir]),check=True)
        data = json.loads(out_path.read_text())
        entry = {"shot":shot["id"],"objects":{}}
        for name, ext in data["objects"].items():
            if ext.get("missing") or not ext.get("visible_frames"):
                entry["objects"][name] = {"visible":False}
                violations.append({"shot":shot["id"],"object":name,"issue":"not visible in any frame"})
                continue
            entry["objects"][name] = {k:ext[k] for k in ("x_min","x_max","y_min","y_max","height_fraction","width_fraction")}
            if ext["x_min"] < safe["x_min"] or ext["x_max"] > safe["x_max"]:
                violations.append({"shot":shot["id"],"object":name,"issue":"outside horizontal safe area","bounds":[round(ext["x_min"],3),round(ext["x_max"],3)]})
            if ext["y_min"] < safe["y_min"] or ext["y_max"] > safe["y_max"]:
                violations.append({"shot":shot["id"],"object":name,"issue":"outside vertical safe area","bounds":[round(ext["y_min"],3),round(ext["y_max"],3)]})
            if ext.get("height_fraction",0) < safe["min_height_fraction"]:
                violations.append({"shot":shot["id"],"object":name,"issue":"text small for mobile readability","height_fraction":ext["height_fraction"]})
        shots.append(entry)
    return {"method":"projected mesh bounds via Blender camera (measured)","safe_area":safe,"shots":shots,"violations":violations}


def qa_report(out: Path, script: dict, profile: str, safe_area: dict | None = None, transcription_command: str | None = None, fps: int = 24, release: dict | None = None) -> dict:
    run_path=out/"render"/"run.json"
    run=json.loads(run_path.read_text()) if run_path.exists() else {}
    master=out/"production.mp4"
    ffprobe=shutil.which("ffprobe")
    probe={}
    if ffprobe and master.exists():
        try:
            probe=json.loads(subprocess.check_output([ffprobe,"-v","error","-show_entries","stream=codec_name,width,height,nb_frames,r_frame_rate,duration","-of","json",str(master)],text=True))
        except Exception as e: probe={"error":str(e)}
    manifest_path=out/"audio"/"manifest.json"
    audio_manifest=json.loads(manifest_path.read_text()) if manifest_path.is_file() else None
    audio_present=bool(audio_manifest and (out/"audio"/"mix.wav").is_file())
    # basic text-fit heuristic (not a render measurement)
    text_warnings=list(script.get("_warnings",[]))
    for b in script.get("beats",[]):
        t=b.get("on_screen","")
        if len(t) > 42: text_warnings.append(f"{b['id']}: on_screen long ({len(t)} chars) may overflow")
        if len(t.split()) > 8: text_warnings.append(f"{b['id']}: many words ({len(t.split())}) for reel text")
    render_ok=run.get("status")=="ready_for_review"
    qa={
        "status":"ok" if render_ok and audio_present else "failed",
        "visual_approval":"pending",
        "profile":profile,
        "planner": script.get("_planner","heuristic"),
        "duration_seconds":script["total_seconds"],
        "shots":len(run.get("shots",[])),
        "has_captions":(out/"captions.srt").exists(),
        "has_master":master.exists(),
        "has_captioned_master":(out/"production.captioned.mp4").exists(),
        "audio":"present" if audio_present else "missing",
        "audio_gate":"pass" if audio_present else "fail",
        "audio_manifest":audio_manifest,
        "text_warnings": text_warnings,
        "safe_area": safe_area or {"status":"not measured"},
        "audio_sync": {},  # populated below after FFprobe/caption checks; retained separately from presence QA.
        "ffprobe":probe,
        "ready_to_publish": False,
        "notes":["Audio gate requires a mixed voiceover, TTS or music track.","Visual review required.","Nonfiction claims are unverified by default.","Text length check is a heuristic; safe_area is measured from native scene geometry."]
    }
    if release is not None:
        release_report = release_manifest.evaluate_release(release)
        qa["release"] = release_report
        qa["release_gate"] = release_report["release_gate"]
        qa["release_blockers"] = [item["message"] for item in release_report["blockers"]]
        qa["ready_to_publish"] = bool(release_report["release_gate"] == "pass" and render_ok and audio_present)
    rendered_duration = float(script.get("total_seconds", 0.0) or 0.0)
    qa["audio_sync"] = audio_sync_report(
        out, script, rendered_duration=rendered_duration, fps=fps,
        transcription_command=transcription_command or os.getenv("REELER_TRANSCRIPTION_COMMAND"),
    )
    qa["audio_sync_gate"] = qa["audio_sync"]["audio_sync_gate"]
    qa["audio_timing_sync_gate"] = qa["audio_sync"]["timing_sync_gate"]
    qa["audio_content_sync_gate"] = qa["audio_sync"]["content_sync_gate"]
    (out/"qa_report.json").write_text(json.dumps(qa,indent=2))
    return qa

def build_reel(prompt: str, out: Path, profile="preview", blender="blender", device="CPU", ffmpeg_bin="ffmpeg", max_seconds: float = 30.0, provider_kind=None, model=None, base_url=None, probe=True, voiceover=None, music=None, tts_provider=None, tts_model=None, tts_base_url=None, tts_voice=None, tts_command=None, music_gain: float = 0.12, script=None, shotlist=None, storyboard=None, style_pack=None, transcription_command=None, voice_license="pending", voice_consent="pending", music_license="pending", music_consent="pending", ai_disclosure=None, disclosure_text="", reviewer="", approve_rights=False, approve_voice_consent=False, approve_music=False, third_party=None, fonts=None):
    out=Path(out)
    if out.exists(): raise FileExistsError(f"Output exists: {out}")
    project=out/"project"; project.mkdir(parents=True)
    planner="heuristic"
    if script is None:
        if provider_kind and model:
            try:
                provider=create_provider(provider_kind, model, base_url=base_url)
                script=plan_script_llm(prompt, provider, max_seconds=max_seconds)
                planner=f"{provider_kind}:{model}"
            except Exception:
                script=plan_script(prompt, max_seconds=max_seconds)
                planner="heuristic-fallback"
        else:
            script=plan_script(prompt, max_seconds=max_seconds)
    else:
        planner=script.get("_planner","heuristic")
    brief, assets, production = compile_reel(script, profile, shotlist=shotlist, storyboard=storyboard, style_pack=style_pack)
    (project/"brief.json").write_text(json.dumps(brief,indent=2))
    (project/"assets.json").write_text(json.dumps(assets,indent=2))
    (project/"production.json").write_text(json.dumps(production,indent=2))
    script["_planner"]=planner
    (project/"script.json").write_text(json.dumps(script,indent=2))
    rendered=rendered_script(script,shotlist=shotlist,fps=production["fps"])
    rendered["_warnings"]=list(script.get("_warnings",[]))
    render_dir=out/"render"
    execute(project, render_dir, blender=blender, device=device, ffmpeg=ffmpeg_bin)
    safe_area=None
    if probe:
        try:
            safe_area=probe_safe_area(render_dir, production, blender=blender)
        except Exception as exc:
            safe_area={"status":"probe failed","error":str(exc)}
    else:
        safe_area={"status":"skipped"}
    # assemble directly with ffmpeg (no copy)
    ffmpeg = ffmpeg_bin or shutil.which("ffmpeg") or "ffmpeg"
    clips = [render_dir/shot["id"]/"%06d.png" for shot in production["shots"]]
    # concat by rendering list
    list_path=out/"concat.txt"
    parts=[]
    for shot in production["shots"]:
        # make per-shot temp from frames
        part=out/f"{shot['id']}.mp4"
        subprocess.run([ffmpeg,"-v","error","-y","-framerate",str(production['fps']),"-i",str(render_dir/shot['id']/"%06d.png"),"-frames:v",str(shot['frames']),"-vf","pad=ceil(iw/2)*2:ceil(ih/2)*2","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(part)],check=True)
        parts.append(part)
    with list_path.open("w") as f:
        for p in parts: f.write(f"file '{p.name}'\n")
    master=out/"production.mp4"
    subprocess.run([ffmpeg,"-v","error","-y","-f","concat","-safe","0","-i",str(list_path),"-c","copy","-movflags","+faststart",str(master)],check=True)
    for p in parts: p.unlink(missing_ok=True)
    list_path.unlink(missing_ok=True)
    audio_manifest=audio_tools.build_audio(
        rendered, out/"audio", ffmpeg=ffmpeg, voiceover=voiceover, music=music,
        tts_provider=tts_provider, tts_model=tts_model, tts_base_url=tts_base_url,
        tts_voice=tts_voice, tts_command=tts_command, music_gain=music_gain)
    if audio_manifest:
        (out/"audio"/"manifest.json").write_text(json.dumps(audio_manifest,indent=2))
        muxed=out/"production.audio.mp4"
        audio_tools.mux(master, audio_manifest["mix"], muxed, ffmpeg=ffmpeg)
        muxed.replace(master)
    write_srt(rendered, out/"captions.srt")
    burn_captions(master, out/"captions.srt", out/"production.captioned.mp4", ffmpeg=ffmpeg)
    audio_entries=[]
    for index, source in enumerate((audio_manifest or {}).get("sources", [])):
        kind=str(source.get("kind", "audio"))
        is_voice = kind in ("voiceover", "tts")
        audio_entries.append({
            "id": f"{kind}-{index+1}",
            "kind": kind,
            "license": voice_license if is_voice else music_license,
            "consent": voice_consent if is_voice else music_consent,
            "source": Path(source.get("path", "")).name,
        })
    release = release_manifest.new_release(
        prompt,
        assets=[{"id": a.get("id"), "kind": a.get("kind"), "license": a.get("license", "pending"),
                 "source": "procedural scene definition"} for a in assets.get("assets", [])],
        audio=audio_entries,
        fonts=fonts or ([{"name": "Droid Sans", "license": "unknown",
                          "source": "/system/fonts/DroidSans.ttf"}] if (out/"production.captioned.mp4").exists() else []),
        third_party=third_party or [],
        ai_disclosure=ai_disclosure,
        disclosure_text=disclosure_text,
        reviewer=reviewer,
        rights_approval="approved" if approve_rights else "pending",
        voice_consent_approval="approved" if approve_voice_consent else "pending",
        music_approval="approved" if approve_music else "pending",
        notes=["Generated by Reeler; rights and consent are user-declared."],
    )
    release_manifest.record_outputs(
        release,
        [path for path in (master, out/"production.captioned.mp4", out/"captions.srt") if Path(path).exists()],
        root=out,
    )
    release_manifest.write_release(out/"release.json", release)
    qa=qa_report(out, rendered, profile, safe_area=safe_area, transcription_command=transcription_command, fps=production["fps"], release=release)
    return {"out":str(out), "script":script, "qa":qa, "master":str(master)}

def main():
    import argparse
    ap=argparse.ArgumentParser(prog="studio.reel")
    sub=ap.add_subparsers(dest="cmd", required=True)
    b=sub.add_parser("build", help="Build a finished reel from a prompt")
    b.add_argument("--prompt", required=True)
    b.add_argument("--output", required=True)
    b.add_argument("--profile", choices=sorted(PROFILES), default="preview")
    b.add_argument("--blender", default="blender")
    b.add_argument("--device", default="CPU")
    b.add_argument("--ffmpeg", default="ffmpeg")
    b.add_argument("--max-seconds", type=float, default=30.0)
    b.add_argument("--provider", default=None, help="Optional LLM provider (ollama|openai-compatible) for script planning")
    b.add_argument("--model", default=None, help="Model name when --provider is set")
    b.add_argument("--base-url", default=None, help="Provider base URL")
    b.add_argument("--no-probe", action="store_true", help="Skip safe-area measurement")
    b.add_argument("--voiceover", default=None, help="Recorded voiceover WAV/MP3/M4A/FLAC/OGG")
    b.add_argument("--music", default=None, help="Licensed background music file")
    b.add_argument("--music-gain", type=float, default=0.12, help="Background music volume multiplier")
    b.add_argument("--tts-provider", default=None, help="Optional TTS provider (openai-compatible|command)")
    b.add_argument("--tts-model", default=None, help="TTS model name when --tts-provider is set")
    b.add_argument("--tts-base-url", default=None, help="TTS provider base URL")
    b.add_argument("--tts-voice", default=None, help="TTS voice name")
    b.add_argument("--tts-command", default=None, help="Command TTS template with {text} and {output}")
    b.add_argument("--transcription-command", default=None, help="Trusted transcription argv template with {input} and {output}; checks lexical content sync")
    b.add_argument("--voice-license", default="pending", help="voiceover/TTS license (original|licensed|public-domain|cc0|generated-provider-terms|not-required)")
    b.add_argument("--voice-consent", default="pending", help="speaker/voice consent (script-provided|approved|not-required)")
    b.add_argument("--music-license", default="pending", help="music license (original|licensed|public-domain|cc0|not-required)")
    b.add_argument("--music-consent", default="pending", help="music consent (approved|not-required)")
    b.add_argument("--ai-disclosure", choices=["true", "false", "unset"], default="unset", help="Declare AI-generated or AI-assisted content")
    b.add_argument("--disclosure-text", default="", help="Disclosure wording when --ai-disclosure true")
    b.add_argument("--reviewer", default="", help="Human reviewer name approving rights")
    b.add_argument("--approve-rights", action="store_true", help="Record explicit human rights approval")
    b.add_argument("--approve-voice-consent", action="store_true", help="Record explicit voice consent approval")
    b.add_argument("--approve-music", action="store_true", help="Record explicit music rights approval")
    b.add_argument("--third-party-json", type=Path, default=None, help="JSON list of third-party assets with name/license/source")
    args=ap.parse_args()
    if args.cmd=="build":
        third_party=json.loads(args.third_party_json.read_text()) if args.third_party_json else []
        result=build_reel(args.prompt, Path(args.output), profile=args.profile, blender=args.blender, device=args.device, ffmpeg_bin=args.ffmpeg, max_seconds=args.max_seconds, provider_kind=args.provider, model=args.model, base_url=args.base_url, probe=not args.no_probe, voiceover=args.voiceover, music=args.music, tts_provider=args.tts_provider, tts_model=args.tts_model, tts_base_url=args.tts_base_url, tts_voice=args.tts_voice, tts_command=args.tts_command, music_gain=args.music_gain,transcription_command=args.transcription_command, voice_license=args.voice_license, voice_consent=args.voice_consent, music_license=args.music_license, music_consent=args.music_consent, ai_disclosure=None if args.ai_disclosure=="unset" else args.ai_disclosure=="true", disclosure_text=args.disclosure_text, reviewer=args.reviewer, approve_rights=args.approve_rights, approve_voice_consent=args.approve_voice_consent, approve_music=args.approve_music, third_party=third_party)
        print(json.dumps(result["qa"], indent=2))

if __name__=="__main__":
    main()

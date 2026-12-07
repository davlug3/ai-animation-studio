"""Project-local, secret-free provider registry shared by CLI, web and agents."""
from __future__ import annotations
import json
from pathlib import Path

STAGES = ["classification","research","script","storyboard","shotlist","audio","mockups","production","render","review","revision","tts","video","improve"]
PROVIDERS = ["command","ollama","openai-compatible","chatgpt","claude","google-flow","runway","manual"]
DEFAULT_REGISTRY = {stage: {"provider": "manual", "model": "", "base_url": "", "voice": ""} for stage in STAGES}


def registry_path(project_path: Path, user: bool = False) -> Path:
    project_path=Path(project_path)
    if user:
        return Path.home()/".reeler"/"providers.json"
    root=project_path if project_path.is_dir() else project_path.parent
    return root/"context"/"providers.json"


def sanitize(registry: dict) -> dict:
    clean=json.loads(json.dumps(registry))
    for section in clean.values():
        if isinstance(section,dict):
            for key in list(section):
                if any(word in key.lower() for word in ("key","secret","token","password")):
                    section.pop(key)
    return clean


def load_provider_registry(project_path: Path, user: bool = False) -> dict:
    path=registry_path(project_path,user)
    data=json.loads(path.read_text()) if path.is_file() else {}
    merged={stage: dict(DEFAULT_REGISTRY[stage]) for stage in STAGES}
    for key,value in data.items():
        if key in merged and isinstance(value,dict):
            merged[key].update(value)
    return sanitize(merged)


def save_provider_registry(project_path: Path, registry: dict, user: bool = False) -> Path:
    path=registry_path(project_path,user);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(sanitize(registry),indent=2)+"\n")
    return path


def provider_for_stage(project_path: Path, stage: str):
    """Build an optional provider adapter from the project registry."""
    registry=load_provider_registry(Path(project_path))
    config=registry.get(stage,{})
    kind=config.get("provider","manual")
    if kind in ("","manual","none"): return None
    model=config.get("model","")
    if kind=="command":
        command=config.get("command") or config.get("provider_args")
        if isinstance(command,str):
            import shlex;command=shlex.split(command)
        if not command:return None
        from .planner import CommandProvider
        return CommandProvider(list(command))
    if kind=="google-flow" or kind=="runway":return None
    if not model:return None
    from .providers import create_provider
    return create_provider(kind,model,config.get("base_url") or None)


def test_provider(kind: str, model: str = "", base_url: str = "") -> dict:
    if kind in ("manual","command","google-flow","runway"):
        return {"ok": kind=="manual" or bool(model or kind!="command"), "provider": kind, "note": "local/manual adapter; no external API test performed"}
    try:
        from .providers import create_provider
        if not model:
            return {"ok": False, "provider": kind, "error": "model required"}
        create_provider(kind,model,base_url or None,timeout=5)
        return {"ok": True, "provider": kind, "note": "provider object created; no live call performed"}
    except Exception as exc:
        return {"ok": False, "provider": kind, "error": str(exc)}
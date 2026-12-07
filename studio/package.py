"""Atomic portable Reeler project packages with checksums and provenance."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

from . import release as release_manifest

SECRET_KEYS = {
    "api_key",
    "api_secret",
    "token",
    "access_token",
    "refresh_token",
    "password",
    "secret",
    "key",
    "authorization",
    "credentials",
}
SECRET_NAME_RE = re.compile(r"(?:api[_-]?key|api[_-]?secret|token|password|secret|authorization|credential)", re.I)
SECRET_ASSIGNMENT_RE = re.compile(
    r'["\']?(api[_-]?key|api[_-]?secret|token|password|authorization|credentials?)["\']?\s*[:=]\s*\S+',
    re.I,
)
WINDOWS_ABSOLUTE_RE = re.compile(r"(?<!\w)[A-Za-z]:[\\/]")
ABSOLUTE_MACHINE_RE = re.compile(r"(?<![:\w/])/(?:home|Users|root|tmp|var|private|mnt|etc|opt|usr|app|srv|workspace)/")


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _replace_absolute_path(text: str, old: str, new: str) -> str:
    if not old:
        return text
    old = old.rstrip("/\\")
    text = text.replace(old + os.sep, new + os.sep)
    text = text.replace(old + "/", new + "/")
    text = text.replace(old + "\\", new + "\\")
    text = text.replace(old, new)
    return text


def sanitize(value, home: str = "", cwd: str = "", extra_paths: list[str] | tuple[str, ...] = ()):
    """Recursively remove secret-like keys and rewrite known machine paths."""
    if isinstance(value, dict):
        return {
            k: sanitize(v, home, cwd, extra_paths)
            for k, v in value.items()
            if str(k).lower() not in SECRET_KEYS and not SECRET_NAME_RE.search(str(k))
        }
    if isinstance(value, list):
        return [sanitize(v, home, cwd, extra_paths) for v in value]
    if isinstance(value, str):
        text = value
        replacements = [(str(p), ".") for p in extra_paths] + [(cwd, "."), (home, "~")]
        # Rewrite the most specific paths first.
        for old, new in sorted(replacements, key=lambda item: len(item[0] or ""), reverse=True):
            text = _replace_absolute_path(text, old, new)
        return text
    return value


def _sanitize_json_tree(dest: Path, root: Path, home: str, cwd: str) -> None:
    extra_paths = [str(root)]
    for path in sorted(dest.rglob("*.json")):
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        clean = sanitize(data, home, cwd, extra_paths)
        path.write_text(json.dumps(clean, indent=2, ensure_ascii=False) + "\n")
    for path in sorted(dest.rglob("*.jsonl")):
        try:
            lines = path.read_text().splitlines()
        except OSError:
            continue
        output = []
        for line in lines:
            if not line.strip():
                continue
            try:
                output.append(json.dumps(sanitize(json.loads(line), home, cwd, extra_paths), ensure_ascii=False))
            except ValueError:
                output.append(sanitize(line, home, cwd, extra_paths))
        path.write_text("\n".join(output) + ("\n" if output else ""))
    for pattern in ("*.md", "*.txt", "*.srt", "*.csv"):
        for path in sorted(dest.rglob(pattern)):
            try:
                text = path.read_text()
            except OSError:
                continue
            path.write_text(sanitize(text, home, cwd, extra_paths))


def _iter_json(value):
    if isinstance(value, dict):
        for key, child in value.items():
            yield str(key), child
            yield from _iter_json(child)
    elif isinstance(value, list):
        for child in value:
            yield from _iter_json(child)


def _contains_secret_or_machine_path(value, home: str, cwd: str) -> str | None:
    for key, child in _iter_json(value):
        if key.lower() in SECRET_KEYS or SECRET_NAME_RE.search(key):
            return "secret-like key: " + key
    # `_iter_json` yields mapping keys; scan all strings separately.
    def scan(node):
        if isinstance(node, dict):
            for child in node.values():
                found = scan(child)
                if found: return found
        elif isinstance(node, list):
            for child in node:
                found = scan(child)
                if found: return found
        elif isinstance(node, str):
            text = node
            if any(token and token in text for token in (home, cwd)):
                return "absolute machine path"
            if "file://" in text: return "local file URL"
            if WINDOWS_ABSOLUTE_RE.search(text) or ABSOLUTE_MACHINE_RE.search(text):
                return "absolute machine path"
            if re.search(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+", text):
                return "credential value"
            if re.search(r"(?i)(?:api[_-]?key|api[_-]?secret|token|password)=", text):
                return "credential value"
            if SECRET_ASSIGNMENT_RE.search(text):
                return "credential value"
            if re.search(r"\b(?:sk|rw)_[A-Za-z0-9_-]{12,}\b|\bsk-[A-Za-z0-9_-]{12,}\b|\bAIza[A-Za-z0-9_-]{20,}\b", text):
                return "credential value"
        return None
    return scan(value)


def package_project(project_path: Path, dest: Path, require_release: bool = False) -> Path:
    """Create a fresh portable bundle; never overwrite an existing output."""
    project_path = Path(project_path).resolve()
    dest = Path(dest).absolute()
    if dest.exists():
        raise FileExistsError(f"Output exists: {dest}")
    if not project_path.is_file():
        raise ValueError("Project JSON does not exist")
    root = project_path.parent
    project = json.loads(project_path.read_text())
    home = str(Path.home())
    cwd = str(Path.cwd())
    portable = sanitize(project, home, cwd, [str(root)])

    dest.parent.mkdir(parents=True, exist_ok=True)
    temporary = dest.parent / (dest.name + ".tmp-" + uuid.uuid4().hex)
    temporary.mkdir()
    try:
        (temporary / "project.json").write_text(json.dumps(portable, indent=2, ensure_ascii=False) + "\n")

        for name in ("context", "audio", "review", "mockups"):
            source = root / name
            if source.is_dir():
                shutil.copytree(
                    source,
                    temporary / name,
                    ignore=shutil.ignore_patterns("providers.json", "*.tmp", "__pycache__", "*.source.svg"),
                )

        render = root / "render"
        if render.is_dir():
            for blend in sorted(render.glob("*/scene.blend")):
                relative = blend.relative_to(root)
                target = temporary / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(blend, target)

        for name in (
            "production.mp4",
            "production.captioned.mp4",
            "captions.srt",
            "qa_report.json",
            "audio_manifest.json",
            "release.json",
        ):
            source = root / name
            if source.is_file():
                shutil.copyfile(source, temporary / name)

        repo_root = Path(__file__).resolve().parents[1]
        licenses = temporary / "licenses"
        licenses.mkdir(exist_ok=True)
        license_file = repo_root / "LICENSE"
        if license_file.is_file():
            shutil.copyfile(license_file, licenses / "reeler-license.txt")
        rights = project.get("rights", {}) if isinstance(project, dict) else {}
        third_party = rights.get("third_party", []) if isinstance(rights, dict) else []
        licensed_assets = list(third_party)
        release_path = root / "release.json"
        if release_path.is_file():
            try:
                release_data = json.loads(release_path.read_text())
            except ValueError:
                release_data = {}
            licensed_assets.extend(release_data.get("third_party") or [])
            licensed_assets.extend(release_data.get("assets") or [])
        (licenses / "assets.json").write_text(json.dumps(sanitize(licensed_assets, home, cwd, [str(root)]), indent=2) + "\n")

        _sanitize_json_tree(temporary, root, home, cwd)

        reproduction = """# Reeler portable reproduction

Run commands from this package directory. Never overwrite approved outputs.

## Verify integrity and exclusions

```sh
python3 -m pip install .
python3 -m studio.pipeline verify-package --bundle .
```

## Inspect recorded QA and research gates

```sh
python3 -m studio.pipeline critique --project project.json
```

This checks recorded QA; it is not a new render or visual approval.

## Rebuild into a fresh output directory

Choose a directory that does not already exist.

```sh
python3 -m studio.pipeline stage --project project.json --stage render --output reproduction-render --profile draft
```

Generated Reeler scenes are procedural. If a project references external assets,
restore those licensed dependencies at their documented project-relative paths.
Original source projects, provider caches, render frame caches and credentials are
intentionally excluded.

## Retained outputs

- `render/` — editable Blender scenes, one per shot; open `scene.blend` in Blender.
- `audio/` — retained audio stems, when present.
- `mockups/` — SVG baselines and any AI-enhanced PNG mockups, when present.
- `review/` — review pages and evidence, when present.
- `production.mp4`, `production.captioned.mp4`, `captions.srt`, `qa_report.json`.
- `project.json`, `context/`, `licenses/`, `manifest.json`.
- `production.captioned.mp4` requires checking actual AV sync and visuals; checksums alone are not visual or factual approval.
""".strip() + "\n"
        (temporary / "REPRODUCTION.md").write_text(reproduction)

        files = []
        for path in sorted(temporary.rglob("*")):
            if path.is_file() and path.name != "manifest.json":
                files.append({
                    "path": path.relative_to(temporary).as_posix(),
                    "sha256": sha256(path),
                })
        manifest = {
            "schema_version": 1,
            "source": "reeler",
            "project": project.get("schema_version", "1.0") if isinstance(project, dict) else "1.0",
            "runtime": {
                "python": sys.version,
                "blender": _version(["blender", "--version"]),
                "ffmpeg": _version(["ffmpeg", "-version"]),
            },
            "reproduction": "REPRODUCTION.md",
            "files": files,
        }
        (temporary / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")

        # Verify checksums, exclusions and JSON safety before exposing output.
        verify_package(temporary, require_release=require_release)
        if dest.exists():
            raise FileExistsError(f"Output exists: {dest}")
        temporary.replace(dest)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    return dest


def _version(argv: list[str]) -> str:
    try:
        output = subprocess.check_output(argv, text=True, timeout=10, stderr=subprocess.DEVNULL)
        return output.splitlines()[0] if output.splitlines() else ""
    except Exception:
        return ""


def verify_package(bundle: Path, require_release: bool = False) -> dict:
    """Verify checksums, safe paths, and obvious credential/machine-path leaks."""
    bundle = Path(bundle).resolve()
    manifest = json.loads((bundle / "manifest.json").read_text())
    checked = 0
    listed = set()
    home = str(Path.home())
    cwd = str(Path.cwd())
    for item in manifest.get("files", []):
        relative = item.get("path", "")
        if not isinstance(relative, str) or not relative or relative.startswith(("/", "\\")) or ".." in Path(relative).parts:
            raise ValueError("Unsafe package path: " + str(relative))
        if relative in listed:
            raise ValueError("Duplicate package checksum: " + relative)
        listed.add(relative)
        path = (bundle / relative).resolve()
        if not path.is_relative_to(bundle):
            raise ValueError("Package path escapes bundle: " + relative)
        if not path.is_file():
            raise ValueError("Missing file: " + relative)
        if sha256(path) != item.get("sha256"):
            raise ValueError("Checksum mismatch: " + relative)
        checked += 1

    release_state = {"release_gate": "missing", "blockers": [
        {"code": "missing", "message": "No release.json manifest in package"}]}
    release_file = bundle / "release.json"
    if release_file.is_file():
        try:
            release_data = json.loads(release_file.read_text())
        except ValueError as exc:
            release_data = None
            release_state = {"release_gate": "fail", "blockers": [
                {"code": "invalid", "message": f"Invalid release.json: {exc}"}]}
        if release_data is not None:
            release_state = release_manifest.evaluate_release(release_data)
            for entry in release_data.get("outputs") or []:
                relative = entry.get("path")
                digest = entry.get("sha256")
                if not isinstance(relative, str) or not digest:
                    continue
                output = bundle / relative
                if output.is_file() and release_manifest.sha256(output) != digest:
                    raise ValueError("Release output checksum mismatch: " + relative)
    if require_release and release_state.get("release_gate") != "pass":
        messages = "; ".join(item.get("message", "?") for item in release_state.get("blockers", []))
        raise ValueError("Package release gate failed: " + (messages or "no reason recorded"))

    for path in sorted(bundle.rglob("*.json")):
        data = json.loads(path.read_text(errors="replace"))
        problem = _contains_secret_or_machine_path(data, home, cwd)
        if problem: raise ValueError(f"Package contains {problem}: {path.relative_to(bundle)}")
    for path in sorted(bundle.rglob("*.jsonl")):
        for line in path.read_text(errors="replace").splitlines():
            if not line.strip(): continue
            try: data = json.loads(line)
            except ValueError: data = line
            problem = _contains_secret_or_machine_path(data, home, cwd)
            if problem: raise ValueError(f"Package contains {problem}: {path.relative_to(bundle)}")
    for pattern in ("*.md", "*.txt", "*.srt", "*.csv"):
        for path in sorted(bundle.rglob(pattern)):
            data = path.read_text(errors="replace")
            problem = _contains_secret_or_machine_path(data, home, cwd)
            if problem: raise ValueError(f"Package contains {problem}: {path.relative_to(bundle)}")
    return {"ok": True, "checked": checked,
            "release_gate": release_state.get("release_gate", "missing"),
            "release_blockers": [item.get("message") for item in release_state.get("blockers", [])]}

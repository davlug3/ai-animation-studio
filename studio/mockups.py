"""Per-shot visual mockups for storyboard panels."""
from __future__ import annotations
import html
import json
import shlex
import subprocess
from pathlib import Path

PALETTES = {
    "clean-explainer": ["#0b1020", "#1d4ed8", "#22c55e", "#f8fafc"],
    "editorial": ["#111111", "#f5f0e6", "#d97706", "#1f2937"],
    "cinematic": ["#05070d", "#0f766e", "#f59e0b", "#e5e7eb"],
}


def create_ai_mockups(project: dict, dest: Path, command: str | list | None = None) -> list:
    """Create AI-enhanced per-shot mockups through a trusted CLI adapter.

    `command` is an argv template, not shell. Placeholders: `{input}`,
    `{output}`, `{prompt}`, `{text}`. The original SVG draft is retained.
    Without a command this renders baseline SVG mockups only.
    """
    outputs = create_mockups(project, dest)
    dest = Path(dest)
    if not command:
        return outputs
    beats = {
        beat.get("id", f"shot{i}"): beat
        for i, beat in enumerate(project.get("script", {}).get("beats", []), 1)
    }
    storyboard = {panel.get("beat"): panel for panel in project.get("storyboard", []) if panel.get("beat")}
    total = len(outputs)
    for index, output in enumerate(outputs, 1):
        source = Path(output["path"])
        backup = source.with_suffix(".source.svg")
        if source.suffix == ".svg" and not backup.exists():
            backup.write_bytes(source.read_bytes())
        target = source.with_name(source.stem + "-ai.png")
        if target.exists():
            raise FileExistsError(f"AI mockup output exists: {target}")
        beat_id = output.get("beat", "")
        beat = beats.get(beat_id, {})
        panel = storyboard.get(beat_id, {})
        prompt = "\n".join([
            f"Create an AI-enhanced storyboard mockup for shot {index} of {total}; stable shot id: {beat_id}.",
            "Preserve the existing composition, layout, framing, title hierarchy and recognizable elements from the input storyboard; do not add unrelated scenes.",
            "Match the requested visual direction while retaining readable on-screen text.",
            "Role: " + str(beat.get("role", output.get("role", "shot"))),
            "On-screen title: " + str(beat.get("on_screen", output.get("title", ""))),
            "Storyboard visual: " + str(panel.get("visual", output.get("visual", ""))),
            "Camera: " + str(panel.get("camera", output.get("camera", ""))),
            "Transition: " + str(panel.get("transition", "")),
        ])
        replacements = {"input": str(source), "output": str(target), "prompt": prompt, "text": prompt}
        tokens = shlex.split(command) if isinstance(command, str) else [str(part) for part in command]
        argv = []
        for token in tokens:
            value = token
            for key, replacement in replacements.items():
                value = value.replace("{" + key + "}", replacement)
            argv.append(value)
        if not argv:
            raise ValueError("AI mockup command required")
        subprocess.run(argv, check=True, timeout=180)
        if not target.is_file() or not target.stat().st_size:
            raise ValueError("AI mockup command did not produce output")
        output.update({
            "ai_path": str(target),
            "ai_enhanced": True,
            "provider": "command",
            "provider_command": "command",
            "ai_prompt": prompt,
            "source_path": str(backup if backup.is_file() else source),
            "source_format": "svg",
            "ai_format": "png",
            "shot_index": index,
            "shot_total": total,
            "visual_approval": "pending",
        })
    (dest / "mockups.json").write_text(json.dumps(outputs, indent=2) + "\n")
    return outputs


def _lines(text: str, max_chars: int = 18, max_lines: int = 3) -> list:
    words = str(text).split(); lines=[]; cur=""
    for word in words:
        if len(cur)+1+len(word) > max_chars and cur:
            lines.append(cur); cur=word
            if len(lines)==max_lines: break
        else:
            cur=(cur+" "+word).strip()
    if cur and len(lines)<max_lines: lines.append(cur)
    return lines or [""]


def create_mockups(project: dict, dest: Path) -> list:
    dest = Path(dest); dest.mkdir(parents=True, exist_ok=True)
    palette = PALETTES.get(project.get("style_pack","clean-explainer"), PALETTES["clean-explainer"])
    bg, accent, accent2, fg = palette
    beats = project.get("script",{}).get("beats",[])
    storyboard = {p.get("beat"): p for p in project.get("storyboard",[]) if p.get("beat")}
    outputs=[]
    for i, beat in enumerate(beats,1):
        bid=beat.get("id",f"shot{i}")
        panel=storyboard.get(bid,{})
        title_lines=_lines(beat.get("on_screen",""),18,3)
        visual=html.escape(str(panel.get("visual","")))
        title_html="".join(f'<tspan x="540" dy="{0 if n==0 else 58}">{html.escape(line)}</tspan>' for n,line in enumerate(title_lines))
        svg=f"""<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920">
<rect width="1080" height="1920" fill="{bg}"/>
<rect x="72" y="300" width="936" height="1080" rx="32" fill="{bg}" stroke="{accent}" stroke-width="4"/>
<rect x="72" y="300" width="936" height="18" fill="{accent if i%2 else accent2}"/>
<text x="72" y="180" fill="{fg}" font-family="sans-serif" font-size="44" font-weight="700">{i:02d} · {html.escape(bid)}</text>
<text x="540" y="690" text-anchor="middle" fill="{fg}" font-family="sans-serif" font-size="68" font-weight="800">{title_html}</text>
<text x="108" y="1450" fill="{fg}" font-family="sans-serif" font-size="34" opacity=".75">{visual}</text>
<text x="108" y="1750" fill="{accent}" font-family="sans-serif" font-size="32">{html.escape(beat.get('role','shot').upper())}</text>
</svg>"""
        path=dest/f"shot-{i:02d}-{bid}.svg";path.write_text(svg)
        outputs.append({"id":f"shot-{bid}","beat":bid,"path":str(path),"format":"svg","status":"draft-mockup"})
    (dest/"mockups.json").write_text(json.dumps(outputs,indent=2)+"\n")
    return outputs
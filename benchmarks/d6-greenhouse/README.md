# D6 greenhouse — second-brief proof

Original agent-authored response for a second, unrelated brief. All assets are
procedural and marked `original`; there are no external textures, models or
video clips.

- Prompt: a small greenhouse at dawn, a robot arm tending seedling trays, three
  quiet shots (wide, tray close-up, arm detail) without dialogue.
- Production: 3 shots × 20 frames at 24 fps, 480×270, Cycles CPU, 8 samples,
  denoise off.
- Motion: camera push in every shot; one instance rotation on `robot_arm` in the
  third shot. No physics, characters, cloth or fluid.
- Runtime used: Blender 4.0.2 (PRoot `ubuntu`), FFmpeg 9.1, Python 3.14.6, CPU.

Reproduce (fresh output, never overwrite):

```sh
python3 -m studio.creative ... # or:
python3 - <<'PY'
from pathlib import Path
from studio.creative import render_creative_response
render_creative_response(
    Path("benchmarks/d6-greenhouse/response.json"),
    Path("output/d6-greenhouse-01"),
)
PY
```

Rendered evidence: `output/d6-greenhouse-01` — per-shot `scene.blend`, 20 PNG
frames per shot, `preview.mp4`, `inspection.json`, `review/index.html`,
`review/review.json`, `run.json`. Structural inspection passed 3/3 shots with
zero issues. **Visual and audio approval remain pending; numerical and
structural checks are not aesthetic acceptance.**

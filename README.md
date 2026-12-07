# AI Animation Studio

Local-first, provider-independent AI-assisted Blender production framework.

## Goal

Turn natural-language instructions into complete, visually coherent, editable Blender scenes: geometry, assets, materials, environments, lighting, cameras, animation, effects and rendering. AI plans and selects capabilities; the deterministic engine validates and executes specifications. Reuse the same engine across unrelated scenes.

The current repository provides a JSON-driven builder and renderer with experimental animation and editing tools. Automatic prompt-to-production orchestration is not yet complete. External AI agents can author the existing specifications; no bundled AI provider is required for shell-only use.

See [ROADMAP.md](ROADMAP.md) for authoritative priorities and acceptance gates. [TODO.md](TODO.md) preserves specialist animation work and historical audits.

## Quick start
Install Python 3.11+ and Blender. No Python packages are required for source-tree use.

For an installed app:

```sh
python3 -m pip install .
studio validate projects/demo/production.json
studio-pipeline plan --prompt "A short explainer" --output project.json
```

```sh
python -m studio validate projects/demo/production.json
python -m studio build projects/demo/production.json --blender blender
python -m studio render projects/demo/production.json --blender blender
```
Use `--blender /path/to/blender` (Windows executable paths also supported on Windows). WSL users invoking Windows Blender need paths accessible to Windows and a native Windows Python invocation, or use native Linux Blender. `--device CPU`, `CUDA`, or `OPTIX` selects Cycles execution; unsupported GPU configurations fail rather than silently falling back. Each shot is a separate .blend file; existing rendered frames are retained. Use a fresh output directory after scene changes (automatic content fingerprint invalidation is not implemented).

Demo: two shots of a geometric robot in a studio. It demonstrates reusable geometry, lighting, camera animation and headless rendering, not finished film-quality acting. Facial expressions, mocap retargeting, motion sequencing, deform rigs and timeline edits have prototype implementations. Voiceover, TTS, music and audio mixing are implemented for the reel pipeline; phonemes and lip-sync are not.

Colab is optional: open notebooks/production.ipynb, mount Drive if desired, install Blender, and invoke the same commands. Keep assets and outputs on persistent storage to survive session termination. Use Git for code and small specifications; do not commit large assets or renders.

## Prompt-to-preview pipeline

The director layer turns a plain-language prompt into a canonical project and a Blender draft:

```sh
python3 -m studio.pipeline plan --prompt "A scientific explainer about why the sky is blue." --output project.json
python3 -m studio.pipeline build --prompt "A scientific explainer about why the sky is blue." --output output/reel --profile draft
```

The build emits `project.json`, editable `.blend` scenes, `production.mp4`, `production.captioned.mp4`, captions, audio stems and `qa_report.json`.

The pipeline records:

* Video classification: artistic, factful, fiction, scientific or hybrid.
* Research plan and claim status.
* Structure, script, storyboard and shotlist.
* Audio plan and rights metadata.
* Style pack and anti-slop gates.

Factual claims and third-party rights block publish until approved. Visual approval remains manual.

For free or small local models, point `--provider ollama` at any local Ollama model, or use `--provider openai-compatible` with a local base URL. The pipeline uses JSON-only planning and falls back to deterministic heuristics if the provider fails.

## Working without an AI agent

Everything in this repo is runnable from a shell. `AGENTS.md` is guidance for automated agents, not a runtime dependency; no API keys or paid services are needed. The examples below use `python3` because this machine has no `python` alias — substitute `python` if your system provides it.

### 1. Validate, build and render a production

```sh
python3 -m studio validate projects/schema-demo/production.json
python3 -m studio build projects/schema-demo/production.json --output output/schema-demo
python3 -m studio render projects/schema-demo/production.json --output output/schema-demo
```

The same three commands work for `projects/demo`, `projects/rig-demo`, `projects/humanoid-demo`, `projects/locomotion-demo`, `projects/travel-demo` and the other project directories. Generated `.blend` files, frames and review media live under `output/`, which is gitignored. Use a fresh `--output` directory after changing a spec or asset: frame-cache invalidation is not automatic.

### 2. Run the checks

```sh
python3 -m unittest discover -s tests
```

Blender-side audits are scripts run inside Blender against a generated scene. For example:

```sh
blender -b output/upright-body/body.blend --python-exit-code 1 \
  --python scripts/audit_deformation.py -- output/upright-body/deformation-audit.json
blender -b output/upright-body/body.blend --python-exit-code 1 \
  --python scripts/audit_rotation_steps.py -- output/upright-body/rotation-steps.json
```

Numerical checks are smoke tests; they do not establish visual quality.

### 3. Use the browser pages

```sh
python3 -m studio.editor_server
```

Then open `http://127.0.0.1:8088/`. The server binds loopback only and serves `output/` as its web root:

* `/` — motion/facial review page, driven by `output/review.json`
* `/editor.html` — parameter editor, backed by `/api/modules` and `/api/jobs`
* `/timeline.html` — keyframe timeline editor
* `/viewport.html` — interactive geometry viewer for completed builds

A clean clone has an empty `output/`, so the pages need data before they are useful: build/render a demo first, or copy an existing `output/` directory. The editor discovers modules from `studio/parameters/*.pipeline.json` and reads the matching definition from `output/parameters/`; copy new definitions there if you add a module.

### 4. Tune parameters without editing Python

Definitions live in `studio/parameters/*.json`. Each field has `min`, `max`, `step` and `default`, and validation rejects out-of-range or off-step values. Pass an override JSON file as the second argument to a Blender script:

```sh
printf '{"smile":0.8,"blink_period":32}\n' > /tmp/facial-settings.json
blender -b output/upright-body/body.blend --python-exit-code 1 \
  --python scripts/add_facial_rig.py -- output/facial-body /tmp/facial-settings.json
```

The same convention applies to `scripts/lock_mocap_upright.py`, `scripts/continuous_body_upright.py` and `scripts/build_deform_rig.py`. Exported configurations from the browser editor are plain JSON and can be passed to these scripts the same way.

### 5. Advanced mocap and facial example

This chain operates on a prebuilt scene with stable object IDs (`hero`, `hero.rig`, shoe meshes, and so on). The example source `output/retarget-grounded/scene.blend` is generated locally and gitignored, so a fresh clone cannot reproduce it verbatim — use an existing `output/` directory or prepare a compatible base scene first. From a full working copy:

```sh
blender -b output/retarget-grounded/scene.blend --python-exit-code 1 \
  --python scripts/retarget_mocap.py -- output/retarget-grounded
blender -b output/retarget-grounded/grounded.blend --python-exit-code 1 \
  --python scripts/lock_mocap_upright.py -- output/upright-motion
blender -b output/upright-motion/locked.blend --python-exit-code 1 \
  --python scripts/continuous_body_upright.py -- output/upright-body
blender -b output/upright-body/body.blend --python-exit-code 1 \
  --python scripts/add_facial_rig.py -- output/facial-body
```

Render matched review views with `scripts/render_review.py` (full body) or `scripts/render_facial_review.py` (portrait). Both take an output directory and a frame list or `all`, for example:

```sh
blender -b output/facial-body/body.blend --python-exit-code 1 \
  --python scripts/render_facial_review.py -- output/facial-preview all side,front,quarter
```

To publish a new review version, add its paths to `output/review.json` and copy the updated `review/` files into `output/`. Never present media as ready until every referenced file exists and the server responds.

## Production specification v2

The original v1 demo is retained for compatibility. New productions should use
`projects/schema-demo/production.json` and its sibling `assets.json` as a starting point.

```sh
python -m studio validate projects/schema-demo/production.json
python -m studio build projects/schema-demo/production.json --output output/schema-demo
python -m studio render projects/schema-demo/production.json --output output/schema-demo
python -m unittest discover -s tests
```

The JSON Schema Draft 2020-12 definitions live in `studio/schemas/`. The dependency-free
runtime validator implements the subset used by these definitions, plus cross-reference,
hierarchy and timing checks. It is not a general-purpose JSON Schema implementation.

- Asset catalog: stable IDs, material definitions, licensing, procedural parts or a named
  collection from a project-relative .blend file. Imported collections are instanced as
  a whole; they are not yet internally rig-addressable.
- Scene: reusable asset instances with independent transforms, area lights and world strength.
- Shot: scene reference, duration in frames, camera focal length, camera keyframes and
  object/part animation tracks. Each shot produces an editable Blender file.
- Coordinates are Blender Z-up, metres, XYZ vectors; Euler rotations use degrees.
  Primitive parts have unit dimensions before scale; their static scale describes mesh
  dimensions, not pivot scale. Part positions and rotations are local to the parent pivot.
  Animated part scale applies to the pivot and its descendants. Animation keys specify
  absolute local values. Frames are 1-based.
- Keep the catalog and referenced files beneath the production directory for portable
  execution. Imported .blend files should be self-contained with packed textures.
- Use a fresh output directory after changing production or asset content. Existing frame
  cache invalidation is not automatic. Preview quality is intentionally low in the example.
- Termux: install Blender in an Ubuntu PRoot container named `ubuntu`; the CLI
  automatically uses it if native Blender is unavailable. Local desktops and Colab use
  native Blender. The project does not depend on Colab.

The v2 production specification itself does not describe skeletal rigs, constraints,
retargeting, facial animation, dialogue, physics or texture cataloging. Those are
implemented by separate prototype scripts and their own parameter definitions;
automated render approval and synchronized video export are still absent.

## Rigid skeletal animation

See `projects/rig-demo/` for a reusable articulated character with four bones,
FK rotation limits, a two-bone IK chain, a pole target, and a named motion clip.
Bone rest coordinates and IK target positions are asset-local, in metres;
rotation values are degrees in local XYZ bone axes. Rigid parts bind to a bone
while retaining their authored rest pose. Each shot may select one named clip
per character instance, with a 1-based start frame. Clips hold their endpoint
poses outside their active interval. Motion blending, retargeting, weighted
skin deformation and organic character rigs are not yet supported.

```sh
python -m studio validate projects/rig-demo/production.json
python -m studio build projects/rig-demo/production.json --output output/rig-demo
python -m studio render projects/rig-demo/production.json --output output/rig-demo
```

Run `scripts/check_rig.py` inside Blender against each generated rig-demo
scene to verify IK tracking throughout the shot, authored FK limits and rigid
part attachment. This is a numerical smoke test, not a visual quality test.

## Weighted humanoid meshes

The optional asset `skins` field defines mesh vertices, polygon faces, materials,
and normalized per-vertex bone weights in asset-local rest coordinates. Blender
creates vertex groups and a volume-preserving Armature modifier. Rigid and skinned
geometry may coexist on one rig. The example has 16 bones and separate stylized
body meshes; it is not a finished anatomical character or automatic skinning system.

```sh
python scripts/generate_humanoid_demo.py
python -m studio validate projects/humanoid-demo/production.json
python -m studio build projects/humanoid-demo/production.json --output output/humanoid-demo
python -m studio render projects/humanoid-demo/production.json --output output/humanoid-demo
```

Run `scripts/check_skin.py` inside Blender on each humanoid-demo shot to check
vertex motion, weight normalization, finite coordinates and rest-pose recovery.
Use fresh output directories when modifying asset content. No new dependencies
are required.

## Motion sequencing and locomotion

Multiple clips may be scheduled per character with `motions` entries. Overlapping
pairs crossfade using smoothstep weights and frame-sampled Euler/IK channels.
Three-way overlaps and nested intervals are rejected. Gaps hold the last pose;
channels missing from a clip use their default rest values. This is not yet
quaternion blending, retargeting or a physics-based gait solver.

`projects/locomotion-demo` demonstrates idle, walk and run transitions in place.
`projects/travel-demo` demonstrates flat-ground forward walking using synchronized
root translation, vertical bob and stance ankle targets. Regenerate the examples
with `scripts/generate_locomotion_demo.py` and `scripts/generate_travel_demo.py`.
Run `scripts/check_travel.py` inside Blender on the travel-demo shot to measure
IK accuracy and stance ankle displacement. This does not verify shoe orientation,
sole contact, collision avoidance or dynamic balance.

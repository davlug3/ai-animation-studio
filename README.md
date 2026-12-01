# AI Animation Studio

Local-first, provider-independent Blender production pipeline.

## Quick start
Install Python 3.10+ and Blender. No Python packages are required for the demo.

```sh
python -m studio validate projects/demo/production.json
python -m studio build projects/demo/production.json --blender blender
python -m studio render projects/demo/production.json --blender blender
```
Use `--blender /path/to/blender` (Windows executable paths also supported on Windows). WSL users invoking Windows Blender need paths accessible to Windows and a native Windows Python invocation, or use native Linux Blender. `--device CPU`, `CUDA`, or `OPTIX` selects Cycles execution; unsupported GPU configurations fail rather than silently falling back. Each shot is a separate .blend file; existing rendered frames are retained. Use a fresh output directory after scene changes (automatic content fingerprint invalidation is not implemented).

Demo: two shots of a geometric robot in a studio. It demonstrates reusable geometry, lighting, camera animation and headless rendering, not finished film-quality acting. Voice generation, facial animation, motion retargeting, asset management, audio mixing and timeline export are planned interfaces, not implemented features.

Colab is optional: open notebooks/production.ipynb, mount Drive if desired, install Blender, and invoke the same commands. Keep assets and outputs on persistent storage to survive session termination. Use Git for code and small specifications; do not commit large assets or renders.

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

Current scope excludes skeletal rigs, constraints, animation clip retargeting, facial
animation, dialogue, physics, texture cataloging and automated render approval.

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

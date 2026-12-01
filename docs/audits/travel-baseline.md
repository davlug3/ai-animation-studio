# Forward walking baseline audit

Source: travel-demo, commit 345ee12, Blender 4.0.2, 49 frames at 24 fps.
All measurements use evaluated Blender transforms and mesh vertices.

| Metric | Left | Right | Proposed target |
|---|---:|---:|---:|
| Maximum IK error (mm) | 0.027 | 0.027 | 2 |
| Maximum ground penetration (mm) | 20.99 | 26.34 | 2 |
| Stance sole marker step (mm/frame) | 3.44 | 3.90 | 2 |
| Stance sole marker drift (mm) | 31.88 | 34.64 | 5 |
| Maximum stance marker height error (mm) | 12.48 | 14.81 | 2 |
| Maximum stance shoe rotation (deg/frame) | 1.74 | 1.96 | reference-dependent |
| Maximum leg bone length error (mm) | 0.0075 | 0.0075 | no unexpected stretch |

The sole marker is a single lowest rest-mesh vertex, not a full contact patch.
Ground penetration uses every evaluated shoe vertex. The floor surface is Z=0.
The current ankle target determines contact classification; this is not collision detection.
The upper-body bones show zero rotation changes. The test does not measure dynamic
balance, self-intersection or visual appeal. Visual inspection remains pending.

## Priority fixes
1. Independent foot orientation and flat-ground sole constraints; verify all sole vertices.
2. Anatomical foot geometry with heel/ball/toe markers and controlled roll.
3. Pelvis/torso weight transfer and opposing arm swing.
4. Front, side and three-quarter previews and user review.

Raw per-frame data: travel-baseline.json. Reproduce with scripts/audit_motion.py
inside Blender on output/travel-demo/shot_010/scene.blend; supply the report path after --.

# Production engine roadmap

## Current priority: rigging and animation quality

Do not start the dialogue or facial animation milestone until the user approves the rigging and animation quality. Prioritize visual inspection, physically plausible movement, and reproducible regression tests over adding features.

- [ ] Audit existing demo renders from multiple camera angles and at slow playback speed.
- [ ] Improve humanoid proportions, joint topology, continuous mesh connectivity and skin weights.
- [ ] Improve skeleton anatomy, bone axes, rest pose, joint limits and IK pole stability.
- [ ] Add ankle/foot orientation controls, heel-to-toe roll, toe articulation and sole contact checks.
- [ ] Improve pelvis translation and rotation, center-of-mass transfer, arm swing and upper-body counterrotation.
- [ ] Refine idle, walk, run and gesture timing, acceleration, easing and follow-through.
- [ ] Improve transitions: quaternion rotation blending, phase matching and contact-aware blending.
- [ ] Add motion retargeting between compatible rigs with different proportions.
- [ ] Detect foot sliding, ground penetration, self-intersection, joint discontinuities and mesh distortion.
- [ ] Verify multiple strides, speed changes, starts/stops, turns and different character proportions.
- [ ] Add quantitative regression tests and side/front/three-quarter preview renders.
- [ ] Obtain user approval of visual motion quality before moving to the next milestone.

## Deferred: facial animation and dialogue

- [ ] Facial shape keys and expression controls.
- [ ] Eye movement and natural blinking.
- [ ] AI-generated voice acting, with appropriate licensing and consent.
- [ ] Phoneme and viseme extraction.
- [ ] Automatic lip-sync.
- [ ] Dialogue timing across multiple scenes.
- [ ] Audio mixing and synchronized video export.

## Deferred: production tooling

- [ ] Automated video assembly through the studio CLI.
- [ ] Browser-based production dashboard.
- [ ] Content-aware render cache invalidation.
- [ ] External Blender collection import integration tests.
- [ ] Automated production quality control and approval gates.

## Baseline

Commit 87aa00a: 22 unit tests passed; 94 locomotion frames rendered;
maximum IK tracking error 0.027 mm and stance ankle displacement
0.014 mm/frame in the flat-ground travel demo. These measurements do not
establish full sole contact, dynamic balance or visual realism.

Keep Blender geometry and animations editable. Maintain local-first execution
and avoid unnecessary downloads on mobile. Do not claim visual quality without
inspection.

## Research references

See [Animation quality research](docs/animation-quality-research.md) for source-backed architecture, implementation order and proposed acceptance gates.

Baseline numerical audit: [travel-baseline](docs/audits/travel-baseline.md). Sole contact failed the proposed gates; visual inspection remains pending.

Heel/forefoot rocker prototype: 49-frame evaluated audit passes all five contact gates. See `docs/audits/travel-roll.json`. Independent toe articulation, anatomical shoe geometry, dynamic balance and visual approval remain pending.

Articulated shoe prototype: independent toe bones, lateral sway and upper-body
coordination; 49-frame numerical contact audit passes. The toe hinge is a
mechanical sole-level pivot, not an anatomically accurate metatarsal joint.
See docs/audits/travel-articulated.json. Visual review and dynamic balance remain open.

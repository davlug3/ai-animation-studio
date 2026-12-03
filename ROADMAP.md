# AI Animation Studio — production roadmap

## Objective

Build complete, editable Blender scenes and multi-shot productions from natural-language instructions using reusable capabilities. Support static scenes, explanatory visualization and animated storytelling. Shell-only operation remains available; AI providers are optional adapters.

## Architecture

1. **Director:** interpret briefs, identify constraints, select capabilities and author validated production plans. Support external AI agents first; optional provider adapters later.
2. **Specification and execution:** versioned contracts, capability discovery, validation, deterministic execution and reproducible manifests.
3. **Assets and geometry:** licensed catalogs, import, instancing and procedural construction.
4. **Scene construction:** environments, layout, materials, lighting, cameras, physics and effects.
5. **Character and animation:** reusable rigs, motion, timeline, retargeting and facial animation.
6. **Output and QA:** editable Blender files, preview/final renders, diagnostics, visual review and revision.

Preserve existing v2 compatibility. Migrate modules incrementally rather than rewriting working code. Share runtime parameters between AI, shell and browser interfaces.

## Current foundation (99ab84d)

Versioned production/asset schemas, validation, CLI, primitives, collection imports, materials, instances, area lights, cameras, animation, native Blender output, Cycles rendering, experimental character rigs and mocap, facial keys, browser review/editor/timeline and 52 passing tests.

Gaps: general prompt planning, broader geometry/material/environment support, clean-clone advanced workflows, general scene editing and production assembly.

## Milestones

| ID | Deliverable | Acceptance gate |
|---|---|---|
| M1 | AI-facing scene contract and capability registry | Document supported operations; validate agent-authored static scene; reject unsupported operations. |
| M2 | Geometry, PBR materials, asset import and layout | Build a furnished interior from clean checkout; publish preview. |
| M3 | Environments, lighting and cameras | Build unrelated outdoor and product scenes with same engine; animate cameras. |
| M4 | Scene revisions and reproducibility | Edit named assets, retain IDs, pin inputs, invalidate stale renders. |
| M5 | Character and animation integration | Complete scene with motion, interaction, environment and camera; preserve regression baselines. |
| M6 | Physics and effects | Reusable simulation with recorded parameters and collision checks. |
| M7 | Visual QA and revision | Inspectable previews, diagnostics, targeted revision and approval. |
| M8 | Multi-shot and audio | Assemble shots with explicit timing and licensed/consented audio. |

M1 and M2 are immediate priorities. Defer character-only refinement unless required by a benchmark or explicitly requested.

## Planned benchmark suite

| Benchmark | Required coverage |
|---|---|
| Cinematic interior | Furniture, windows, PBR surfaces, practical/natural lighting, composition |
| Outdoor environment | Terrain, vegetation, sky, atmosphere |
| Product studio | Detailed assets, materials, reflections, lighting |
| Engineering visualization | Dimensioned geometry, hierarchy, exploded animation |
| Character scene | Rig, motion, interaction, expressions, set, camera |
| Physics scene | Cloth or rigid bodies, collision and playback |

These are planned benchmarks, not completed outputs. Each needs a brief, specification, provenance, configuration, reproducible commands, editable .blend, rendered review, automated assertions and known limitations. Use one build path across unrelated scenes.

## Definition of done

- Validated specification with explicit capability and asset dependencies.
- All supported requested elements present in editable Blender output.
- Build and preview reproducible from documented inputs, without ignored intermediates.
- Verify actual output and preview files.
- Automated regression checks and visual review instructions.
- Record unsupported features, approximations and unverified quality.
- Preserve approved assets and unrelated settings.

## Next task

Implement M1: inspect current schemas and builder, expose a machine-readable capability registry and authoring guide, add validation tests and a declarative interior benchmark. Extend the builder where the benchmark demonstrates missing reusable capabilities. Do not claim a bundled prompt compiler until implemented and tested.

See [TODO.md](TODO.md) for specialist work and [AGENTS.md](AGENTS.md) for agent rules.

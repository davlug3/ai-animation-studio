# AI Animation Studio — production roadmap

## Objective

Build complete, editable Blender scenes and multi-shot productions from natural-language instructions using reusable capabilities. Support static scenes, explanatory visualization and animated storytelling. Shell-only operation remains available; AI providers are optional adapters.

## Architecture

1. **Director:** interpret briefs, identify constraints, select capabilities and author validated production plans. External AI chat agents through shell tools such as Local Commander are the primary supported mode; HTTP and command providers are optional alternatives.
2. **Specification and execution:** versioned contracts, capability discovery, validation, deterministic execution and reproducible manifests.
3. **Assets and geometry:** licensed catalogs, import, instancing and procedural construction.
4. **Scene construction:** environments, layout, materials, lighting, cameras, physics and effects.
5. **Character and animation:** reusable rigs, motion, timeline, retargeting and facial animation.
6. **Output and QA:** editable Blender files, preview/final renders, diagnostics, visual review and revision.

Preserve existing v2 compatibility. Migrate modules incrementally rather than rewriting working code. Share runtime parameters between AI, shell and browser interfaces.

## Current foundation (99ab84d)

Versioned production/asset schemas, validation, CLI, primitives, collection imports, materials, instances, area lights, cameras, animation, native Blender output, Cycles rendering, experimental character rigs and mocap, facial keys, browser review/editor/timeline and 52 passing tests.

Gaps: broader geometry/material/environment support, clean-clone advanced workflows, general scene editing, production assembly + production-quality verification. **Prompt compilation exists** in `studio.pipeline creative-prompt`, `render_creative_prompt`, `studio.planner`, agent-authored `creative`, and explicitly chosen `assisted`; `studio.director` itself has no bundled model.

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

M1 external-agent authoring is implemented. M2 geometry is implemented with remaining asset and visual gates. Prioritize end-to-end diversity and AI orchestration rather than exhaustive low-level capability development. Defer specialist refinement unless a production benchmark requires it.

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

## Execution priorities (2026-12-04)

1. Stabilize current geometry and record measured limitations.
2. Exercise existing capabilities on unrelated product, outdoor and engineering briefs; extend only where a benchmark requires it.
3. Expose native Blender operations through registered, validated adapters. Prefer existing Blender functionality over custom engines. Future trusted Python extensions must be explicitly authorized and versioned; never execute untrusted scene-spec code.
4. Implement a provider-independent director loop: brief, capability resolution, plan, validated spec, build, inspect, targeted revision, export. Keep external-agent and shell workflows usable.
5. Add licensed asset discovery/import and provenance, environment construction, then integrated character motion, physics and audio as driven by production briefs.

Acceptance is an editable scene and rendered review from a new brief without changing core source for that particular scene. Record unsupported features and visual approval separately. Do not confuse authored specifications with automatic prompt compilation. Current prompt-to-Blender routes are `studio.pipeline creative-prompt`, `render_creative_prompt`, `studio.pipeline creative`, and external-agent `studio.planner`; simple `reel` remains convenience title-card output; explicitly chosen `assisted` does not render Blender.

See [TODO.md](TODO.md) for specialist work and [AGENTS.md](AGENTS.md) for agent rules.

### Current checkpoint — 2026-12-07 Reeler

Implemented `creative`, `creative-prompt`, `render_creative_response`, `render_creative_prompt`, full supported Blender scene authoring, no convenience-restriction conflation; **Assisted external-AI mode** `/assisted` + `studio.assisted` + shared CLI/API + per-stage + per-shot + outputs + provenance + revision + approvals; rendered shotlist + audio + caption synchronization + optional lexical transcription; provider adapters + mockups + shot grid + packaging. **206 tests** recorded. Current `HANDOFF.md`, `HANDOVER.md`, `SKILL.md`, `docs`, `TODO`, `DECISIONS`. Actual production quality + factual + rights + visual + listening + live provider + D5 + D6 + full web/CLI + phoneme/lip sync remain separately gated. No generated-video replacement in Blender; `assisted` is explicitly separate external-AI output.

### Independent benchmark evidence (2026-12-04)

Outdoor and engineering production runs completed with shared scene engine.
Native sky, homogeneous mist, static camera-facing text, H.264 review video
and representative-frame temporal inspection are implemented. Revised outputs
passed structural checks (four shots, 27 frames); user visual approval remains
pending. Outdoor realism and technical annotation contrast remain quality gaps.
Next prioritize licensed asset ingestion and repeatable production quality gates
rather than scene-specific engine code.

### Asset and production quality integration (2026-12-04)

Outdoor and engineering run-02 baselines received user approval. Native
asset/PBR fixture verified with provenance, deterministic raycast placement
and two static LOD tiers. Optional full integer-frame motion and AABB
candidate gates are available to the director. Actual high-quality licensed
third-party art, camera-dependent LOD and continuous geometric collision
are future capability gaps, not verified features.

## Active execution plan — 2026-12-06

[docs/PRODUCTION_PLAN.md](docs/PRODUCTION_PLAN.md) supersedes older execution priorities while preserving strategic milestones. It defines P0 reliability, P1 production capabilities, P2 integration/delivery, parallel dependencies, acceptance gates and a phased cinematic benchmark. Baseline d69190e includes verified frame recovery and limited audiovisual assembly; fluid simulation remains experimental. See the active plan for current gaps and next work.

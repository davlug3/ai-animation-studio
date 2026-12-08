# Production agent contract

## Primary objective
Create complete, editable Blender scenes and productions from natural-language instructions using a reusable, provider-independent execution framework. Character rigging, animation, materials, physics, cameras and rendering are independent capabilities, not separate project goals. Read [ROADMAP.md](ROADMAP.md) before choosing work. Prioritize diverse end-to-end scene benchmarks over perfection of any single asset. Preserve approved walking assets and specialist experiments.

## Architecture and execution rules
Separate AI planning from deterministic validation and Blender execution. Prefer declarative specifications, registered reusable capabilities, stable IDs and explicit units. Do not hardcode a new engine for each prompt. Report unsupported capabilities explicitly. Keep shell-only operation functional. Record dependencies, asset provenance, licenses and parameters. Clean checkout plus documented inputs must reproduce benchmarks; ignored outputs are caches, not authoritative inputs. Extend existing schemas incrementally with compatibility tests. Require actual scene outputs and rendered reviews, with visual approval separate from numerical checks.

## Existing production rules
Use real Blender geometry, rigs, materials, lighting, cameras and animation; never substitute generated video. Read the production specification and existing assets before editing. Preserve stable character and asset IDs across scenes. Research official Blender and dependency documentation before changing integrations. Separate story, shot planning, asset creation, animation, cinematography, audio and QA. Build reusable modules rather than per-film hardcoded engines. Validate all specs, render representative preview frames, inspect temporal motion and collisions, then approve final renders. Do not claim visual quality or GPU performance without measured evidence. Use local or Colab execution interchangeably; no Drive or paid API dependency in core. Preserve user files. Track asset licensing and voice consent. Never silently overwrite approved output. Use package managers for dependencies. Test before committing.

## Visual review handoff
Whenever requesting visual approval, publish a neat browser review page using review/index.html and review.json in the served output root. Include completed looping MP4s with slow playback, previous/current comparisons where available, labeled camera-angle and frame galleries, measured QA results and review notes. Verify every referenced media file exists and the server responds before inviting review. Never present unfinished media as ready.

## Runtime parameter editor
All user-adjustable asset, motion, scene and render tuning must use reusable runtime parameter definitions and validated configuration, not per-project hardcoded editor controls. Generate controls from definitions; preserve approved values and version configurations. Agents and users must use the same configuration contract. Exported settings must be consumed by the actual Blender processors. Do not claim live previews or job execution until wired and verified.

## Production-first priority
Prefer native Blender operations and benchmark-driven extensions. Each iteration should close a real gap in a diverse end-to-end production or the director/inspection/revision loop. Do not expand low-level geometry or rendering features indefinitely. Treat arbitrary Python extensions as trusted executable code, not ordinary scene data.


## Primary mode: external AI chat agent
The external agent (including ChatGPT through Local Commander) is the director. No separate AI API, local LLM or API key is required. Read docs/external-agent.md, discover capabilities, author JSON, validate/import, execute, inspect and revise via shell commands. Do not ask the user to configure a model merely to use this mode. Optional HTTP/command providers are secondary. Never imply a local browser preview was visually inspected unless actual images were accessible to the agent.

When Local Commander read_image is available, retrieve representative frames directly before recommending visual changes. Record observations and revision rationale. Compare the revised frames against the same baseline shot. User approval remains separate.

## Runtime physics calibration
Implement and smoke-test reusable native solver capabilities during development. Do not block subsequent capability development on scene-specific aesthetic calibration. At production time, agents and users revise validated physics settings, create immutable snapshots, run simulation and compare measured and rendered results. Preserve source projects. Distinguish functional solver verification from production acceptance and calibrated physical accuracy.

## Active implementation plan and handoff (2026-12-06)

Read [docs/PRODUCTION_PLAN.md](docs/PRODUCTION_PLAN.md) before choosing work. It is the authoritative active execution plan; ROADMAP.md is strategic context and TODO.md preserves history and the latest checkpoint. Follow workstream dependencies, parallel lanes, acceptance gates and phased cinematic benchmark. Keep the complete-film objective above individual demonstrations.

### Execution discipline

When the user approves a phase or says continue/next, execute the agreed next tasks instead of repeating plans. Group independent tasks in the same pass when feasible. Coordinate shared schemas, job contracts and server changes; use isolated worktrees where needed and preserve unrelated user changes. Do not ask for routine confirmation within agreed scope. Ask only when an essential decision, destructive operation, authorization or unavailable resource requires it. Inspect actual job state and artifacts; never claim queued work is complete. When blocked, continue unblocked lanes and record the missing prerequisite.

Maintain explicit status: planned, in progress, blocked, implemented, verified, accepted. Code changes are not native execution evidence; HTTP success is not browser interaction testing; numerical QA is not visual approval. Report skipped tests, runtime limitations and unverified outputs. Update TODO.md and plan evidence after substantive changes. Commit/push only when authorized and verify resulting Git state.

### Shared production contracts

Keep stable IDs, immutable revisions/runs, versioned schemas, explicit units/timing, native Blender scenes and reproducible authoring specs. Shared CLI/API/UI validation and runtime parameter definitions are mandatory. Probe installed Blender features, solver support and GPU devices; never silently fall back or advertise experimental features as verified. Mantaflow fluid/smoke/fire remain experimental until native bake and rendered output succeed on a supported runtime. Preserve v2 compatibility.

Cache and resume only verified artifacts under input/runtime/settings fingerprints. Use atomic writes, path confinement, locks and resource limits; protect approved dependencies. Separate simulation time from shot/editorial time. Distinguish authored proxy layout from evaluated native geometry. QA must specify coverage, tolerance, intentional-contact exceptions and limitations; never claim exact collision guarantees from AABBs.

### Required verification and delivery

Run relevant regression, schema, native build/render/inspection and media checks, plus actual browser tests for UX changes where accessible. Record commands, runtime versions, artifact paths, measured performance and results. For visual changes, retrieve actual images/video, compare equivalent baseline views and publish existing review interface. Never substitute generated footage for native Blender output. Preserve source, licenses, voice consent and approval. Final delivery must retain editable scene/asset/animation/audio/timeline data and reproducible manifest, not just MP4.

Use the phased 60-second cinematic benchmark and unrelated second brief to prove reusability. Keep preview and final-quality settings separate; defaults are configurable. Do not spend entire cycles perfecting one asset while production-level gaps remain.


## Wave 1 tracking (2026-12-08)
Maintain PROGRESS.md (status/evidence/blockers), DECISIONS.md (rationale), ARCHITECTURE.md (current versus target), and README.md (supported user workflows) after each substantive batch. Do not mark planned architecture as implemented. Preserve historical production plan and TODO evidence. Commit/push and merge only within authorized scope; record actual verification and blockers.

## Wave 2 transition
Read WAVE2_PLAN.md for the active dependent workspace scope. Do not expand Wave 1 indefinitely. Preserve legacy workflows and keep release-hardening gates in WAVE1_AUDIT.md. Do not merge unverified changes to main.

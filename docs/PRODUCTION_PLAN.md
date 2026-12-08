# Production engineering plan

Baseline: main d69190e, 2026-12-06. This is the active execution plan. ROADMAP.md records strategic milestones; TODO.md retains historical evidence. Unchecked work is not implemented.

## Goal and architecture

Turn natural-language briefs into reproducible, editable complete Blender productions: story, assets, performances, camera, lighting, effects, audio, assembly, review and delivery. External AI chat agents are primary directors; browser and CLI share the same validated contracts. No mandatory model API or paid asset. Blender remains the native engine. Preserve v2 compatibility, approved assets and outputs. Runtime parameters are versioned, not hardcoded per film.

Pipeline: brief -> production plan -> validated revision and asset graph -> build -> simulate/cache -> render -> inspect -> edit/audio -> package -> approve/revise.

Maintain immutable revisions and runs, stable asset/actor/object/shot/track IDs, explicit units, frame conventions, FPS and color management. Native .blend files are editable outputs; JSON is reproducible input. External Blender edits require explicit reconciliation. Cross-cutting services: runtime capability probe, dependency/provenance graph, cache/job manifests, diagnostics, scheduler and shared parameter registry.

## Baseline and limitations
- v2 engine, native scene generation, materials, environments, revisions and unified editor exist.
- Native rigid body, hinge, cloth, soft body and wind demonstrated separately; not all constraints or calibrated accuracy verified.
- Fluid is experimental: Termux Ubuntu Blender 4.0.2 failed native execution; OpenVDB unavailable.
- Layout viewport uses proxies; legacy evaluated exporter is hero-specific.
- Structural QA samples start/middle/end; optional per-frame AABB and speed checks are not exact collisions.
- Native frame recovery verified on 36-frame pendulum; full director-level interrupted job recovery pending.
- Cuts, trims, crossfade and mixed H.264/AAC tested in limited cases.
- Full post-d69190e regression and browser checks not recorded.

## Workstreams

| ID | Priority | Deliverable | Dependency |
|---|---|---|---|
| A0 | P0 | Contracts and execution integrity | baseline |
| A1 | P0 | Native geometry viewport | A0 |
| A2 | P0 | Simulation cache and recovery | A0 |
| A3 | P0 | Geometry, collision and camera QA | A0; A1/A2 integration |
| A4 | P0 | Liquid, smoke and fire | A0; A2 for production |
| B1 | P1 | Asset and character library | A0, A1 |
| B2 | P1 | Character performance | B1, A3 |
| B3 | P1 | Motion sequencing and continuity | B2, A2 |
| B4 | P1 | Cinematography | A1, A3 |
| B5 | P1 | Procedural environments | B1, A3 |
| C1 | P2 | Dialogue, audio and editorial | A0; B3 integration |
| C2 | P2 | AI review and revision | A3, B3, B4 |
| C3 | P2 | Render optimization | A2, A3 |
| C4 | P2 | Portable packaging | A2, B1, C1 |
| D | Release | Cinematic benchmark | integrated vertical slices |

Parallelize P0 lanes after A0 contracts; design P1/audio interfaces alongside them. Use separate branches/worktrees, coordinated schema and routing ownership, and regression gates at merge. Do not discard unrelated changes. Integrate small vertical slices early.

## P0: reliability

### A0 — baseline and contracts
- [ ] Run full Python regression suite, JS checks, real HTTP/API smoke tests; record versions and repair failures.
- [ ] Probe Blender build features, solvers, device, FFmpeg; distinguish experimental, implemented and native-verified capabilities.
- [ ] Define fingerprints covering runtime/code, inputs, assets, solver/render settings and output contracts.
- [ ] Durable jobs: queued/running/canceling/failed/complete, atomic state, run locks, cancellation, safe paths, budgets and actual progress.
- [ ] Test process termination, corrupted artifacts, input drift, concurrent requests and server restart.
Gate: clean-checkout native build/render/encode/inspect; resume interrupted job, preserve good frames, reject changed input and restore job state.

### A1 — evaluated geometry
- [ ] Export dependency-graph meshes, collection instances, matrices, stable IDs, materials, cameras and lights; handle modifiers and topology changes; label unsupported objects.
- [ ] Bound mesh budgets, use instancing, LOD, binary/chunked buffers and revision/shot/frame fingerprint cache.
- [ ] Integrate actual meshes in Projects with progress/error states, orbit/pan/zoom, fit, picking, visibility, transform gizmos and inspector.
- [ ] Distinguish authored draft from evaluated snapshot; invalidate after edits. Add camera view, frame scrub, undo/redo, keyboard/touch and read-only historical revisions.
Gate: native procedural and imported/scattered meshes match transforms/bounds; selection maps to authored IDs; edits persist and rebuild; inspect actual browser interaction and record memory/latency.

### A2 — simulation cache
- [ ] Research version-specific native bake/cache APIs per rigid, cloth, soft body, fluid. Separate scene simulation time from shot camera time.
- [ ] Fingerprint topology, collision geometry, settings, forces, animation, FPS, seed, range, runtime and dependencies; camera-only changes reuse cache only when proven safe.
- [ ] Immutable cache manifests: solver, coverage, checksums, compatibility, completion; atomic staging, locks, cancellation, disk exhaustion and corrupt cache handling.
- [ ] Reuse compatible scene simulation across shots; otherwise rebake. No cross-version determinism promise.
- [ ] Stage checkpoints, recovery UI, cache inspection/purge; protect approved dependencies.
Gate: cold/warm bake, changed-input invalidation, corruption rejection and interrupted recovery. Compare evaluated mesh/transforms and measured time for rigid, cloth and soft body.

### A3 — QA
- [ ] Geometry: finite coordinates, degenerate faces, normals, topology/manifold policy, missing textures, bounds, visibility.
- [ ] Collision: AABB broad phase, BVH narrow phase on declared pairs; sampled subframes/swept tests where applicable, intentional-contact exceptions and configurable tolerances.
- [ ] Animation: joint limits, foot/hand slip, acceleration, jitter, pin drift and solver-specific invariants.
- [ ] Camera: target visibility, safe margins, near/far clipping, approximate occlusion rays, focus and camera-path collisions.
- [ ] Cross-shot: actor/prop state, screen direction, eyelines, pose, timing and lighting. Creative rules advisory unless explicitly gated.
- [ ] Reports include shot/frame/object/severity, evidence, thresholds, coverage and limitations. Visual approval separate.
Gate: intentional defects detected, clean fixtures accepted, false positives tested; reproducible diagnostics and frame evidence. No blanket collision-free guarantee.

### A4 — fluids
- [ ] Mark Mantaflow experimental; probe supported desktop Blender with OpenVDB and sufficient resources. Reproduce Termux failure safely.
- [ ] Research official version-matched native APIs for domains, flow, effectors, liquid mesh, smoke/fire materials and bake.
- [ ] Validate bounds, resolution, timing, collision, source types and budgets; expose runtime parameters and integrate cache.
- [ ] Benchmarks: contained liquid pour, smoke plume, flame with smoke; verify native bake, temporal output, materials and frames.
Gate: successful native bake/render for each effect, reproducible inputs, cache reuse/invalidation and clear unsupported-runtime error. Hardware blockers must not halt other lanes.

## P1: production capabilities

### B1 — asset and character library
- [ ] Catalog versioned assets with stable IDs, previews, bounds, units, origin, material slots, rig compatibility, tags, dependencies, licenses and source checksums.
- [ ] Native .blend collection/rig import, documented interchange formats (glTF/FBX where supported), texture relinking, scale/axis normalization and validation. No arbitrary untrusted Python.
- [ ] Reusable character templates, skeletal mapping, prop attachment points, expression sets and LOD; preserve approved character identities.
- [ ] Search/filter library, select assets into scenes, create variants without changing source, deduplicate dependencies and cache imports.
- [ ] Authoring controls for geometry/material parameters, import validation and asset repair workflow.
Gate: same licensed character, prop and environment reused across unrelated projects; no missing links, stable IDs, editable native objects and reproducible provenance.

### B2 — character performance
- [ ] Integrate existing rig, skinning, correctives and locomotion modules into production v2; validate skeleton, weights, rest pose and scale.
- [ ] Support reusable action clips, retargeting, IK/FK, constraints, root motion, walk/run/turn, sit/stand, reach/grasp and prop handoffs; use native armatures/actions.
- [ ] Contact-aware foot placement and hand targets; terrain adaptation, transitions, balance checks and collision policies. Keep calibration configurable at runtime.
- [ ] Facial expressions, gaze, blinks, jaw/viseme tracks and dialogue gestures; support shape keys and rig-driven faces with explicit mappings.
- [ ] Performance controls: timing, intensity, emotion, target, pose and action layers. Avoid hardcoded scene-specific choreography.
Gate: character walks, stops, turns, interacts with an object and speaks in an editable scene; contact/pose diagnostics, native playback and direct visual review. Preserve prior approved gait assets.

### B3 — sequencing and continuity
- [ ] Define action library, shot-local versus global timeline, clip trims, retiming, blend curves, masks, additive layers, markers and event triggers.
- [ ] Implement native NLA/action blending or equivalent verified native approach; prevent duplicate root motion and frame-boundary discontinuities.
- [ ] Record shared actor/prop state and simulation time across shots; continuity snapshots, intentional discontinuity annotations and linked revisions.
- [ ] Unified timeline editor: tracks, keyframes, clips, trim/split/reorder, snapping, playback/scrub, undo/redo, status and validation. Distinguish editorial timing from animation timing.
Gate: continuous multi-shot performance with matching handoff poses, prop state and frame-accurate timing; no unintended jumps at action boundaries. Quantify tolerances and review cuts.

### B4 — cinematography
- [ ] Shot grammar: establishing, medium, close-up, over-shoulder, inserts and tracking; explicit shot purpose, subject, focal target, lens/sensor, framing and duration.
- [ ] Native camera paths, keyframes/easing, look-at targets, dolly/orbit/pan/tilt, rack focus, DOF and optional controlled handheld motion.
- [ ] Composition assistance, safe margins, visibility, camera collision and focus QA; continuity of screen direction/eyelines and motivated angle changes.
- [ ] Runtime controls and camera preview; preserve artist overrides and document intentional violations.
Gate: same action covered by multiple motivated angles, valid framing and focus, smooth path and coherent edit; visual review required.

### B5 — environments and lighting
- [ ] Modular indoor/outdoor construction, terrain, vegetation, instancing/scatter, architectural layout, ground contact and navigation/interaction surfaces.
- [ ] Weather and atmosphere presets, native sky/HDRI, fog, wind, precipitation where supported; integrate simulations and deterministic seeds.
- [ ] Material consistency, scale-aware PBR, texture variants, lighting rigs, practicals, exposure and color management; time-of-day transitions.
- [ ] Optimize large environments with instancing, culling and LOD only where measured safe; keep full native scene editable.
Gate: furnished interior and unrelated outdoor setting built through same engine; contact, lighting and provenance verified; measured performance and visual review.

## P2: integrated production services

### C1 — dialogue, audio and editorial
- [ ] Versioned script, speaker IDs, dialogue lines, timing, phoneme/viseme alignment and pronunciation metadata.
- [ ] Provider-neutral recorded/TTS audio import; optional local or external synthesis with explicit consent/license; no mandatory paid API.
- [ ] Dialogue editing, ambience, Foley, music, track gain/pan/fades, ducking, peak/loudness meters and synchronization; retain original WAV stems and sample-rate metadata.
- [ ] Expand assembly to mixed cuts/xfades, one-frame clips, multiple transitions, variable source FPS with explicit retime, resolution/aspect policy, audio delay and exact duration checks.
- [ ] Persist editable editorial revisions; subtitles/captions and optional interchange export (documented EDL/OTIO/FCPXML subset only after compatibility verification).
Gate: frame-accurate master video, synchronized dialogue/lip motion, correct duration and audio levels verified with FFprobe and waveform checks; stems and editable timeline retained.

### C2 — AI-directed review
- [ ] Structured director loop: brief -> capability check -> spec -> execute -> inspect -> compare -> targeted revision -> approval.
- [ ] Review package with representative frames, temporal contact sheets, looping video, QA reports, baseline comparisons and linked issue IDs.
- [ ] External agent retrieves actual images and evidence; vision is optional, unavailable inspection must be disclosed. Never infer visual approval from tests.
- [ ] Revision patch scope, dependency invalidation, rollback, revision rationale and bounded iteration budgets. Require user approval for creative final acceptance, not routine internal steps.
Gate: detect an intentional visual/structural defect, revise only relevant parameters, verify improvement against identical baseline and preserve original.

### C3 — optimization and scheduling
- [ ] Probe CPU/GPU and render features; explicit device policy, no silent fallback. Record runtime, samples, memory, frame time, disk and quality.
- [ ] Preview/final profiles, adaptive sampling, supported denoising, render passes and color management; configurable rather than per-scene constants.
- [ ] Schedule jobs by CPU/GPU/RAM/disk budgets; prevent oversubscription, support cancellation, retries and resume; keep job progress truthful.
- [ ] Benchmark cold/warm builds, simulation, rendering and assembly; compare quality at fixed settings before claiming speedup.
Gate: measurable resource or time improvement with agreed visual/numerical tolerance; no regression in output completeness; document target hardware.

### C4 — portable packaging
- [ ] Export revision JSON, editable Blender scenes, asset dependencies, textures, audio stems, timeline, licenses, provenance, cache policy and checksums.
- [ ] Use relative paths/packed resources where appropriate; detect missing or nonredistributable assets and provide lawful reproducible acquisition instructions.
- [ ] Include final video, previews, captions, QA, runtime version, reproduction commands and manifest. Exclude private credentials, unrelated caches and absolute machine paths.
- [ ] Verify import on clean directory or second compatible machine; protect approved packages from overwrite.
Gate: package opens in supported Blender, assets/audio resolve, representative shot rebuilds, checksum validation succeeds and output is editable.

## D: cinematic benchmark and release gates

Working concept (replaceable without engine changes): "The Last Light" — two characters in a workshop during a storm; one repairs a failed lamp while the other brings a missing component. Dialogue and action build tension and resolve the problem. Use original characters and licensed assets. Contained liquid, cloth in wind, rigid props and smoke/fire exercise native simulation. If a solver is unavailable, mark coverage blocked; never substitute an unverified effect and claim pass.

Default target: 60 seconds, 24 fps, 1440 final video frames after transitions, 1920x1080 final delivery. Preview: 320x180 or 480x270, low samples, short clips first. These are benchmark defaults, not mandatory user preferences.

| Sequence | Time | Coverage |
|---|---|---|
| Establishing | 0–8 s | Exterior, weather, lighting, camera move |
| Arrival | 8–16 s | Walking, door/prop interaction, cloth, continuity |
| Dialogue | 16–28 s | Eyelines, expressions, lipsync, reverse angles |
| Repair | 28–40 s | Hand contact, close-up, rigid prop, liquid |
| Setback | 40–49 s | Native smoke/fire where motivated, reaction, sound |
| Resolution | 49–60 s | Shared state, lighting change, dialogue, final mix |

### Progressive gates
- [ ] D0: clean baseline, resource estimates, brief, shot plan, licenses, test policies.
- [ ] D1: 5–10 s two-shot proof using existing capabilities, editable scenes and editorial export.
- [ ] D2: 15–20 s character interaction, shared state, dialogue, cache reuse and QA. Review actual frames/video.
- [ ] D3: complete 60 s low-resolution preview, every shot represented, audio and captions synchronized, exact frame count.
- [ ] D4: selected final-quality shots; runtime calibration, comparisons, measured cost and creative feedback.
- [ ] D5: complete final render and editable package; clean-checkout reproduction and independent review. If hardware/storage prevents final render, document blocker and retain preview as preview.
- [ ] D6: unrelated second brief without core changes specific to first film, proving reusability.

## Test matrix and evidence

| Layer | Required checks |
|---|---|
| Unit/schema | Valid/invalid inputs, compatibility, IDs, safe paths, tolerances, fingerprints |
| Integration | Native build, simulate, export geometry, render, inspect, encode, edit, package |
| Failure injection | Interrupted/corrupt frames, cache corruption, stale inputs, missing assets, failed solver, disk full, timeout, cancellation |
| Browser | Create/save/reload, selection/editing, timeline, progress, recovery, media playback, responsive layout |
| Native runtime | Supported desktop Blender CPU/GPU, Termux PRoot CPU subset; record actual versions/features |
| Performance | Baseline vs change: time, memory, disk, quality |
| Visual | Actual images/video, same-view before/after, continuity, human approval |
| Portability | Clean checkout, pinned inputs, portable package, second environment where available |

Minimum commands: python -m unittest discover -s tests; git diff --check; syntax-check changed JS with available Node; run relevant native benchmark through python -m studio.director execute PROJECT; inspect files/manifests; verify HTTP responses and browser interactions separately. Consult --help for actual flags and record exact commands. Do not count skipped tests as passed. Do not add generated binaries to Git unless intentional and authorized.

## Work item protocol and handoff

Each task has an ID, dependencies, owner/worktree, status (planned/in progress/blocked/implemented/verified/accepted), scope, test gate, evidence paths, limitations and next action. Implementation alone is not verification. Track runtime support separately from capability availability. Update TODO.md with current checkpoint and link to this plan; retain history. Link benchmark reports here or in an evidence index.

After user approves a development phase, execute agreed scope without repeated routine confirmations. Complete independent feasible tasks in the same pass and integrate/test them. When blocked, work on unblocked lanes and report exact missing prerequisite. Do not replace development with planning summaries or claim a queued job finished. Inspect real status/logs. Keep batches reviewable, preserve user modifications, and commit/push only when authorized.

## Definition of done

- Reproducible authoring, stable IDs, editable native outputs, verified dependencies.
- Relevant automated/native tests pass; unsupported environments and skipped tests identified.
- Actual media and QA reports verified; no proxy or preview presented as final.
- UI and CLI consistent settings, errors, progress and recovery; browser verification status recorded.
- Approved source assets/outputs preserved; licensing, consent and security respected.
- Benchmark artifacts, measurements, limitations and reproduction steps recorded.
- User visual approval separate from technical verification.

Next executable batch: A0 baseline and runtime audit; after shared contract review, parallel A1 native snapshot exporter, A2 cache manifest/fingerprint foundations, A3 defect fixtures and A4 compatible-runtime probe. Start D1 using existing capabilities rather than waiting for the entire roadmap.

## Checkpoint — 2026-12-07 Reeler creative + assisted + audio synchronization

- **Implemented:** `studio.creative.render_creative_response`, `render_creative_prompt`, `studio.pipeline creative`, `creative-prompt`; optional `studio.planner` providers + agent-authored supported Blender v2; arbitrary supported shots/scenes + no convenience `reel` restrictions + no generated-video replacement. `studio.assisted` explicitly separate **external-AI output** mode + conversational session + per-stage + per-shot + outputs + artifact + provenance + rights + consent + QA + targeted revision + explicit approvals; `/assisted`, shared API + CLI + `reeler-assisted`; ChatGPT + Google Flow + Runway + Google Veo + other manual; no auto-driving; no verified Google Flow API. Optional Runway API + Google Veo + ChatGPT + Claude + Ollama + OpenAI-compatible + command provider; AI mockups; shot grid; checksummed portable package; rendered + audio + caption synchronization + shotlist timing + optional lexical transcription. `SKILL`, `README`, `docs`, `TODO`, `DECISIONS`, `ROADMAP`, `HANDOFF`, `HANDOVER`.
- **Verified:** `python3 -m unittest discover -s tests` **206 passed**; JS `node --check`; `git diff --check`; wheel + clean venv; real Blender render; real rendered timing + audio + captions; real `/assisted` HTTP + session + shot grid + revision + provenance + secret rejection + evaluation; output review + artifacts where present. Numeric + render + session checks not acceptance.
- **Remaining / blocked:** production-quality generated output + actual image + listening + visual + audio + caption inspection; factual + research + rights + consent + attribution + disclosure + release; phoneme + viseme + lip + acoustic + pronunciation + spoken content + transcription; full speaking D3; D5 + D6; full web + CLI; live providers + keys + permission + supported models + external app output + provider terms; no arbitrary unsupported + no generated photoreal + no official Flow API. **Status:** implemented + verified slices; production accepted outputs unchanged; not D5/D6 acceptance.

## Checkpoint — 2026-12-07 runtime audit + release gate + D6 second brief

- **Runtime audit (A0):** actual host probed with `python3 -m studio.probe --output output/runtime`: Blender 4.0.2 via PRoot `ubuntu`, FFmpeg/FFprobe 9.1, Python 3.14.6, 8 cores, no GPU, ~1.5 GiB free. Prior Blender 5.0.1 / FFmpeg 8.0.1 records are historical. Cycles is usable on CPU even though the engine enum lists EEVEE only; OpenVDB and Blender FFmpeg support are absent. Capability registry now marks `physics.fluid` experimental/unverified and advertises Cycles CPU only.
- **Release gate:** `studio.release` manifest + fail-closed gate; explicit license/consent/approval enums; checksummed outputs; blockers surfaced in QA/critique; wired through `build_reel`, `build_from_project`, CLI `build`/`stage`, `package`/`verify-package` (`--require-release`) and release-output checksum verification. No auto-approval.
- **Verified:** 219 tests passed; JS `node --check`; `git diff --check`; native draft smoke `output/runtime-smoke-03/reel` (5×12 frames, 2.5 s, audio + sync gates pass, gate correctly fails on pending consent/approval; strict package refused, non-strict package verified 21 files); caption burn changes measured frames (SSIM 0.948, not visual approval).
- **D6-style second brief:** original agent-authored greenhouse-at-dawn response rendered to `output/d6-greenhouse-01` (3×20 frames, 480x270/8 samples, CPU, one animated robot arm). Structural inspection 3/3 pass; review page and media verified over HTTP. Visual approval pending; this proves a second unrelated brief, not full 60 s D6 acceptance.


## Checkpoint — 2026-12-07 assisted guided workflow hardening

- **Implemented:** `/assisted` now has a structured interview, stage context chaining, strict JSON shotlist import, in-chat vs manual-handoff prompt modes, artifact copying/checksums, per-output and per-shot acceptance, rights/disclosure/music metadata, local FFmpeg assembly with a portable review page, and fail-closed release/package verification through `studio.release`.
- **Verified:** full suite **226 passed**; JS `node --check`; `git diff --check`; loopback HTTP coverage for the new assisted endpoints plus UI field-wiring checks for the rights/disclosure controls. Labeled local fixture `output/assisted/local-fixture-20261207` and package `output/assisted-packages/local-fixture-20261207`: interview, stage outputs, assembly, per-output acceptance, explicit approvals, advancement through `research`…`final`, `ready_to_publish=true`, `release_gate=pass`, package verification passed, and all review media files exist inside the package. This is a workflow fixture, not external-AI output.
- **UI:** numbered guided sections, sticky quick links, clearer primary actions, next-step action buttons, clickable stage chips and readable status states. Recommended/suggestion choices include example briefs, style chips, duration presets, recommended aspect/output labels, and clickable interview-answer suggestions. Headless Chromium loaded `/assisted` at 1440px and 390px with no horizontal overflow or console errors; suggestion chips, stage-chip and next-action interactions completed without errors.
- **Remaining:** real external-app outputs, human visual inspection / screenshot pixel review, editorial assembly (transitions/captions/audio mix), and human visual/listening/factual/rights approval. Status: implemented + verified workflow slice; not production acceptance.

## Checkpoint — 2026-12-08 React assisted web frontend

- **Implemented:** React 19 + TypeScript + Vite frontend for `/assisted` under `frontend/`; built assets in `review/`; `/tools/assisted.*` serving and `/assisted` canonical route; output-form stage/shot sync; Rail `review_or_accept` target mapping; refresh error clearing; required-field accessibility attributes; output stage-filter reset; `.gitignore` for frontend dependencies/caches; documentation updates.
- **Implemented:** API Keys & Provider Settings panel (gear icon in topbar); keys stored locally in gitignored `output/secrets.json`; masked values only in UI; endpoints `GET/POST/DELETE /api/settings/keys` and `POST /api/settings/keys/:id/test`; Kilo Gateway provider (`KiloProvider`, OpenAI-compatible at `ai-gateway.kilo.ai/api/v1`); provider registry and test endpoint updated.
- **Verified:** `node node_modules/typescript/bin/tsc --noEmit`; `node node_modules/vite/bin/vite.js build`; **226 tests passed**; `git diff --check`; headless Chromium at 1440px and 390px with no horizontal overflow or console errors; stage/prompt/mode/answer/rights/theme interactions; output-form stage sync; Rail target mapping. Not factual/rights/visual/listening/release approval.
- **Remaining:** real external-app output, human visual/listening/factual/rights approval, richer editorial assembly; commit/push requires explicit authorization.

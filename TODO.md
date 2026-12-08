# Session handoff — 2026-12-03

## Latest checkpoint — 2026-12-08 (assisted JSON contracts, grouped UX, suggestion library)

- [x] Standardized every assisted stage on versioned pure-JSON input/output contracts (`studio/assisted_contracts.py`, shipped schemas, `contract_version: 1`, session schema v3). Import is strict; validate is a dry run; approval-like fields are rejected and legacy outputs are marked `contract_status: "legacy"`.
- [x] Added `POST /api/assisted/stage-output/validate`, `GET /api/assisted/schema`, CLI `assisted schema`, structured `errors` (`path`, `code`, `message`), `contract_coverage` reporting, and `docs/assisted-contracts.md`.
- [x] Grouped `/assisted` steps 2–10 into three collapsible sections (plan 2–4, bring results back 5–6, package/release 7–10); only one opens at a time and jump/next actions open the target group. Step 1 stays visible.
- [x] Guidance pass: contract terminology across panels, a visible Validate/Import/artifact flow, output `status` meanings, contract error-to-fix hints, outputs legend, group notes, and explicit “valid import ≠ approved ≠ release-ready” wording.
- [x] Contracts, grouping, and guidance are committed and pushed as `1d152f9` and `9c04d86` to `origin/main`.
- [x] Added a reusable accessible native `<dialog>` modal and switched API provider settings to it; Ollama can be tested without an API key, and the test endpoint now supplies a model fallback.
- [x] Added the **Suggestion library** modal with 58 curated briefs/styles/hooks/audiences/constraints, search, replace/append apply actions, and 3 featured examples plus 8 visible style chips on the form.
- [x] Added optional AI drafts: `studio.assisted_suggestions`, `GET/POST /api/assisted/suggestions`, provider selection (`kilo`, `openai`, `claude`, `ollama`), normalization/caps, safe failures, and no raw-key leakage. The local library remains the no-key path.
- [x] Verification: **244 tests passed**; `tsc --noEmit`; Vite build. Headless Chromium checked modal open/close, Escape/backdrop, initial focus inside the dialog, arrow-key tab selection/filtering, style replacement, hook appending, settings modal plus no-key Ollama and stored-key Kilo connection tests, no-provider state, AI drafts against a local fake OpenAI-compatible provider, and 1440px/390px layouts with no horizontal overflow or console errors. This is automated browser evidence, not human visual approval; live external AI remains unverified.
- [ ] Suggestion library, settings modal, and AI endpoint changes remain uncommitted in the working tree; commit/push requires explicit authorization.

## Prior checkpoint — 2026-12-08 (React assisted web frontend)

- [x] Added a React 19 + TypeScript + Vite frontend for the guided `/assisted` workflow under `frontend/`; source, shared types, API wrappers, panels, and responsive styles are tracked.
- [x] Build now emits `review/assisted.html`, `review/assisted.js`, and `review/assisted.css`; `studio/editor_server.py` serves them from `/tools/assisted.*`, and `/assisted` remains the canonical page.
- [x] UI wiring fixes: the output form stage/shot follows a stage change when its content fields are empty; the Rail next-step target for `review_or_accept` maps to `step-outputs`; a successful refresh clears `docError`; required project fields are marked `aria-required`; the output stage filter resets when its stage disappears.
- [x] **API Keys & Provider Settings**: Settings panel (gear icon in topbar) for pasting provider API keys; stored locally in gitignored `output/secrets.json`; masked values only in UI; endpoints `GET/POST/DELETE /api/settings/keys` and `POST /api/settings/keys/:id/test`; Kilo Gateway provider added (`studio/providers.py` `KiloProvider`, OpenAI-compatible at `ai-gateway.kilo.ai/api/v1`); provider registry and test endpoint updated.
- [x] `.gitignore` now excludes `frontend/node_modules/`, `frontend/.vite/`, and `frontend/dist/`, while the built `review/assisted.*` assets remain tracked; `output/secrets.json` covered by existing `output/` ignore.
- [x] Updated `docs/assisted-agent.md`, this checkpoint, and `docs/PRODUCTION_PLAN.md` with the React/Vite build commands and browser evidence.
- [x] Verification: `node node_modules/typescript/bin/tsc --noEmit`; `node node_modules/vite/bin/vite.js build`; **226 tests passed**; `git diff --check`; headless Chromium at 1440px and 390px with no horizontal overflow or console errors; stage/prompt/mode/answer/rights/theme interactions; output-form stage sync; Rail `review_or_accept` target mapping.
- [ ] Still open: real external-app output, human visual/listening/factual/rights approval, richer editorial assembly, and commit/push (requires explicit authorization).


## Prior checkpoint — 2026-12-07 (runtime audit, release gate, D6 greenhouse proof)

- [x] Runtime audit on the actual host, not recorded evidence: Blender **4.0.2** (PRoot `ubuntu`), FFmpeg/FFprobe **9.1**, Python **3.14.6**, 8 CPU cores, **no GPU**, ~1.5 GiB free disk. Recorded in `output/runtime/runtime.json` by `python3 -m studio.probe --output output/runtime`. Prior docs claimed Blender 5.0.1 / FFmpeg 8.0.1; treat those as historical.
- [x] Capability advertising reconciled: `physics.fluid` is `experimental` / `unverified` (fluid domain API present, fluid settings probe false); `render.cycles` advertises probed CPU only. `cycles_usable=true` even though the engine enum only lists EEVEE.
- [x] Fixed `tests/test_reeler_remaining.py` writing to read-only `/tmp/opencode`; it now uses `tempfile.TemporaryDirectory()`.
- [x] Added `studio.release`: versioned release manifest, license/consent/approval enums, checksummed outputs, blocker codes, and a gate that never self-approves. Wired into `build_reel` / `build_from_project` (QA `release_gate`, `release_blockers`, `ready_to_publish`), `critique_project`, portable package/`verify-package` (`--require-release`), and CLI flags for licenses, consent, AI disclosure, reviewer and explicit approvals. A failing gate blocks strict packaging.
- [x] Native end-to-end smoke: `output/runtime-smoke-03/reel` — 5 shots × 12 frames, draft 360x640/16 samples, voiceover + music, 2.5 s, QA `status=ok`, audio/sync/timing gates pass, `release_gate=fail` with four expected blockers (pending voice consent, missing human approvals). `package --require-release` refused; non-strict package verified 21 files and reported the same blockers.
- [x] Caption burn verified numerically (SSIM between master and captioned master, All 0.948 — frames changed; not visual approval).
- [x] D6 second-brief proof: `benchmarks/d6-greenhouse/response.json` (agent-authored, original procedural greenhouse at dawn, 3 shots × 20 frames, 480x270/8 samples, 1 animated robot arm) rendered to `output/d6-greenhouse-01` on CPU. Structural inspection passed 3/3 with 0 issues; frames measured (YAVG 79–100, first/last SSIM 0.54–0.60); robot-arm rotation verified in the saved scene (0° frame 1 → −12° frame 20); review page + `review.json` + per-shot looping previews served over HTTP (all referenced files 200). **Visual approval pending; no images were viewed and no audio heard.**
- [x] Checks: **219 tests passed**, all JS `node --check`, `git diff --check`.
- [ ] Still blocked: human visual/audio approval, GPU, final 1080x1920 profile, real spoken-content transcription, live provider keys, production-quality D6 acceptance.

## Resume here

**Primary goal:** reusable AI-assisted production of complete, editable Blender scenes from natural-language briefs. Read AGENTS.md and ROADMAP.md first. Do not resume isolated rigging experiments unless the production roadmap requires them.

**Last implementation baseline:** commit f55927b on main (pushed). Continue M2: reusable geometry, materials, asset import and layout. M1 is implemented as an externally authored specification workflow; automatic prompt compilation is not implemented.

### Completed in this session

- [x] Machine-readable capability registry: `python3 -m studio.capabilities`; exact v2 schemas and explicit unsupported-capability rejection.
- [x] AI authoring guide: docs/ai-authoring.md.
- [x] Reusable procedural material engine: studio/materials.py, 19 surface types, optional packed PBR image maps, roughness/normal/bump, transmission, coat, anisotropy, subsurface and emission. Blender 5.0.1 anisotropy socket compatibility fixed.
- [x] Interior and workspace benchmark specifications using the shared v2 engine, without scene-specific Blender execution code.
- [x] Low-key workspace revision: 90 instances, 36 asset definitions, all 19 procedural material types; hard window key, soft fill, warm practical and cool monitor bounce.
- [x] All three low-key shots built and rendered, with native Blender files. 56 unit tests passed at f55927b.
- [x] Browser review pages for interior, original workspace and low-key revision.

### Next implementation — production-first pivot (2026-12-04)

- [x] Lathe, torus, circular sweep, explicit mesh, ordered solidify/subdivision/boolean modifiers and UV mapping.
- [x] Conservative mesh sharing; measured workspace build 27.83 to 11.66 seconds, 569 objects unchanged, 335 unique meshes. Evaluated geometry comparison passed after normalizing face order. At half resolution / 16 samples mean channel error 0.000275, 627 channels above 0.1 (0.068%), maximum 0.910; not pixel-identical.
- [x] Workspace geometry revision: three native builds and three rendered frames, comparison page. Images predate reuse/UV revision; visual approval pending.
- [ ] Verify PBR image maps and collection import using portable fixtures; preserve provenance.
- [x] Product studio benchmark built and rendered two shots using unchanged core engine. External-agent authored, visual approval pending.
- [x] Initial external-agent director: capability validation, input hashes, immutable numbered runs, artifact verification and generated static review. 69 unit tests passed; product director execution verified.
- [x] Native scene inspection, targeted revisions and before/after review; external chat agent import and optional provider adapters. 85 unit tests passed.
- [x] Local Commander native image retrieval verified; visually guided product revision built, rendered and structurally inspected. User visual approval pending.
- [ ] Continue outdoor and engineering benchmarks; verify PBR and asset imports.
- [ ] Validate clean-checkout reproducibility; review visual results. M2 not fully closed.
- [ ] Defer additional geometry refinements unless demanded by a production benchmark.

### Review and reproducibility

Local repo: ~/ai-animation-studio on JBL-IHO-PC014 (WSL); use Local Commander for this device. Blender 5.0.1 native Linux was used for the verified renders. No API key is needed for shell-based execution.

```sh
cd ~/ai-animation-studio
git status -sb
python3 -m unittest discover -s tests
python3 -m studio validate benchmarks/workspace-low-key/production.json
python3 -m studio build benchmarks/workspace-low-key/production.json --output output/benchmark-workspace-low-key
python3 -m studio render benchmarks/workspace-low-key/production.json --output output/benchmark-workspace-low-key
cp review/*.html review/theme.css output/
python3 -m studio.editor_server
```

Review server binds to 127.0.0.1:8088. Check whether it is already running before launching it. Render outputs are local, not committed.

- http://localhost:8088/workspace-low-key.html — latest workspace, three shots (overview, desk_detail, shelf_detail).
- http://localhost:8088/workspace-benchmark.html — original 43-instance workspace.
- http://localhost:8088/benchmark.html — first interior benchmark.
- Each shot output directory contains scene.blend and 000001.png.

**Open quality gates:** low-key renders exist but visual approval is not recorded. Models remain primitive-based approximations; collision-free clutter, photorealism, texture-map rendering integration and the dedicated material gallery's completed render are not verified. Review page availability was verified, not browser visual quality. No advanced geometry implementation yet. Keep all visual reviews in the web interface with explicit inspection criteria. Do not claim quality or completion without evidence.

---

# Specialist backlog and historical audits

**Priority reset:** [ROADMAP.md](ROADMAP.md) is the authoritative general-purpose roadmap. Character-specific work is preserved but deferred unless a benchmark requires it. V3 rig and body correctives are committed at `99ab84d`; 52 tests passed, but extreme-pose deformation and visual approval remain open.

## Rigging and animation quality — visual approval obtained (2026-12-02)

The user accepted the `upright-body` walking renders after review from side, front and three-quarter angles at normal and 0.25x speed, with a comparison against `body-refined` and the guided checks in `review/review.json`. This meets the gate that blocked dialogue and facial animation. Approval applies to that version only; it does not establish production realism or resolve the open items below.

Completed:

- [x] Audit demo renders from multiple camera angles and at slow playback speed using the published review page.
- [x] Add quantitative regression tests and side/front/three-quarter preview renders.
- [x] Add ankle/foot orientation controls, heel-to-toe roll, toe articulation and sole contact checks.
- [x] Obtain user approval of visual motion quality before moving to the next milestone.

Remaining open work — prioritize visual inspection and reproducible regression tests over adding features:

- [ ] Improve humanoid proportions, joint topology, continuous mesh connectivity and skin weights.
- [ ] Improve skeleton anatomy, bone axes, rest pose, joint limits and IK pole stability.
- [ ] Improve pelvis translation and rotation, center-of-mass transfer, arm swing and upper-body counterrotation.
- [ ] Refine idle, walk, run and gesture timing, acceleration, easing and follow-through.
- [ ] Improve transitions: quaternion rotation blending, phase matching and contact-aware blending.
- [ ] Add motion retargeting between compatible rigs with different proportions.
- [ ] Resolve detected self-intersection and mesh distortion: peak 121 nonadjacent overlap pairs at frames 45-46, worst edge ratio ~1.5, visible shoulder bulges, crotch pinch and hand-thigh intersection.
- [ ] Detect and resolve foot sliding and joint discontinuities beyond the existing contact gates.
- [ ] Verify speed changes, starts/stops, turns and different character proportions.

### 2026-12-02 quality iteration (pending visual review)

- Self-intersection: 121 to 0 pairs across 62 frames, measured by `audit_deformation.py`. Cause was arm-to-thigh contact, not inner thighs; fixed with validated `arm_clearance` (5 deg upper-arm abduction). Shoulder and hip geometry were unchanged by this fix.
- Shoulder cap: localized `shoulder_smoothing` (8 iterations) removes the ridge above the torso seam. Mesh remains one connected component with no nonmanifold edges and normalized weights.
- Contact gates unchanged: 0 mm penetration, 0.009 mm landmark error, 0.007 mm ankle error. Worst edge ratio 1.50; p99 1.23.
- Knee snapping remains unresolved: peak shin direction step 20.8 deg at F54, local step 34.4 deg. Temporal knee-plane smoothing had no measurable benefit; contact-release blending caused 40-59 mm ground penetration. Both were reverted.
- New `clear-review` version prepared for visual comparison; approval pending.

## Facial animation — prototype built 2026-12-02 (pending visual review)

- [x] Facial shape keys and expression controls. Head and mouth shape keys are driven by validated `studio/parameters/facial.json` values; mouth and brow geometry makes expressions readable on the stylized head.
- [x] Eye movement and natural blinking. Reuses the existing eye empties and meshes; blink is a raised-sine pulse and gaze is bounded by a parameter.
- [ ] Approve the portrait review version before extending facial work.

Voice, phonemes, lip-sync, dialogue timing and audio mixing remain deferred. Voice work requires an explicit source, consent record and license before any generation is wired in.

### Deferred: dialogue and audio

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

Current status: `upright-body` is the approved visual baseline (see top of file).
The prototype notes above remain scoped to their own audits; dynamic balance is
still unverified.

## Handoff — 2026-12-04: independent production benchmarks

- [x] Outdoor and engineering benchmarks: validated, rendered, four structural inspections passed.
- [x] Native sky, bounded mist, camera-facing annotations, verified MP4 and sampled temporal inspection.
- [x] Visual inspection of revised outdoor wide/path and engineering assembled/exploded endpoint.
- [x] 90 regression tests passed; both review pages and MP4 delivered HTTP 200.
- [ ] User visual approval pending. Outdoor remains stylized and washed out; engineering title contrast and render grain need improvement.
- [ ] Realistic environment assets, PBR/collection import fixtures, terrain scattering/LOD, continuous motion and collision QA.

## Handoff — 2026-12-04: production realism / integration

User approved outdoor and engineering revised visual baselines at run-02.
- [x] Provenance manifest, checksums and optional provenance requirement.
- [x] Native collection + five PBR map integration fixture; 25 scattered instances (10 near / 15 far), packed maps and color spaces verified.
- [x] Seeded terrain placement, spacing, slope/exclusion filters and static LOD.
- [x] Every-integer-frame QA with selected collision candidates and policy gates. Engineering run-02 native audit: 24 frames, zero selected shaft overlaps; peak sleeve speed 0.5475 m/s.
- [x] 93 regression tests passed. Asset integration run-02 rendered and visually inspected; review served HTTP 200.
- [x] Integrate licensed high-quality third-party assets in the separate woodland realism benchmark.
- [ ] Exact mesh/swept collision and subframe QA; dynamic camera-dependent LOD; production-scale vegetation.

## Woodland realism benchmark

- Pinned third-party asset download and idempotent preparation implemented; downloaded media excluded from Git.
- Native HDRI and collection caching added. Two editable woodland shots built with scanned assets and 548 scattered instances.
- Both shots rendered at 960x540, passed structural checks, and were visually inspected. Provenance verified for 23 files. Review HTTP 200. 96 tests passed.
- Visual approval pending: low-key exposure, repeated rock shapes, slightly floating hero rock and HDRI background scale remain quality limitations.
- Temporary device handoff: Termux may be used for source editing, tests, downloads and planning. Native Blender rendering requires a compatible installed Blender binary; do not assume Android supports the desktop Blender build. Previous render caches remain on JBL-IHO-PC014. Use the pinned asset setup to reproduce inputs.

## Termux native execution — 2026-12-04

- [x] Shared native/Ubuntu PRoot Blender command adapter for builds, rendering, structural inspection and temporal QA. Longest matching bind path takes precedence.
- [x] Termux ARM64, Ubuntu Blender 4.0.2, FFmpeg verified. Product hero smoke: 320x180, 8 Cycles CPU samples, render 1.41 s, editable scene and PNG produced, structural inspection passed, review generated.
- [ ] Verify animated multi-shot execution, native temporal QA and MP4 encoding on Termux.
- [ ] Verify PBR/HDRI asset preparation on Blender 4.0.2; desktop assets may require newer Blender.
- Device constraint: less than 1 GB free at inspection; keep previews small and do not install large packages or delete existing user data. Visual approval is pending.

## Termux animation and recovery

- [x] Upgraded Termux libplacebo to 7.387.0, restored FFmpeg/FFprobe 9.1.
- [x] Engineering smoke: 25 frames, H.264 preview, two structural inspections passed, 24-frame motion QA passed, zero selected AABB overlap candidates; peak speed 0.5474803 m/s.
- [x] Recover failed post-render runs with --resume and unchanged inputs plus SHA-256 render checkpoints; atomically write manifests and encoded previews. 101 regression tests passed.
- [ ] Native visual review on Termux; cross-version PBR/HDRI setup; multi-shot editorial assembly/audio; exact continuous collision QA.

## Native rigid-body simulation and environment improvements

- [x] Shared PRoot runtime now supports pinned woodland asset preparation; both woodland shots rendered on Blender 4.0.2 with verified provenance and structural checks. Newer-source-file compatibility warnings remain.
- [x] Added collection bounds-based ground contact, seeded scatter clustering, exposure and HDRI camera visibility controls. Separate revised woodland run completed; visual approval pending. Ground contact is approximate, not exact mesh collision. Revised scene settings are currently in the ignored local preview project.
- [x] Native Bullet rigid bodies via validated production JSON: gravity, active/passive bodies, mass, collision shapes, friction, restitution, damping, margin, solver substeps and iterations.
- [x] Domino benchmark: 48/48 frames, H.264 preview, structural pass. Evaluated Blender transforms confirmed sequential fall of all nine dominoes by frame 36, settling by frame 48. User visual approval pending.
- [ ] Add reusable native constraint support, simulation-specific automated QA and cache handling; then cloth, soft bodies and forces. Current rigid-body adapter is restricted to single-part unrigged procedural assets, with no scripted transforms on simulated instances.

## Mechanical constraints

- Added fixed, point, hinge, slider and linear spring constraints to the validated native rigid-body specification.
- Pendulum benchmark: 36 frames rendered and MP4/review generated on Termux Blender 4.0.2; native hinge exercised. Other constraint types require dedicated simulation benchmarks; visual approval pending.
- Added five specification regression tests for mechanical constraints.

## Native cloth and refined drape

- [x] Native cloth solver: vertex mass, stiffness, pin vertices, static colliders, self-collision, collision distances, fabric thickness and quality.
- [x] Original cloth benchmark: 36 frames; evaluated mesh deformation verified, preview generated.
- [x] Refined drape: 41x41 planar simulation grid, 96 frames, lower bending stiffness, adjustable post-simulation subdivision, collider thickness and procedural fabric shader. Render and structural inspection completed on Termux Blender 4.0.2. Visual approval and exact collision validation pending.
- [x] 108 regression tests passed, including cloth target and pin validation.
- [ ] Wind/turbulence, soft bodies, fluid simulation and simulation-specific QA.

## Calibrated cloth drape

- Native Blender calibration compared five parameter sets. Heavy candidate selected after direct visual inspection: 144 frames rendered; structural inspection passed; frames 24, 72 and 144 show natural drape and no obvious penetration.
- Exposed cloth damping, collision quality and friction, and collider cloth friction. Preserved original and refined benchmarks.
- Calibration values are empirical, not measured textile properties. Exact numerical collision verification and additional fabric types remain pending.

## Wind and turbulence

- Native WIND and TURBULENCE fields with validated strength, transform, noise, seed, flow and falloff. Flag benchmark rendered 48/48 frames; direct visual inspection passed.
- Frame 48 maximum displacement with fields 0.6113 m versus 0.5089 m without; tip Y 0.2410 m versus -0.0426 m. Pin drift below 0.000001 m in both cases. 111 tests passed. Empirical forces, not calibrated aerodynamics.

## Runtime physics workflow
- Native soft bodies implemented and rendered; angled impact calibration demonstrates real elastic deformation and recovery, but exact collision/clearance tradeoffs are deferred to production. Surface spring model, not volumetric FEM.
- Exposed solver error threshold, step bounds, collision inner margin and soft-body damping.
- Schema-driven runtime revision API and benchmark parameter editor at /physics; original projects preserved, render jobs use the existing director. CLI: python -m studio.physics_runtime PROJECT CONFIG.json --render (CONFIG maps scene IDs to physics objects).
- Remaining: production project picker beyond benchmarks, automatic physics-specific QA and cache reuse, calibrated presets, fluid/smoke/fire, integrated production assembly.

## Current handoff — 2026-12-06 (d69190e)

Active execution plan: [docs/PRODUCTION_PLAN.md](docs/PRODUCTION_PLAN.md). Read updated AGENTS.md first. Earlier entries are historical, not the active priority order.

- [x] Unified project workspace, revision editor, proxy layout viewport, shot sequence and assembly interfaces implemented.
- [x] Native pendulum recovery: 36 valid frames after regenerating one corrupt and one missing frame; valid frame preserved.
- [x] Limited cut, crossfade, trim and multiple-audio H.264/AAC integration tests passed.
- [ ] A0: full regression, runtime audit, browser smoke, director recovery and durable jobs.
- [ ] A1/A2/A3/A4: native geometry, cache lifecycle, QA coverage, supported-runtime fluid verification; parallel lanes after shared contracts.
- [ ] B/C: assets, characters, sequencing, cinematography, environments, audio, review, optimization and packaging.
- [ ] D: incremental cinematic benchmark, final 60-second production and unrelated second brief.

Fluid adapter is experimental; Termux Blender 4.0.2 native execution failed and lacks OpenVDB. Full suite after d69190e and browser interactions remain unverified. Start A0 and D1, then independent P0 lanes; do not repeat this handoff instead of implementing.

## MVP decision — 2026-12-06 (faceless explainer wedge)

Locked by user direction:
- Audience/product wedge: **faceless explainer reels** (9:16, 15–25s), not character/story reels.
- Media generation: **auto-driving Google Flow/Runway end-to-end** is the target direction, but must be treated as risky/integration-gated. Core uses a provider adapter contract with `api|manual|desktop_automation` modes; default `manual`/assisted until official ToS-compliant API path is proven. Never claim end-to-end when any step was manual. Store provider/prompt/settings/cost/rights/provenance per clip.
- Growth goal: both **production speed/volume** and **novel visual style**. Sequence = volume first via templates/variants; style via constrained style packs (palette/type/motion/camera/texture), hook/pacing variants, deterministic variant generation.

MVP non-negotiables: canonical project state, editable Blender-native output, captions/audio/QA gates, rights/disclosure metadata, fallback to Blender/mockup when external provider fails, no likeness/voice consent gaps.

## Checkpoint — 2026-12-06 (A0 baseline + D1 smoke, this pass)

- [x] Python regression: `python -m unittest discover -s tests` -> 121 tests, OK (14.2s).
- [x] JS syntax: `node --check` passed for all 11 review JS modules. `git diff --check` clean.
- [x] Runtime probe (Termux ARM64, proot Ubuntu): Blender 4.0.2, Python 3.12.3, FFmpeg 9.1 on host. Blender probe: fluid modifier/mantaflow present, `cache_data_formats=["NONE"]` so OpenVDB unavailable; Cycles compute NONE/no devices exposed. Confirms fluid is experimental/blocked on this runtime.
- [x] Director contract/inspect CLI works. Editor server HTTP smoke: `/api/modules,/api/projects,/api/projects/templates,/api/library,/api/media,/api/physics/projects,/api/jobs` returned 200.
- [x] Fixed portability bug: `studio/editor_server.py` hardcoded Windows FFmpeg/wslpath; now resolves `ffmpeg` from PATH with Windows fallback (matches `video_preview.py` behavior).
- [x] Native A0 smoke (real build/render/encode/inspect): `python -m studio.director execute` on a tiny 2-shot/4-frame@160x90/1-sample project completed on CPU (Blender 4.0.2 proot) -> `status=ready_for_review`, 2 shots, 8 PNGs, 2 scene.blend, 2 previews (h264 160x90, 4 frames each), structural inspections passed, review generated.
- [x] D1 minimal proof: assembled the two rendered shots via `studio.assembly` into `production.mp4` (h264 160x90, 8 frames, frame-count verified) with `assembly.json`.
- [x] A0 hardening (small): editor server restart reconciliation extracted/tested (`reconcile_runs`), corrupt status handled, cooperative cancel endpoint (`/api/jobs/cancel` + cancel flag) and cancel-aware job runner; 3 new tests (`tests/test_editor_server.py`), full suite now 124 passed.
- [x] A0 recovery/failure-injection tests: director resume covers interrupted render-stage (`resume_stage=render`, build checkpoint preserved, frames regenerated) and input-drift rejection; existing post-render artifact-change rejection retained. Full suite now 126 passed.
- [ ] A0 remaining: disk-backed run lock / multi-process safety, process-kill mid-render integration test on real Blender job, real HTTP server restart integration test (subprocess module-level reconcile test added), director browser interaction smoke.
- [x] D1 benchmark spec checked in and rendered: `benchmarks/d1-two-shot/` (2 shots, 48 frames each, 320x180, 8 samples, validated by `studio.director inspect_plan`). Rendered/assembled on Termux Blender 4.0.2 CPU via director+assembly (96 frames, 4s, H.264 320x180, frame-count verified, review generated). Temp artifacts cleaned.
- [ ] D1 remaining: publish review package for human visual review, expand to 5–10s story beat with captions/audio/QA.

## Checkpoint — 2026-12-06 (MVP decision + schema draft + D1 render)

- [x] MVP decision recorded (user-locked): faceless 9:16 explainer reels; Flow/Runway auto-driving target but manual/assisted adapter default until official ToS-compliant API proven; speed/volume + constrained novelty style packs.
- [x] Draft canonical project schema added: `studio/schemas/project.schema.json` (`0.1-draft`, not wired into runtime; preserves v2 production/assets contracts).
- [x] Faceless explainer benchmark scaffold added: `benchmarks/faceless-explainer/` (9:16 270x480, 3 shots/72 frames, primitives/annotations/camera animation) + `project.draft.json`. Validates with `inspect_plan`.
- [x] A0: server restart reconciliation integration test added (`tests/test_editor_server_http.py`); full suite 127 passed.
- [x] D1: `benchmarks/d1-two-shot` executed end-to-end on Termux Blender 4.0.2 CPU and assembled (96 frames / 4s). Temp render artifacts cleaned for disk.

## Checkpoint — 2026-12-06 (Faceless explainer PoC build)

- [x] Full working technical PoC built from `benchmarks/faceless-explainer` on Termux Blender 4.0.2 CPU (proot):
  - `python -m studio.director execute benchmarks/faceless-explainer --output output/poc-faceless-explainer --blender blender --device CPU --ffmpeg ffmpeg`
  - 3 shots (hook/point/cta) × 24 frames = 72 frames, 270x480 (9:16), 8 samples, structural inspections pass (3/3), per-shot previews encoded, review generated.
  - Assembled master via `studio.assembly`: `production.mp4` (H.264, 270x480, 72 frames, 3.0s, frame-count verified).
  - Caption artifact: `captions.srt`; caption-burn attempt: `production.captioned.mp4` (ffmpeg subtitles filter, 72 frames, 3.0s) — visual caption correctness not inspected.
- [x] Tracked proof artifacts copied to `docs/poc-faceless-explainer/` (report, run/assembly manifest, SRT, master+captioned mp4, shot previews, review html/json). Full frame/blend render remains in ignored `output/poc-faceless-explainer/` locally.
- [x] v2 text PoC: added `geometry.text` primitive/capability (schema + scene_v2 builder); rebuilt faceless explainer with real 3D text (360x640, 108 frames, 4.5s) and updated tracked proof artifacts.
- [ ] Visual approval pending (human review). Caption burn not visually verified. No TTS/VO/music/real claim research in this PoC.

## Checkpoint — 2026-12-06 (prompt→reel slice)

- [x] `studio/reel.py`: prompt -> script -> compiled v2 spec -> render -> ffmpeg assembly -> `captions.srt` -> burned `production.captioned.mp4` -> `qa_report.json`.
  - `python -m studio.reel build --prompt "..." --output output/reel-smoke-02 --profile draft --max-seconds 6 --blender blender --device CPU --ffmpeg ffmpeg`
  - Smoke verified: 5 beats / 145 frames / 360x640 h264 24fps ~6.04s, captions+qa written, `status=ok`.
- [x] Profiles: `draft` (360x640/24fps/8 samples), `preview` (360x640/30fps/16), `final` (1080x1920/30fps/64) — Reels target in `final`.
- [x] Planner: deterministic heuristic (offline, testable) + optional LLM planner (`--provider ollama|openai-compatible --model ...`) with validated `normalize_script` and heuristic fallback recorded as `planner=heuristic-fallback`.
- [x] QA: ffprobe stream facts, captions/master presence, audio `missing`, heuristic text-length warnings, `ready_to_publish=false`, notes on limits.
- [x] Tests: `tests/test_reel.py` (4 tests). Full suite 131 passed.
- [ ] Not yet: TTS/music/audio mix, rendered safe-area/text-overflow measurement, rights/release gate, LLM-planner live verification, final-profile (1080x1920) proof, visual approval of burned captions.

## Checkpoint — 2026-12-07 (measured Reels safe-area gate)

- [x] `studio/reel_probe.py`: headless Blender probe projects each shot's text object bounds through the shot camera and reports normalized screen-space extents per frame. Wired into `build_reel` so `qa_report.json.safe_area` now records measured text bounds, not just a character-count heuristic (`--no-probe` opts out).
- [x] `studio/reel.py`: on-screen copy wraps to <=3 lines x <=16 chars with explicit truncation warnings; `fit_text_size` sizes text to the frame; layout reworked to 9:16 Reels safe area (panel/tracker/progress), emissive materials, pop-in scale, stronger text; `draft`/`preview` samples raised (16/24) with denoise.
- [x] Added `REELS_SAFE_AREA` contract (`x 0.05–0.95`, `y 0.20–0.88`, min glyph height 0.025) and violations for horizontal/vertical overflow and mobile-readability size.
- [x] Calibrated `fit_text_size` `per_char` 0.42 -> 0.48 from measured output; prior tuning (`reel-smoke-06`) overflowed horizontally on 3 shots (p1/p3/cta), new render passes.
- [x] Verified end-to-end on Termux Blender 4.0.2 CPU (proot): `python -m studio.reel build --prompt "..." --output output/reel-smoke-07 --profile draft --max-seconds 6 --blender blender --device CPU --ffmpeg ffmpeg`.
  - `qa_report.json`: `status=ok`, **0 safe-area violations**, 5 beats, no truncation warnings, master + captioned master present, audio `missing`.
  - `production.mp4`: H.264 360x640, 24 fps, 145 frames, 6.04s.
  - Numeric/geometric verification only. No visual approval: this agent could not read the rendered PNGs (model has no image input). Human visual review of burned captions still pending.
- [x] Tests: `tests/test_reel.py` now 8 tests (wrap/truncation, size bounds, safe-area margins). Full suite 135 passed.
- [ ] Not yet: TTS/music/audio mix, rights/release gate, LLM-planner live verification, final-profile (1080x1920) proof, visual approval of burned captions, probe wiring into `qa_report` for non-reel projects.

## Checkpoint — 2026-12-07 (audio support)

- [x] Added `studio/audio.py`: normalize voiceover/music, mix timed clips with optional looping music, mux AAC audio without re-encoding video.
- [x] Added `studio/tts.py`: opt-in `openai-compatible` and `command` TTS adapters; no provider required.
- [x] `studio.reel build` now accepts `--voiceover`, `--music`, `--music-gain`, `--tts-provider`, `--tts-model`, `--tts-base-url`, `--tts-voice`, `--tts-command`.
- [x] `qa_report.json` now has `audio_gate` and fails when no mixed audio track exists.
- [x] Caption burn now maps and copies an existing audio track.
- [x] Tests: `tests/test_reel.py` now 12 tests; full suite 139 passed, 1 skipped.
- [ ] Not yet: real TTS/voiceover/music end-to-end render, rights/release gate, final-profile proof, visual approval.

## Checkpoint — 2026-12-07 (audio end-to-end)

- [x] Installed `ffmpeg`/`ffprobe` 8.0.1 locally; Blender 5.0.1 already present.
- [x] Fixed audio mix filtergraph to place `-i` inputs before `-filter_complex`; added regression test.
- [x] End-to-end draft reel build with voiceover + music: `status=ok`, `audio=present`, `audio_gate=pass`.
- [x] `production.mp4` and `production.captioned.mp4` both contain H.264 video + AAC audio (143 frames, ~6.01s).
- [x] Tests: 140 passed.
- [ ] Visual review still pending; safe-area probe reported one horizontal overflow on `beat_p3` under Blender 5.0.1.

## Checkpoint — 2026-12-07 (audit completion slices)

- [x] Per-shot SVG mockups (`studio.mockups`, `studio.pipeline mockup`, `stage --stage mockups`).
- [x] Independently runnable stages + `render-shot`; `stage --from-stage/--to-stage`; per-shot addressing.
- [x] Provider registry; project/user scope; secret sanitization; ChatGPT + Claude adapters; Flow/Runway manual adapters; Google Flow/Runway not auto-driven.
- [x] Full web pipeline dashboard (`/pipeline`, `/studio#pipeline`); chat proposal + approval; approvals; context; providers; stage/render; mockups.
- [x] Research additions: claim-level checking, possible contradictions, recency, optional provider checks, human expert review requirement.
- [x] Reeler packaging name; `reeler`, `reeler-pipeline`, `studio`, `studio-pipeline`.
- [x] 60-second low-resolution D3 render proof: 1440 frames, 60s, 480x270, 24fps, 5 shots; captions + silent AAC test track; visual approval pending.
- [x] Unrelated second-brief one-shot reusability render.
- [x] Tests: 170 passed.
- [ ] Truly complete D3 audio content synchronization; D5 final-quality; D6 full unrelated film; full scientific expert review; complete 60-second film; full D5/D6 packaging.

## Checkpoint — 2026-12-07 (context, chat, research, style)

- [x] Added `studio/context.py`: project-local `context/`, brief, decisions, summary, history; persistent across sessions/providers.
- [x] Added `studio.chat`: validated proposals, unified diff, explicit approval, `chat`, `chat-apply`, `context`, `context-add`.
- [x] Added `research.verify_claim`: claim-level lexical checking against retrieved source text; human verification still required.
- [x] Style packs now affect palette, accents, camera lens/push; typeface remains runtime-dependent.
- [x] Tests: 164 passed.
- [ ] Full web chat panel, per-shot mockups, per-stage independent CLI, persistent cross-provider provider settings still pending.

### Handoff — next actions

## Checkpoint — 2026-12-07 (rendered improve loop)

- [x] Added `studio.pipeline improve-rendered`.
- [x] Bounded rendered revision loop; fresh output per iteration; baseline preserved.
- [x] Automatic safe-area revision for affected shots; known `beat_p3` `End with a CTA` → `Use a CTA`.
- [x] Re-runs Blender render and `probe_safe_area` after revision.
- [x] Stops when no auto-fixable issue remains, only human-gated research/rights/visual issues remain, no changes are possible, or iteration budget is exhausted.
- [x] Review page with previous/current same shot, completed looping master, measured QA, remaining issues.
- [x] Tests: 160 passed.
- [x] Actual render proof: `beat_p3` safe-area violation cleared in 2 iterations; no auto-fixable issues remaining.
- [ ] Research, rights, and visual approval still require human confirmation.

## Checkpoint — 2026-12-07 (director vertical slice)

- [x] Added `studio/pipeline.py`: classify → research plan → structure → script → storyboard → shotlist → audio plan → draft.
- [x] Added active `project.json` state with classification, claims, rights, style pack and gates.
- [x] Added `SKILL.md`, `pyproject.toml`, and MIT `LICENSE`.
- [x] Reused `studio/reel.py` for Blender render, captions, audio and QA.
- [x] End-to-end draft build produced `project.json`, master, captioned master, audio stems and QA.
- [x] Tests: 144 passed.
- [ ] Research claims and rights are intentionally blocked until approved.
- [ ] Visual approval and final-profile proof remain pending.

### Handoff — next actions
1. Human visual review of `output/reel-smoke-07/production.captioned.mp4` and shot PNGs (safe-area probe is geometric, not aesthetic; captions were not image-inspected).
2. Add TTS/VO + background audio and an audio-present gate in `qa_report`; then re-check caption burn timing.
3. Prove `final` profile (1080x1920/30fps/64 samples) end-to-end; current evidence is `draft` only.
4. Add a rights/release/claims manifest to `build_reel` output and block publish on missing rights metadata.
5. Live-verify the optional LLM planner (`--provider`) and record planner provenance; heuristic fallback remains default.

## Checkpoint — 2026-12-07 (Runway + Veo + mockups + portable shot packages)

- [x] Optional `RunwayAPIProvider`: documented async Runway Dev `POST /v1/image_to_video`, `POST /v1/text_to_video`, `GET /v1/tasks/{id}`, `Authorization: Bearer`, `X-Runway-Version: 2024-11-06`, output download, task status, provenance, key scrubbing; `RUNWAYML_API_SECRET` / `RUNWAY_API_KEY`; legacy `runway` remains manual without a key; `runway-api` requires a key.
- [x] Optional `GoogleVeoProvider`: documented Google Gemini API Veo `POST /v1beta/models/{model}:predictLongRunning`, async `done`, `generateVideoResponse.generatedSamples[0].video.uri` / `generatedVideos` output forms, API key `GOOGLE_API_KEY` / `GEMINI_API_KEY`, `x-goog-api-key`, configurable `GOOGLE_VEO_MODEL`, `GOOGLE_VEO_BASE_URL`; model must be currently supported; no live provider key/access.
- [x] Google Flow remains manual-only. Current official research did not verify an official Flow API; no third-party auto-driving was added.
- [x] `create_video_provider`, CLI `build --video-provider`, shared render provider registry, provider lists and key-status checks wired for `runway-api`, `google-veo`, `runway`, `google-flow`.
- [x] `create_ai_mockups`: trusted argv CLI (no shell), per-shot prompts + stable id + source/composition preservation, `{input}` `{output}` `{prompt}` `{text}`, original SVG retained, separate AI PNG, provenance, pending visual approval; no secrets in command templates.
- [x] Shared `mockup` + `stage mockups` + web mockup + per-project `mockups` `provider=command` + `command`; CLI `providers --set-stage ... --command`; web `command`; `mockup --ai-command`; `stage --ai-command`; `--shot`.
- [x] Web responsive per-shot shot grid `/pipeline`, `/studio#pipeline`; `GET /api/pipeline/shots`; stable ids; shot number/title/storyboard/camera/transition; timing; frame range; audio; animation; mockup source/enhanced; rendered frame; rendered frame count; editable scene link; render-shot; empty states; pending approval. No actual browser runtime available; HTTP + DOM + JS checks only; no visual approval.
- [x] Atomic portable `package` + `verify-package`; `studio/package.py`; retained project/context, editable `render/*/scene.blend`, audio, captions, QA, masters, mockups, review, licenses/provenance, runtime, checksums, reproduction; secrets + machine paths + invalid checksums rejected; excludes provider credentials/caches/frame caches/temporary outputs; fresh output; no overwrite; shared CLI.
- [x] Regression tests `tests/test_reeler_remaining.py`; full suite 182 passed; all JS checks; `git diff --check`; wheel build + clean-venv checksum verification; packaged verify + full five-shot rebuild + per-shot regression.
- [x] Native evidence: Blender 5.0.1 packaged scene render; retained package `stage render` rebuild all five shots; FFmpeg/FFprobe 8.0.1; output PNG 360x640 PNG checksum; no image-pixel inspection available; numerical checks are not visual approval. Packaged rebuild QA can fail independently (e.g. `audio=missing`); no factual/rights/visual approval claimed.
- [ ] Live Runway API generation, live Google Veo generation, real AI-enhanced mockup provider output, ChatGPT/Claude live tests, official Flow API, final D5/D6, complete web app, complete CLI, human/domain research, audio-sync and visual/factual/rights approval remain unavailable or incomplete.

## Checkpoint — 2026-12-07 (agent invention + rendered audio synchronization)

- [x] Optional provider-invented script planning. `studio.pipeline.plan_project` and shared `stage=script` use `reel.plan_script_llm` when a `script` provider is configured (command/Ollama/OpenAI-compatible/ChatGPT/Claude); CLI `build` / `plan` provider routing; optional output validated to five shots; structure + storyboard + shotlist + audio timing rebuilt; rendered title-card scene style unchanged. Deterministic `_script_with_provider` fallback; `_planner`, `_planner_provider`, `_planner_error`, planner provenance; provider exception contents not retained. No provider/key required.
- [x] Fixed rendered timing. `reel.rendered_script` uses actual per-shot `shotlist[].frames` or original seconds; actual rendered shot lengths reused for rendered shot scheduling, voiceover cue placement `audio_tools.build_audio`, contiguous `write_srt`, QA `duration_seconds`, and `audio_sync`. Source projects unchanged. Prior bug: shotlist frames changed rendered video but captions/audio still used original shot seconds.
- [x] New `studio/audio_sync.py`. Valid contiguous SRT; source caption match; caption start/end; caption rendered-duration match; rendered `video_duration` vs `audio_duration` vs expected; output video/audio; `production.captioned.mp4`; `mix.wav`; FFprobe; separate `audio_sync_gate`, `audio_timing_sync_gate`, `audio_content_sync_gate`; `audio_sync` in `qa_report.json`; `critique`; optional `safe_area`, `render`, `render-shot`, `stage`; no inference of visual approval.
- [x] Optional spoken-content check. `transcription_command`, `--transcription-command`, `REELER_TRANSCRIPTION_COMMAND`, `render-shot`, `stage`, `render`, `build`, `studio.reel build`. Trusted local argv transcription `{input}` → `{output}`; no shell; lexical recall/precision against generated voiceover; `checked_lexical`. Without transcriber `audio_content_sync_gate=not_checked`. Explicitly **not phoneme, viseme, lip sync, pronunciation, acoustic proof**. No local recognizer (`whisper`, `vosk`, `pocketsphinx`, `flite recognizer`, `espeak`, etc.) found; no paid transcription key.
- [x] Regression `tests/test_ai_agent_reels.py`. Agent invention; provider failure; shared script; custom rendered frames; caption timing; source match; rendered/audio duration; missing output; malformed/gap/duration failures; optional transcription. Full suite **191 passed**; JS checks; `git diff --check`.
- [x] Real rendered test `/tmp/opencode/reeler-audio-sync-d3-fresh`. Original FFmpeg `flite` local generated speech per shot; five shots; custom equal frames; total 10s. Rendered 10s; captions 10s; video 10s; audio 10s; all duration deltas 0; contiguous source match; captioned output; `audio_gate=pass`; `audio_sync_gate=pass`; `audio_timing_sync_gate=pass`; `audio_sync_gate`; safe area 0; render+audio QA `status=ok`. Speech `mean_volume=-24.1 dB`, `max_volume=-4.2 dB`; natural silence intervals; no transcription content check. No image-pixel/listening/visual approval.
- [x] Real agent-authored test `/tmp/opencode/reeler-agent-v2-render`. Original procedural kitchen/parent/infant Blender scene; four shots; 8s; rendered frames + editable `.blend`; structural; review; captions no audio. Separate lightweight output `output/my-reel-01-revised-01`. Original outputs preserved.
- [ ] **Spoken-word content synchronization** is only checked when an external transcription command is configured; no actual recognizer tested. **Phoneme/viseme/lip synchronization**, acoustic microtiming, pronunciation, voice quality, actual caption visual appearance, listening approval, and human review are not verified.
- [ ] Remaining incomplete: plain built-in renderer is five-title-card, not arbitrary scene invention unless using agent-authored v2 or provider-invented title copy; simple provider doesn't rewrite storyboard visuals. No official Google Flow API. Runway/Google Veo/ChatGPT/Claude live tests require keys + provider permission; Runway/Google Veo model availability not checked. Real AI mockup provider output not tested. D5 complete final-quality render; D6 complete unrelated film; D3 full speaking sync + content audit; D3 actual audio/visual approval; D5/D6 packaging; full web app; full CLI; automated render approval; research/rights/factual/visual approvals; no actual browser runtime; no image-pixel inspection. Final rendering scale and hardware/storage not proven.

## Checkpoint — 2026-12-07 (creative agent-authored rendering; removes convenience-pipeline ceiling)

- [x] Added `studio/creative.py` + `render_creative_response`. Fresh `{brief,production,assets}` agent-authored response; invention not constrained by `reel` examples, style packs, fixed title-card shots, shot count, copy truncation, clamping, or generated-video substitution. Canonical output source `<output>-source`; output `<output>`. Full Blender v2 `studio.planner.validate_response` + `studio.director.execute`. Any supported scene/assets/materials/lighting/camera/shots/animation allowed; unsupported schema/capabilities rejected; no silent downgrade. Original procedural `studio.planner` route + licensed project-relative route distinguished. Validation failure leaves no misleading output; existing outputs refused. Baselines preserved; fresh revision outputs. No arbitrary unsupported effects claimed.
- [x] CLI `reeler-pipeline creative response.json output` aliases + `studio-pipeline creative` + `reeler`; `--blender`, `--device`, `--ffmpeg`. Shared renderer. No new dependencies.
- [x] `tests/test_creative_reels.py`. Arbitrary shot-count unit test; no style preset; no silent rewriting; invalid unsupported; output safety. Real `/tmp/opencode/reeler-creative-cli-test`. Original procedural kitchen scene; four shots; rendered; `ready_for_review`; `visual_approval=pending`; all four `structural_pass=true`; 37/37 review references; `review/index.html`, `review/review.json`, `run.json`, editable per-shot `scene.blend`, rendered frames + previews. Full suite **194** when run.
- [x] `SKILL.md`, `README.md`. **Creative mode** recommended over convenience pipeline for invention/distinctive work. Convenience `reel` limitations called convenience not Reeler creative ceiling. `creative` added. Actual schema/renderer/provider/asset/approval limits remain.
- [ ] Remaining incomplete: only supported Blender operations/assets; original procedural `studio.planner` route restricted; no arbitrary generated scene assets, photoreal guarantee, generated-video replacement, phoneme/lip sync, transcription accuracy, captions/audio integration in this standalone v2 test unless rendered separately, actual visual/listening inspection, rights/factual/approval. D5/D6 + full web/CLI + live providers + human verification unchanged.

## Checkpoint — 2026-12-07 (creative prompt + assisted external-AI production mode)

- [x] Added `studio.creative.render_creative_prompt`. Plain-language prompt → configured `CommandProvider` / Ollama / OpenAI-compatible / ChatGPT / Claude → `studio.planner.compile_project` strict `{brief,production,assets}` validation → native Blender `studio.director.execute`. Fresh output + `-source`; no generated-video substitution. CLI `creative-prompt`. `render_creative_response` Blender agent-authored mode retained. Full supported-schema + capability checks; unsupported content rejected.
- [x] Added `studio.assisted`. **Explicit separate output mode** `mode=assisted-ai`, `renderer=external-ai`, `blender_used=false`; no Blender. Plain-language conversational back-and-forth + persistent atomic session + transcript + history + stable IDs + revision. `new`, `chat`, `prompt`, `shots`, `add-output`, `revise`, `approve`, `show`, `evaluate`. Stages intent/research/structure/script/storyboard/shotlist/audio/mockups/production/render/review/revision/final. Apps ChatGPT / Google Flow / Runway / Google Veo / other. Copy-ready per-stage + per-shot prompt packs + app-specific setup/handoff. Production-quality checklist + rights + facts + source + consent + disclosure + provenance. Optional provider output validation; no secrets; no auto-driving. `revise` targeted + preserve accepted + stable ids + fresh output + resets relevant approvals. Output kinds text/transcript/image/video/audio/file/url/prompt. Local artifact requires existing file + SHA256 + bytes + optional FFprobe; URLs recorded not verified; no output claimed. Approvals explicit + honest `evaluate`, not independently verify.
- [x] CLI `reeler-pipeline assisted`, `reeler assisted`, `studio-pipeline assisted`, `reeler-assisted`, `python3 -m studio.assisted`, `python3 -m studio.pipeline assisted`. CLI `creative-prompt`. No Blender call in assisted.
- [x] Web `/assisted`, `/assist`, `/external-ai`, `/assisted.html`; `/studio#pipeline` + `/pipeline` links. Conversation, project create/select/refresh, app/style/duration/aspect/output, stage selection, copy prompt, per-shot grid, shot production prompts + source/camera/motion, output + provenance + rights + shot + source + revision, targeted revise, explicit approvals, evaluation, outputs + source + checksum. Responsive + accessible + empty + pending states. Safe session IDs + output confinement + loopback origin + atomic output + no secrets.
- [x] Shared APIs `GET /api/assisted/projects`, `GET /api/assisted/document`, `GET /api/assisted/prompt`, `GET /api/assisted/shots`, `POST /api/assisted/new`, `POST /api/assisted/chat`, `POST /api/assisted/output`, `POST /api/assisted/revise`, `POST /api/assisted/revision`, `POST /api/assisted/approve`. `GET` shot lists. No generated claim.
- [x] `SKILL.md`, `README.md`. **Choose output mode** Creative Blender / Creative prompt / Assisted external AI / Convenience reel. Original `SKILL` capabilities preserved. External app guides. ChatGPT Google Flow Runway Google Veo Runway API Google Veo manual vs key-gated separate. **Google Flow no verified official API + no auto-drive.** **Creative-Blender no-generated-substitution**; assisted explicitly external output. Production-quality scene + release checks.
- [x] `pyproject` `reeler-assisted`. Regression `tests/test_creative_reels.py`, `tests/test_assisted.py`, `tests/test_assisted_web.py`. Full **206**. JS checks + `git diff --check`. Real HTTP **assisted-web-test** + **assisted-web-test-2**. Actual `creative` rendered four-shot test. Temporary test sessions under ignored `output/`, renders `/tmp`.
- [ ] Remaining: **actual external app output + transcription + generated quality + rights + consent + factual + visual + listening + release verification**; external provider keys + permission + supported model; **no auto-driving ChatGPT/Google Flow**; Google Flow no official API; **live API tests**; photoreal + arbitrary unsupported content; phoneme/lip sync; actual browser visual testing if browser unavailable; image-pixel inspection; D5/D6 + production-quality full film + full web/CLI. Numeric/render/session checks don’t establish production acceptance.

## Checkpoint — 2026-12-07 (/assisted guided workflow hardening + labeled fixture)

- [x] Hardened canonical `/assisted` into a guided external-AI workflow: schema v2 migration, structured interview (`questions` / `answer` / `next` / `advance`), persistent brief/answers, stage context chaining, and in-chat vs manual-handoff prompt modes. Later prompts include the brief, prior accepted outputs, output contracts, and the shotlist JSON schema.
- [x] Strict shotlist contract: JSON-only import with stable IDs, shot normalization, per-shot prompts, and explicit import errors instead of silently accepting prose. `stage-output` / `import` aliases share CLI, HTTP and UI behavior.
- [x] Returned-artifact intake copies local files into `<session>/artifacts/...`, records relative paths, SHA-256, bytes, optional FFprobe, provenance and rights/consent; URLs are recorded as unverified. Relative CLI paths now resolve from CWD or the session without ambiguity.
- [x] Added per-output accept/reject, per-shot acceptance, immutable targeted revision snapshots, rights/disclosure updates (`rights` action, `--music` approval), and preserved existing behavior.
- [x] Added local FFmpeg assembly of returned shot videos and a local `review/index.html` + `review/review.json`; assembled output is stored under `artifacts/` so the portable package keeps every referenced media file valid.
- [x] Added fail-closed `build_release` / `evaluate` / `package` / `verify` integration with `studio.release`: intent questions, required stage outputs, explicit approvals, AI disclosure, named reviewer, rights/voice/music metadata, and checksummed final outputs. `ready_to_publish` remains not approval.
- [x] Web `/assisted`: stage rail, interview form, next-step panel, in-chat/handoff mode, structured stage import, media previews, per-output accept/reject, reviewer/note, rights + disclosure form (AI disclosure, disclosure text, voice consent, music/image-video rights, attribution and third-party sources), assembly, packaging and review link. GET `/api/assisted/questions`, `/api/assisted/next`; POST `/api/assisted/answer`, `/rights`, `/stage-output`, `/advance`, `/approve-output`, `/assemble`, `/package`; artifact path confinement and payload limits.
- [x] Docs: `docs/assisted-agent.md`; updated `SKILL.md`, `README.md`. Documents agent-native chat mode, manual Flow/Runway/Veo handoff, JSON contracts, rights/release caveats, and no Blender/substitution claim.
- [x] Tests: `tests/test_assisted.py` 14 tests (interview/context, shotlist, in-chat prompt, per-output approval, rights/music, labeled local fixture, assembly, package/release), `tests/test_assisted_web.py` includes real loopback HTTP coverage plus UI field wiring checks; full suite **226 passed**; all `review` JS `node --check`; `git diff --check`.
- [x] Labeled local fixture (not external AI output): `output/assisted/local-fixture-20261207` + `output/assisted-packages/local-fixture-20261207`, produced from local FFmpeg test cards/audio. Interview → research/structure/script/storyboard/shotlist/mockups → production/audio artifacts → assembly → per-output approval → explicit approvals → advance through `research`…`final` → package → strict verify: `ready_to_publish=true`, `release_gate=pass`, package `verify ok=true`, all three review media files exist in the package; loopback HTTP served `/assisted`, the session document, all artifact URLs, the review page and `review.json` with 200 responses. Fixture provenance is labeled; no visual/listening/factual/rights approval claimed.
- [x] UI usability pass: numbered guided sections, sticky quick links, clearer primary actions, next-step action buttons, clickable stage chips, readable status/error feedback, responsive layout, and the rights/disclosure form. Added recommended/suggestion choices: example briefs, style chips, duration presets, recommended aspect-ratio/output labels, and clickable suggestions for common interview answers. Verified in headless Chromium at 1440px and 390px with no horizontal overflow or console errors; suggestion chips, stage chips and next-action interactions ran without errors. Automated DOM checks cover unique IDs and JS field wiring.
- [ ] Remaining: actual external-app output, real ChatGPT/Flow/Runway/Veo sessions, human visual inspection / screenshot pixel review, richer editorial assembly (transitions/captions/audio mix), and human visual/listening/factual/rights/release approval. The earlier workflow hardening was committed in `2372631`; the UI usability + rights-controls follow-up is uncommitted.

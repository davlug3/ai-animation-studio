# Reeler development progress

## 2026-12-08 — Wave 1 foundation
Baseline: `48f70036799909ec5f0ac560b021b161dfb3a214`. Work is isolated on `wave-1-foundation`; main is unchanged.
Status vocabulary: planned, implemented, verified, accepted, blocked. Implementation is not verification.

| Work item | Status | Evidence / next action |
|---|---|---|
| CORE-01 inventory | implemented | Existing README, production plan, source tree and TODO reviewed. Historical 244 tests reported; initial Wave 1 regression CI passed (run 48075484490). |
| CORE-02 shared contracts | implemented | studio/production_contracts.py; tests/test_production_contracts.py. Standalone contract, not wired into existing engines. |
| CORE-03/04 service/API extraction | planned | Preserve assisted and editor APIs; extract behind compatibility adapters after baseline. |
| CORE-05 SQLite persistence | partial | Standalone SQLite job repository implemented with schema v1; project migration pending. |
| CORE-06 durable jobs | partial | Transactional claim, attempt leases, cancellation state, expiry recovery and dependency gating implemented; worker/engine wiring pending. |
| CORE-07/08 dependency and progress | planned | Transactional job event log implemented; event streaming and cache fingerprints pending. |
| CORE-09/10/11 CLI, diagnostics, secrets | planned | Retain existing entry points and settings until tested. |
| CORE-12 CI | implemented | Initial Python and frontend regression workflow passed (run 48075484490). |
| CORE-13 schema evolution | partial | Versioned production contract; migration and compatibility tests pending. |
| UI shell, asset registry, editorial integration | planned | See ARCHITECTURE.md; existing interfaces untouched. |
| Native benchmark and browser verification | blocked | User explicitly deferred native/local/browser verification until Local Commander becomes available. |

Next: verify new CI, extract services with parity tests and wire worker adapters. Native/local gates deferred, not waived. No visual or provider acceptance claimed.

### Batch 2 — durable state
Implemented studio/job_store.py and tests/test_job_store.py. Tests cover restart, dependency gating, concurrent claims, atomic rollback, expiry and cancellation. Fresh CI for this batch pending; initial batch CI succeeded. Expiry fails closed rather than re-running potentially active workers. No actual subprocess cancellation, artifact verification, retry or production integration claimed.

### Batch 3 — service boundaries and contracts
- Batch 2 regression CI passed: run 48078034261.
- Extracted assisted artifact helpers to studio/artifact_service.py, retaining compatibility aliases.
- Mounted read-only durable status/event routes via studio/job_api.py without changing legacy endpoints.
- Added trusted callback worker with lease heartbeats and cooperative cancellation; real engine handlers, process termination and verified artifact commit pending.
- Added standalone asset and rational-FPS editorial contracts and worker/API/timeline tests; no legacy migration yet.
- Local native/browser checks remain deferred. Batch 3 CI pending. Next: project persistence, real worker adapters, compatibility fixtures and frontend shell integration.

### Batch 4 — project and execution integration foundations
- Batch 3 CI passed: run 48078594574.
- Added separate SQLite immutable project revisions, optimistic head checks, shared submission/query service and read-only legacy snapshot adapter. No legacy data migrated.
- Added explicit-input fingerprint and confined artifact checksum verification; no cache reuse yet.
- Added native director callback adapter and external returned-artifact verifier; native execution not run; provider API submission not wired. No worker daemon or forced subprocess cancellation.
- Added React workspace navigation linking existing studio/native/assisted pages; not a unified editor. Generated frontend assets require a build; source only changed.
- Added regression/integration fixtures, including concurrent revision saves and fake native execution. Batch 4 CI pending. Local/native/browser checks deferred.
- Next: validated snapshot materialization, worker registration, job submission/control API, cache manifests and frontend integration.

### Batch 5 — explicit native runtime integration
- Implemented validated, content-addressed native input snapshots using director inspection, pinned hashes and post-copy verification. Source edits do not mutate saved revisions.
- Connected project revisions, job submission and trusted native worker through an explicit local CLI (studio.production_runtime); no daemon or implicit execution. External provider submission, durable artifact publication and cache reuse remain pending.
- Added mocked end-to-end test covering import, source modification, submission, worker completion and snapshot corruption rejection. Batch 4 CI was in progress at last check; batch 5 CI pending. Native/browser verification deferred.
- Next: durable result manifests, job control UI/API and provider execution with explicit approval, budgets and verified output contracts.

### Batch 6 — durable results and hosted execution
- Batch 5 regression CI passed (48079950969). Added additive job schema v2 with attempt-fenced result registration, explicit reconciled retry, job listing, verified cache manifest helper, native result registration, job control routes and React polling/cancel panel source.
- Added GitHub-hosted CPU Blender/FFmpeg runtime smoke and Chromium browser smoke with uploaded evidence. Both are pending actual execution; no GPU, visual acceptance or live provider claim. Local Commander remains deferred only for host-specific verification.
- Cache helper is not automatically used for render reuse; provider submission and hard resource/cost budgets remain pending. Cancellation is cooperative, not process termination. Next: inspect CI failures, integrate provider execution and budgets, validate real artifact evidence.

### Batch 7 — hosted evidence and provider preflight
- Batch 6 regression passed (48081538730). Native smoke run 48081538812 failed after rendering. Downloaded artifact 16177163570: native run ready_for_review, both structural inspections passed without issues, all six checkpoint hashes independently matched, both previews present. Failure likely caused by access-time comparison in artifact integrity; fixed to compare file identity, size, modification and change timestamps, with regression test. Native-only exception logging added. Re-run required to confirm root cause.
- Added execution budget preflight and opt-in ProviderWorker accepting trusted registered providers and explicit request approval; mocked test covers rejection and sanitized result. No provider calls made. Cost estimate cap is not a billing guarantee; timeout is provider-configured, not a hard process deadline; byte limit checked after download. Runtime registration, provider cancellation, cumulative cost ledger and hard resource limits remain pending.
- Browser smoke status was not yet terminal at last check. Local/GPU/live provider verification still deferred.

### Batch 8 — verified hosted execution and bounded workers
- Batch 7 regression (48083212899) and native/browser runtime smoke (48083212871) both passed. Native completion and artifact checks now verified in hosted CPU environment.
- Added POSIX process-group supervisor with deadline and cancellation; native adapter uses it by default, preserving injected test executor. Windows bounded execution remains unsupported; legacy path unchanged.
- Added transactional per-project estimated-cost reservation ledger and explicit external Runtime submission/worker methods using trusted provider registry and authorization callback. Reservations persist after failure, retries or restart. Tests cover concurrent authorization, deadline and mocked external execution.
- Batch 8 CI pending. No live provider calls made. Actual billing reconciliation, remote provider cancellation, hard disk/memory limits and automatic cache reuse remain pending. Local/GPU validation deferred.

### Batch 9 — verified native cache integration
- Added opt-in native cache with trusted runtime identity and inspected input hashes; restores independent copies of verified media into fresh attempt directories. Corrupted entries miss; cached results remain pending approval. No provider output or old approval/run manifest is reused.
- Added cache restore/invalidation/corruption unit tests. Runtime CLI exposes --cache-identity. Default remains uncached; operators must provide a complete runtime identity. Cache-hit results contain media only, not fresh inspection or review pages; full cache acceptance is pending.
- Batch 8 workflows at last check: Regression in_progress/pending (48084685578); Runtime smoke completed/success (48084685635). Batch 9 CI pending. Provider billing reconciliation, remote cancellation, hard storage/memory limits and full frontend integration remain pending.

### Batch 10 — billing, managed providers and resource controls
- Batch 9 regression passed (48085161102); runtime smoke pending at initial check. Added immutable operator-entered actual billing settlements, persistent remote operation identifiers, managed Runway/Veo polling cancellation and streaming download caps. Remote operation cancellation itself is not implemented; reconcile provider-side before retry. No paid calls made.
- Added optional POSIX per-process address-space and per-file size limits, CLI flags, retry and artifact manifest UI, direct GET private storage guard, tests and WAVE1_AUDIT.md. Aggregate quotas, full visual review, HEAD/static-route hardening and live provider verification remain open. Batch 10 CI pending; no merge.

### Batch 11 — resource regression and media review
- Batch 10 regression 48086027626 failed one of 271 tests (buffered file write did not explicitly flush); frontend passed, Python 3.13 canceled by matrix. Corrected test to explicitly flush. Rerun required.
- Added GET/HEAD static fallback guard using resolved filesystem path, registered checksum-verified passive media route and frontend artifact links; added tests for incomplete, tampered and unregistered artifacts. Browser media playback and full security audit still pending. No remote paid calls. Batch 11 CI pending.

### Batch 12 — streaming, project submission and aggregate monitoring
- Added single-range passive media streaming and HEAD support, disabled static directory listings, native project listing and queue submission in React monitor. Added range tests.
- Added optional Linux process-group RSS and output-directory size watchdogs with runtime CLI flags. Sampling can overshoot; hard aggregate quotas still require cgroups/filesystem quotas. Added directory accounting test.
- Added explicit recorded-operation cancellation service using trusted adapter capability, retaining cost reservations until reconciliation. Built-in provider cancel endpoints are not implemented or verified; mock test only. Live paid testing deferred.
- Batch 11 workflow status at check: Runtime smoke in_progress/pending; Regression in_progress/pending. Batch 12 CI pending. Full project editing and final acceptance remain open.

### Wave 1 baseline checkpoint (batch 13)
- Verified batch 12 commit ee9d42e: regression 48087278260 passed Python 3.11 (275 tests), Python 3.13 and frontend; runtime smoke 48087278160 passed native and browser jobs.
- Final targeted audit improved cancellation polling and verifies the opened review media descriptor before streaming. Batch 13 requires CI. Freeze additional foundation features; Wave 2 can proceed on a dependent branch, not a release certification or merge.
- Deferred release gates: built-in provider remote cancellation/live billing, hard aggregate OS isolation, GPU/Windows, full visual acceptance, comprehensive security testing. See WAVE1_AUDIT.md and WAVE2_PLAN.md.

### Wave 2 — integrated workspace implementation pass
- Added unified React workspace at / and /workspace, preserving /studio, /pipeline and /assisted. Native source import, immutable revision browsing, validated scene/camera/light/render edits, queue submission, job monitor, shot sequence and verified media preview are wired to real APIs. Added responsive layout and loading/error/empty states.
- Added workspace API tests and expanded Chromium smoke to import, edit, save and queue a native project on mobile and desktop. Runtime workflow now runs on wave-2-workspace. CI pending. No live 3D viewport, full timeline editing, generic parameter registry integration, visual approval/comparison or unified hybrid editing yet. No paid requests. Main unchanged.

### Wave 2 — integrated extensions
- Added interactive projected 3D position-proxy layout with orbit/elevation/zoom and object translation, server-defined render control fields, shot reordering and frame-duration edits, comparison pinning and append-only visual review decisions, assisted/hybrid project links with pinned native revision. Added tests for links, review evidence and field definitions. CI pending.
- Not full evaluated geometry, rotation/scale gizmos, full nonlinear editing, generic legacy parameter integration or unified hybrid execution. Visual review history exists via API; UI records decisions but does not yet display history. Assisted links refer to mutable legacy sessions. No paid calls. Main unchanged.

### Wave 2 verification correction
- Runtime smoke 48092241484: native passed, browser failed locating exact Source label; frontend build passed in regression 48092241686, Python jobs pending at check. Added explicit accessible labels, stronger browser assertions, visible persisted review history, parameter validation and project-change cleanup. New CI pending.

### Wave 2 acceptance follow-up
- Regression 48092958098 passed. Browser 147571276421 failed ambiguous Project ID selector (matched linked project too). Added explicit labels and exact test selector. Added rotation/scale native spec controls, links to existing evaluated geometry and module parameter tools, and a conservative camera-only retime helper with tests. Helper not yet wired into UI. New CI pending; full acceptance remains open.

### Wave 2 retiming and hybrid component queue
- Regression 48093750311 passed all jobs; native job 147574127365 passed; browser still running at check. Added camera-only retiming API and timeline control, explicit pinned-native queue from hybrid projects and related job filtering/test. No automatic external generation or billing. New CI pending. Full evaluated mesh integration and channel-aware nonlinear editing remain open.

### Wave 2 keyed retiming
- All regression and runtime smoke checks passed at 14998a6 (including desktop/mobile browser). Extended retiming to explicit object and camera keyframes; implicit time sources remain unsupported. Added tests; new CI pending.

### Wave 2 integrated mesh, module registry and shared assembly
- Regression passed at 8bbab83; runtime pending at initial check. Added bounded evaluated first-frame Blender geometry export and workspace viewer, schema-derived render controls and generic legacy module registry editor, and immutable hybrid clip assembly configuration with shared-worker FFmpeg export and integrity checks. Added hybrid source/queue tests. New CI pending. Mesh is a bounded snapshot, not live evaluated editing; hybrid assembly is silent 720p/24fps and consumes verified job clips, not arbitrary assisted session files. Rig-motion/physics/audio retiming and full nonlinear editing remain open.

### Wave 2 scope freeze candidate
User-approved scope boundary: essential workspace stays in Wave 2; advanced nonlinear/audio work moves to Wave 5, live geometry/rig/physics to Wave 7, assisted ingestion and full hybrid orchestration to Wave 8. See WAVE2_ACCEPTANCE.md. At 4449865 frontend/browser passed; regression failed on stale subprocess mocks for mesh export. Updated mocks and extended actual CPU runtime smoke to verify evaluated mesh and execute shared FFmpeg assembly. CI pending; not frozen yet.

### Wave 2 frozen development baseline
All five CI jobs passed at a490d1d: regression 48106831894 (Python 3.11/3.13 and frontend), runtime 48106831831 (native mesh and shared assembly, browser). Freeze agreed essential scope; advanced work remains assigned per WAVE2_ACCEPTANCE.md. Start Wave 3 on a dependent branch. Main unchanged.

### Wave 3 initial implementation
Created dependent wave-3-assets from Wave 2 freeze 30b53e7. Added immutable content-addressed bundles, version search/filter/pagination, provenance and dependency closure checks, local inbox publishing, native catalog reuse, workspace Assets UI and unit tests. CI pending. Individual asset insertion, thumbnails, license policy and media ingestion integration remain open.

### Wave 3 integrated reuse and media pass
Added pinned catalog entry insertion, per-instance procedural material replacement, conflict-safe IDs, file provenance and conservative license checks, verified assisted media intake, passive checksum-verified media previews and UI. Expanded unit, native reuse and browser catalog reuse tests; enabled runtime smoke for wave-3-assets. CI pending. Generated model thumbnails, arbitrary model conversion and legal clearance automation are not implemented.

### Wave 3 derivative and attribution acceptance candidate
Baseline 4b5a52f passed all five CI checks (48110486942, 48110487301). Added explicit local static model conversion (OBJ/FBX/glTF/GLB/STL to native collection catalog), Blender thumbnail and bounded interactive mesh derivatives, and dependency-closure attribution JSON export. Added unit guards and actual OBJ conversion/preview/reuse runtime smoke. New CI pending. Static conversion does not preserve rig animation or guarantee all format/material combinations; only trusted local files should be imported. No production freeze until acceptance passes.

### Wave 3 native preview correction
At 9b89971, regression 48112069562 and browser passed, native runtime 48112069559 failed during preview subprocess. Corrected evaluated geometry traversal to include Blender collection instances in both asset and workspace exporters; added bounded local subprocess diagnostics and exact triangle assertion for the converted OBJ. Cause is inferred from scene construction; rerun required. No freeze yet.

At e2bb3c2, regression and browser passed but native preview reported no geometry. Added conversion polygon validation and explicit realization of collection meshes in isolated preview scenes, with collection/scene diagnostics. Rerun required.

At 984c2f2 native failed conversion polygon validation. Inspection found the CI OBJ fixture encoded literal backslash-n sequences instead of line breaks. Corrected fixture and assert four valid OBJ records before import; added importer mesh-count diagnostics. Prior geometry safeguards retained. Rerun required.

### Wave 3 frozen development baseline
All five acceptance jobs passed at 2ec3f7b: regression 48116701218 and runtime 48116701605. Native OBJ conversion, preview geometry, reuse and assembly smoke passed. Freeze agreed development scope, not production certification. Start Wave 4 on a dependent branch.

### Wave 4 initial implementation
Wave 3 frozen at c788080 after all five checks passed on 2ec3f7b. Created wave-4-director. Added provider-neutral brief/plan contract, immutable director plan revisions, explicit approval, frame/continuity/camera/asset validation, factual and rights warnings, manual agent handoff and Director workspace UI. Unit tests and runtime CI branch coverage added. Pending: direct provider integration, native compilation/handoff, deeper feasibility and continuity checks, browser acceptance. CI pending.

### Wave 4 integrated acceptance candidate
Initial 4ab4c62 passed regression 48164665003 and runtime 48164665007. Added explicitly authorized server-configured provider generation with one repair attempt, relevance-ranked asset candidates, revision-aware generation and history, approved native authoring contract, deterministic compilation checks and staged pinned catalog reuse, assisted/hybrid session handoff, short-shot/jump-cut warnings and browser/native smoke coverage. New CI pending. Assisted handoff is a pinned JSON sidecar requiring manual stage review; no generated media or independent factual verification. Native authoring response still provided by agent; no automatic render.

At dc32933 regression and native compilation/render passed; browser failed waiting for the native authoring contract textbox. Corrected revision-open state reset to occur synchronously rather than in an effect, added explicit accessible textbox name and generation success notice, strengthened browser assertion to inspect HTTP response and contract content, and added direct route regression. Increased bounded save/compile body limits for real production JSON. Rerun pending; exact timeout cause not yet reproduced locally.

## Wave 4 development freeze
Accepted at aea363ed660c3943a3f501a4ecd12f513dad909f: regression 48177826501 and runtime 48177826584 passed all five checks. Freeze development scope only; real provider compatibility and creative quality remain uncertified. Wave 5 starts on dependent branch; main unchanged.

### Wave 5 editorial acceptance candidate
Wave 4 frozen at 9e5d814 after all five checks passed. Added editorial timelines with video layers, explicit audio tracks, frame trims/splits/placement, crossfades, gain, local draft recovery and undo/redo, immutable revisions, verified media and shared-worker FFmpeg export with frame-count verification. Added real multitrack media fixture test, native-job editorial export smoke and browser recovery smoke. CI pending. Explicit audio only; no automatic source audio, waveform or interactive composited preview yet.

Wave 5 advanced editorial candidate: frame-snapped HTML drag/drop across same-kind tracks, bounded source waveform analysis, six transition types, caption editor and SRT sidecar, resolution presets, saved-revision render-backed composite playback with native media scrubbing. Added regression and browser coverage. CI pending; live interactive compositing and caption burn-in not implemented.

Advanced candidate e85d649 passed both Python jobs and native runtime; frontend and browser build failed due to omitted waveform/preview state declarations. Added typed state, revision-specific preview frame rate, bounded polling lifecycle and cleanup. Rerun pending; no freeze.

At bb75659 both Python checks, frontend build and native runtime passed. Browser timed out locating caption text. Added explicit accessible name and stable drag/drop test identifiers; retained actual caption editing and cross-track drag assertions. CI rerun pending.

At 4a56360 regression and native passed; browser progressed past caption editing but drag hit-testing failed (fieldset intercepted pointer events). Editorial lanes are flex children containing absolute-positioned clips, so explicitly assign full-width flex basis and minimum sizing. Browser asserts lane width before real drag/drop. Rerun pending; freeze not yet approved.

At a77bf72 the lane size checks and drag hit-testing passed, but destination persistence timed out. Added local drag identity, explicit move effects and native drag-enter handling. Browser drives stepped pointer movement with both lanes visible and checks DOM relocation plus persisted state. CI pending.

## Wave 5 development freeze
Accepted development baseline d2a33ab4a6824ba54e581bd4beb34e839bf89e60: Regression 48194134357 and Runtime smoke 48194134356 passed all five checks, including native browser drag and destination persistence. Freeze verified scope only. Composite preview is render-backed, captions export as SRT sidecar, and direct browser playback/scrubbing, broader real-media cases and target-device certification remain deferred. No Wave 6 branch or implementation authorized; main unchanged. Revisit deferred work from Waves 1–5 when a local execution host becomes available.

## Deferred local validation
Frozen Wave 5 baseline 142b1d6 remains unchanged. Local Python 3.12 regression (292 tests), CPU native and Chromium smoke passed on JBL-IHO-PC014. Official Blender 5.0.1 with WSL CUDA library path enumerated RTX 3060; direct two-shot CUDA render and durable worker job 013e6dbbc6cb496f97b8466e18e9b4c4 completed, with 10 verified artifacts. OptiX initialization 7805 and native Windows bounded execution remain unresolved. Added explicit worker device/executable selection and cache separation. Other deferred gates remain open.

## Windows Blender via WSL2

Local acceptance: Blender 5.3.1 Windows OptiX on RTX 3060, durable job 7ca54f8951de410cbb5bbb1566784f60, 10 verified artifacts. Cancellation test confirmed Windows PID 26500 stopped. Python regression 294/294, frontend build and isolated browser smoke passed. Browser settings controls loaded; interactive selection/save acceptance remains open. Native Windows host execution outside WSL, hard resource isolation and process-tree race/host-crash certification remain open. No security policy changed.

## Consolidated validation completion

Waves 1–5 and WSL GPU improvements merged into main at efa54ea. On validation-completion, browser GPU preference detection/save/reload, editorial real-media playback and seeking, and HTTP range streaming passed locally. Static model conversion and preview passed for OBJ, FBX, GLB, glTF and STL (basic geometry fixtures; complex material/rig fidelity not certified). Native Windows Blender 5.3.1 OptiX durable two-shot job ced0387f2a0b4811a1d544f9e97d851c completed with 10 verified artifacts. Windows suspended launch, descendant cleanup, cancellation, deadline, hard job memory limit and sampled disk watchdog passed local acceptance. Hard filesystem quotas and abrupt supervisor/host crash certification remain open.

Live Kilo Gateway NVIDIA Nemotron 3.5 Super VL free model passed JSON generation, structured director plan validation, native specification generation, compilation, OptiX rendering, editorial MP4 export and manifest verification. Full native JSON Schema was rejected by the gateway (HTTP 400); bounded envelope fallback passed while retaining canonical local engine validation. Evidence: local /tmp/reeler-local-acceptance/kilo-e2e-vqymgv5z, export job 4ecb605b28194098a3acac68916214b2. This is a small one-second technical fixture, not creative or visual quality certification. Ollama and other providers deferred at user direction. Browser CI FFmpeg dependency corrected; consolidated CI rerun required.

## Wave 6 incremental merge
Visual QA, bounded geometry and occlusion diagnostics, verified QA artifact workspace and opt-in vision review implemented. Local regression 303/303 passed. Native inspection smoke passed using an older Blender version; matching-version full production, browser QA interaction, live vision provider and automated corrective proposals remain open. User requested incremental merge before final acceptance.

## Wave 6 corrective acceptance deferral

User explicitly deferred the dedicated corrective QA browser acceptance. CI run 48308026801 passed native runtime and reached the real CPU baseline render and exposure report; the dedicated QA test timed out locating the Severity control. The existing browser smoke completed before that failure. Keep scripts/ci_quality_smoke.py intact and runnable via manual Runtime smoke workflow dispatch; exclude only that dedicated test from automatic push checks. Corrective browser interaction, corrected render comparison and local GPU-specific acceptance remain unverified. Do not treat this deferral as acceptance. Local Commander is currently unavailable.

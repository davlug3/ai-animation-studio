# Reeler architecture

## Current versus target
Current: Python studio modules, Blender native runtime, separate assisted session workflow, FFmpeg assembly, React assisted frontend and legacy review pages. Target below is incremental; existing contracts and execution remain unchanged until adapters are verified.

## Boundaries
- Domain: project, revision, asset, shot, task, job, artifact, approval, timeline; stable IDs and explicit schema versions.
- Application: commands, queries and services shared by CLI, web and external agents.
- Infrastructure: SQLite transactions for mutable state, content-addressed artifact files, portable JSON exports, jobs and cache.
- Engines: Blender native execution, external AI execution, editorial/audio and inspection. No external media is represented as native Blender output.
- Clients: one React workspace, CLI and structured manual handoffs; all validate against shared application services.

## Wave 1 contract
`studio.production_contracts` defines a standalone versioned task graph with project/revision IDs, native/assisted/hybrid mode, explicit executor per task, dependency validation and deterministic topological order. It is not an existing production v2 or assisted contract replacement. Adapters are future work.

## Planned persistence and job protocol
Use SQLite with foreign keys, transactions, busy timeout and numbered additive migrations. Store revisions and artifact references separately from mutable job attempts. Commit state and event records atomically; never hold transactions during rendering. Claim jobs transactionally with leases and attempt IDs; cancellation is cooperative followed by bounded termination. Recover expired leases conservatively; reuse only verified artifacts under runtime/input fingerprints. Store outputs in confined project directories, atomic staging then publish. No automatic approval or overwrite of accepted artifacts.

## Planned asset and editorial contracts
Assets: stable ID, immutable version, checksum, kind, source, license, consent, dependencies, relative artifact path. Editorial: rational FPS/timebase, track IDs, clip source and timeline ranges, explicit transforms and transitions, audio gain, deterministic duration. Native and external clips can coexist only in explicit hybrid projects; preserve provenance.

## Migration
1. Baseline regressions and native smoke.
2. Shared contracts and compatibility fixtures.
3. Transactional repository and jobs.
4. Extract assisted services and HTTP routes behind existing interfaces.
5. Unified React shell, asset and timeline adapters.
6. Native/browser/provider benchmark gates.

See PROGRESS.md for evidence, DECISIONS.md for rationale, README.md for supported usage, and docs/PRODUCTION_PLAN.md for historical production workstreams.


## Implemented job persistence foundation (batch 2)
JobStore uses a local SQLite file, schema version 1, transactional graph enqueue, dependency-aware claim by executor, attempt tokens, bounded leases, heartbeat, finish, cancellation request, conservative expiry recovery and cursor-based event polling. State and events commit together. This is a standalone repository, not a running scheduler: worker supervision, retries, artifact staging/fencing, blocked-dependency propagation, API/CLI integration and existing project migration remain planned. A failed predecessor leaves dependent jobs queued until explicit intervention; no automatic retry or external side effect is performed.


## Batch 3 boundaries
Artifact helpers retain assisted compatibility names. Job API exposes GET /api/production/jobs/status?id= and /api/production/jobs/events?after=&limit= against output/production-jobs.sqlite if present. Worker.run_once claims registered executors and maintains leases during trusted callbacks; no background daemon or actual Blender/provider handler is started. media_contracts defines immutable asset references, tracks and clips with rational FPS, dependency and range checks. Actual file confinement/checksum verification, source media duration, licensing approval, migrations and production adapters remain planned.


## Batch 4 integration foundations
ProjectStore persists immutable JSON revisions and heads in a dedicated SQLite database. ProductionService resolves explicit revisions and validates task graphs before durable enqueue; legacy_snapshot reads old native project documents without mutation. artifact_integrity fingerprints supplied inputs/runtime/settings and verifies confined file manifests. NativeAdapter invokes existing director using a trusted source resolver and attempt-specific output path; ExternalArtifactAdapter validates returned artifact hashes. Worker registration, source snapshot materialization, forced cancellation, provider submission, cache reuse and migrations remain pending. WorkspaceShell adds navigation to existing routes without merging state. Tests use fake native output, not Blender evidence.


## Batch 5 explicit runtime
Runtime connects ProjectStore, JobStore, ProductionService, Worker and NativeAdapter. Native import inspects a legacy native project directory, copies and validates its dependencies into production-snapshots/<fingerprint>, and records a revision referencing the manifest. Explicit submit-native and run-native-once commands validate the pinned snapshot and execute into attempt-specific directories. This is a native-only integration path; existing interfaces remain unchanged. No background daemon, durable output registration, automatic retries, external provider calls or release approval. Tests use mocked inspection/execution; native validation remains deferred.


## Batch 6 durable results and hosted verification
Job schema v2 adds result JSON, atomically committed only on a valid successful attempt. Native runtime records relative attempt output and checksummed manifest; approval stays pending. CacheManifest supports immutable publish and verified lookup under caller-supplied fingerprints, not automatic cache reuse. New job list/status/events and submit/cancel/retry routes share the existing loopback server and POST origin checks. React monitor polls on demand and requests cancellation. Hosted runtime smoke uses a small two-shot Blender CPU fixture and headless Chromium; evidence artifacts are retained seven days. Existing local workflows remain intact. External provider execution, enforced budgets and process termination are still pending.


## Batch 7 safeguards
Artifact integrity compares descriptor and path identity, size, mtime and ctime, ignoring atime. Native callback logs diagnostic exceptions; external callbacks retain exception type only. ExecutionBudget validates per-attempt duration configuration, output size, disk preflight and estimated cost in integer micro-USD. ProviderWorker wraps trusted registered generate_clip providers, validates a returned video via ffprobe and registers sanitized checksum evidence. It is not yet registered in Runtime; actual billing, hard wall-time enforcement, cancellation and streaming download caps are not implemented.


## Batch 8 execution controls
NativeAdapter invokes studio.director in a supervised POSIX process group with deadline and attempt log; worker lease cancellation signals the supervisor. Injected callbacks are not process-supervised. CostLedger stores project estimated-cost caps and attempt reservations in separate SQLite storage. Runtime.submit_external and run_external_once accept external-request revisions and require an independently authorized callback and registered provider; reservation is made before provider execution. This does not enforce actual provider billing, remote operation termination, or hard disk/memory limits. No provider credentials persisted by these services. Automatic cache reuse remains pending.


## Batch 9 native cache
NativeCache stores immutable media copies and checksum manifests in native-cache/<fingerprint>. Runtime enables it only with cache_identity; NativeAdapter verifies inputs, checks cache, copies and verifies media on a hit, otherwise runs the existing director and publishes validated artifacts. Cache-hit results identify reuse and retain pending approval, but do not reconstruct native inspection reports or review pages. Runtime identity completeness is the operator's responsibility; no provider cache or automatic eviction/repair.

## Batch 10
CostLedger adds settlements and remote operation tables. Managed provider callbacks report the operation ID before polling and stream downloads with byte ceilings and cooperative cancellation. Native process supervisor optionally applies inherited RLIMIT_AS and RLIMIT_FSIZE through a child launcher. React job monitor exposes reconciled retry and artifact manifests. Direct GET guard protects named private storage paths; broader static-serving audit remains required. See WAVE1_AUDIT.md for unresolved acceptance gates.

## Batch 11
Static send_head resolves paths before excluding private production roots, including symlink aliases. Job review endpoint validates completed job, manifest membership and checksum, then serves allowlisted image/video/audio files. JobMonitor links these artifacts. This is basic review, not full editor integration; range streaming and race-resistant file serving remain open.

## Batch 12
Review streaming supports GET/HEAD, single ranges, 416 and bounded chunks. Native project list feeds a queue control in JobMonitor. POSIX supervisor optionally samples Linux group RSS and output directory bytes. Provider reconciliation service dispatches recorded operation cancellation to a trusted adapter capability, with no automatic release of reserves. Built-in provider cancellation and hard aggregate quota enforcement remain open.

## Wave 1 checkpoint
Batch 12 hosted regression/native/browser evidence passed. Batch 13 adds opened-descriptor verification and faster cancellation polling; verification pending. Current foundation is an opt-in local execution layer, not a public multi-tenant service. Wave 2 builds a unified React workspace on the existing API/runtime while preserving legacy entry points. See WAVE2_PLAN.md and WAVE1_AUDIT.md.

## Wave 2 workspace
ProductionWorkspace provides overview, project library, scene/shot inspector, render settings, shot sequence and registered media preview. workspace_api exposes confined source import, revision history and validated native spec revisions through the existing origin-checked server. Existing assisted app and legacy native tools remain available. Runtime workflow includes the dependent branch. Generic runtime registry controls, live scene viewport, full timeline/editor and hybrid integration are still pending.

## Wave 2 extensions
SceneViewport projects object locations and exposes orbit and translation controls. ParameterFields consumes server-declared render field definitions; native engine validation remains authoritative. Shot sequence edits reorder shots and change frame counts, without full trimming/retiming of animation. visual_review stores append-only decisions bound to verified manifests. Linked assisted/hybrid records share ProjectStore and optionally pin native revisions. Actual geometry viewport, comprehensive generic settings, full nonlinear editing and hybrid execution remain pending.

Workspace revision save now validates declared render field constraints before native inspection. Review UI retrieves append-only decision history. Browser smoke includes proxy viewport and shot reordering; actual mesh viewport and full hybrid editing remain open.

Workspace proxy controls now edit native location, rotation_deg and scale fields. Existing evaluated mesh viewport is linked for legacy builds. Camera-only retime utility is a standalone tested-by-design helper, not yet exposed through the workspace API. Browser and regression rerun pending.

Workspace retiming endpoint uses camera-only shot helper; UI updates draft then saves through validated immutable revisions. Hybrid links can explicitly queue their pinned native component and display associated jobs. This does not execute external stages or assemble hybrid media.

The workspace retime API now supports explicit camera and object keyframe tracks. Full rig-motion, physics and audio retiming remain outside this operation.

Native director exports workspace-mesh.json per shot, registered in the durable artifact manifest. Workspace exposes a projected evaluated mesh viewer. Module registry uses existing parameter JSON and legacy validated build API. Hybrid assembly saves a revision referencing verified clips and dispatches a shared executor; worker rechecks hashes, copies inputs, normalizes and concatenates video with FFmpeg, and registers output. No live mesh editing, full animation playback or audio mixing in this integration.

Wave 2 exposes a unified workspace and explicit local execution; later waves deepen editor/runtime capabilities without replacing this foundation. See WAVE2_ACCEPTANCE.md for scope and ownership of deferred work.

Wave 2 is a frozen development baseline at a490d1d. Wave 3 adds an independent asset catalog and immutable provenance/asset records without replacing native source snapshots.

Wave 3 adds AssetLibrary (output/asset-library/index.sqlite and bundles), controlled output/asset-inbox imports, immutable metadata and dependency closure verification, and Assets workspace API/UI. Native source snapshots remain authoritative for rendering. Catalog reuse imports a new native project. Individual asset insertion is future work.

Asset reuse copies catalog materials and external files with conflict-safe IDs and records pinned bundle metadata in provenance evidence. Per-instance material changes clone the procedural definition. Asset media intake snapshots approved local assisted artifacts; preview uses bounded range streaming. Native and browser CI now exercise reusable catalog flow.

Asset derivative service invokes trusted Blender scripts to convert static models into packed native collection catalogs, or build a single catalog entry and generate a 256px thumbnail plus bounded evaluated triangle JSON. Outputs publish as immutable dependency-linked bundles. Passive preview routes serve the thumbnail and tagged mesh artifact; workspace reuses EvaluatedMesh. Attribution export traverses verified dependency closure. Derivative requests run synchronously with bounded local process deadlines, not durable background jobs.

Asset and workspace mesh exporters traverse evaluated dependency-graph instances and use the instance world transform, including linked collections. New native CI asserts converted triangle geometry.

Preview-only collection realization supplements dependency graph extraction; logs identify converted collection and preview scene mesh contents. Original immutable bundles remain unchanged.

Conversion validates source mesh polygons immediately after import and again after baking the collection. CI checks source OBJ line records explicitly.

Wave 3 asset library is a verified development baseline at 2ec3f7b. Wave 4 consumes its immutable version references rather than creating a second asset database.

Wave 4 adds director_planning.py and DirectorPlanning.tsx. Plans carry structured briefs, story, characters, camera/shot instructions, narration, continuity, asset versions, claims and limitations. ProjectStore persists revision history with optimistic head checks. AssetLibrary resolves verified dependency closures. Existing native planner/compiler remains unchanged pending reviewed-plan handoff.

Director handoff integrates existing providers, planner.validate_response, native Runtime, AssetLibrary and assisted session creation. Native source includes hash-pinned director-plan.json via provenance; staged asset reuse validates closure before publication. Hybrid link checks native component references same approved plan. Director UI offers revision history, explicit provider generation, authoring contract, compile and assisted handoff.

Director revision switching clears handoff draft state explicitly. Contract generation reports success and uses an accessible textbox label; browser smoke verifies both API payload and UI rendering.

## Wave 4 development freeze
Accepted at aea363ed660c3943a3f501a4ecd12f513dad909f: regression 48177826501 and runtime 48177826584 passed all five checks. Freeze development scope only; real provider compatibility and creative quality remain uncertified. Wave 5 starts on dependent branch; main unchanged.

EditorialTimeline.tsx edits non-destructive frame-based tracks, local undo/redo and draft recovery. editorial.py resolves and probes media, validates trims and crossfade overlap, pins artifacts and saves immutable revisions. editorial_render.py stages verified media, composites ordered video layers and mixes audio via bounded FFmpeg, verifies output frame count and publishes job manifest. Shared worker dispatches by revision document kind. Existing native and hybrid paths preserved.

editorial_extras.py validates presets/captions, generates SRT and decodes bounded audio waveform peaks. EditorialTimeline adds drag/drop, caption fields, preset selection and polling of verified composite output. Existing editorial timelines remain compatible via optional fields.

Advanced candidate e85d649 passed both Python jobs and native runtime; frontend and browser build failed due to omitted waveform/preview state declarations. Added typed state, revision-specific preview frame rate, bounded polling lifecycle and cleanup. Rerun pending; no freeze.

At bb75659 both Python checks, frontend build and native runtime passed. Browser timed out locating caption text. Added explicit accessible name and stable drag/drop test identifiers; retained actual caption editing and cross-track drag assertions. CI rerun pending.

At 4a56360 regression and native passed; browser progressed past caption editing but drag hit-testing failed (fieldset intercepted pointer events). Editorial lanes are flex children containing absolute-positioned clips, so explicitly assign full-width flex basis and minimum sizing. Browser asserts lane width before real drag/drop. Rerun pending; freeze not yet approved.

## Wave 5 development freeze
Accepted development baseline d2a33ab4a6824ba54e581bd4beb34e839bf89e60: Regression 48194134357 and Runtime smoke 48194134356 passed all five checks, including native browser drag and destination persistence. Freeze verified scope only. Composite preview is render-backed, captions export as SRT sidecar, and direct browser playback/scrubbing, broader real-media cases and target-device certification remain deferred. No Wave 6 branch or implementation authorized; main unchanged. Revisit deferred work from Waves 1–5 when a local execution host becomes available.

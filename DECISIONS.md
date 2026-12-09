# Decisions — 2026-12-07

## Scope decision

The repo already has a strong Blender execution layer. The missing product is the director layer. I am implementing that layer as a real vertical slice:

`prompt → classify → research plan → structure → script → storyboard → shotlist → audio plan → draft → preview → critique → final`

I am not claiming a finished 60-second film or visual approval. The deliverable is a working, testable prompt-to-preview pipeline with editable native Blender output.

## Product decisions

* **Canonical project state is now active.**
  * `project.json` is the source of truth.
  * It contains classification, research, structure, script, storyboard, shotlist, audio plan, rights, QA and render references.
  * The existing v2 `production.json` remains the Blender execution contract.

* **Video classification is deterministic first.**
  * Types: `artistic`, `factful`, `fiction`, `scientific`, `hybrid`.
  * A local keyword/heuristic classifier is the default.
  * Optional LLM classification is accepted when a provider is configured.
  * The classifier records confidence and rationale.

* **Research is claim-gated, not fake-researched.**
  * The core does not silently browse the web.
  * It creates a research plan and claim slots.
  * Factual/scientific claims require a source and approval before publish.
  * Drafts may be produced with unverified claims, but `ready_to_publish` stays false.

* **Storyboard and shotlist are real artifacts.**
  * Convenience storyboard is generated from script beats; shotlist from storyboard.
  * Optional provider/agent-invented scripts rebuild structure + storyboard + shotlist + audio timing; storyboard illustration remains deterministic in convenience mode.
  * `creative` / `creative-prompt` can author full supported Blender scene instead of convenience storyboard restrictions.
  * Shotlist compiles into existing v2 Blender shots.
  * Deterministic compiler remains fallback.

* **Audio is a plan plus a mix.**
  * The audio plan lists voiceover, music, ambience and effects tracks.
  * The renderer consumes the plan through the existing audio mixer.
  * Missing audio fails the audio gate.

* **AI integration is provider-neutral.**
  * External chat agent JSON import remains primary.
  * CLI command adapters remain supported.
  * Ollama, OpenAI-compatible, ChatGPT + Claude providers remain optional; `command` trusted adapters supported.
  * **Google Flow** remains manual/assisted; no verified official Flow API or auto-driving claimed.
  * **Runway** retains legacy manual + optional documented Runway API key-gated adapters.
  * **Google Veo** optional key-gated `predictLongRunning`; currently supported model + account permission required.
  * Explicitly chosen **Assisted external-AI mode** covers ChatGPT / Google Flow / Runway / Google Veo / other apps without Blender; no generated-video substitution in `creative*`.

* **Anti-slop controls are explicit gates.**
  * No unsupported factual claim is marked approved.
  * No third-party asset is approved without rights metadata.
  * No voice is approved without consent metadata.
  * Built-in style packs constrain convenience pipeline palette/type/motion/camera; `creative` / `creative-prompt` don’t require them.
  * No invented facts, sources, licenses, consent, generated quality, rendered checks, or visual approval.
  * Research, rights, factual, audio, rendered, caption, release + visual approvals remain separate + human-gated.

* **Standalone app packaging is added.**
  * `pyproject.toml` defines the package and dependencies.
  * `python3 -m studio.pipeline` is the prompt-to-preview entry point.
  * `SKILL.md` documents the agent-facing skill contract.

* **Final profile rendering is proven.**
  * `final` profile rendered at 1080x1920, 30 fps, 64 samples requested.
  * Short 1-second proof produced 30 frames.
  * Visual approval remains pending; no image inspection is available.

## Implementation decisions

* Reuse `studio/reel.py` for render, captions, audio and QA.
* Add `studio/pipeline.py` as the director.
* Add focused tests that do not require Blender for the planning stages.
* Keep all generated media under ignored `output/` or `/tmp/opencode`.
* Fresh outputs; never silently overwrite approved outputs. Commit/push only when requested + verify resulting Git state.
* Do not overwrite approved outputs.
* Report skipped or unverified stages honestly.

## Verification

* `python3 -m unittest discover -s tests` — **206 passed** (current checkpoint).
* `python3 -m studio.pipeline build` — draft reel produced with `project.json`, master, captioned master, audio stems and QA.
* Wheel inspection — 3 schema files and 5 parameter files included.
* `ffprobe` — master and captioned master contain H.264 video and AAC audio.
* Research and rights gates intentionally block publish.

## Follow-up decisions (post-audit)

* **Packaging is fixed by shipping data files.**
  * `studio/schemas/*.json` and `studio/parameters/*.json` are package data.
  * A source-tree packaging test guards against regression.

* **Storyboard and shotlist are consumed by the renderer.**
  * `studio/reel.py` accepts an optional shotlist and uses its frame counts.
  * `studio/pipeline.py` passes the storyboard and shotlist into the build.
  * Storyboard panel visuals influence per-beat material selection.
  * The storyboard is recorded in the production brief as review metadata.

* **AI scope is documented accurately.**
  * Providers influence classification, research and optional AI-authored script; structure/storyboard/shotlist/audio timing are rebuilt from script; storyboard illustration remains deterministic.
  * Failed providers fall back with provenance.

* **Rights approval is explicit.**
  * A manual `studio.pipeline approve` command can approve research and rights.
  * It requires separate confirmation flags and records the approval in `project.json`.

* **Critique and rendered improvement.**
  * `studio.pipeline critique` reports gate failures and render QA issues.
  * `studio.pipeline improve` revises in-memory copy without rendering.
  * `studio.pipeline improve-rendered` renders bounded safe-area revisions to fresh outputs, compares against baseline, and publishes a review page.
  * Research, rights, and visual approval remain human-gated.

* **TTS command adapter is tested.**

* **Documentation is corrected.**
  * Python 3.11+ is the real minimum.
  * Install and packaged-app usage are documented.
  * Free/small-model use is documented.

## Non-goals for this pass

* A complete 60-second film.
* Real-time collaborative editing.
* **Automated Google Flow driving.** Runway + Google Veo APIs are optional key-gated; no Google Flow auto-driving; explicitly chosen `assisted` / external output doesn’t silently replace Blender.
* Claiming visual quality without human review.
* Replacing Blender with generated video in `creative*`. `assisted` is explicitly separate external-AI output, not silent substitution.

## 2026-12-08 — Wave 1 architecture decisions
- Adopt incremental domain/application/infrastructure boundaries; retain legacy APIs and v2 compatibility until parity verified.
- Use SQLite for transactional mutable state (planned), portable JSON for exchange, files for media. No database migration is performed in this batch.
- Define native, assisted and explicit hybrid modes in a standalone task graph. Hybrid execution itself remains planned; native and external output provenance must remain distinct.
- Use a separate integration branch until regression and native gates are met. CI is an additional gate, not proof of visual quality.
- Track actual progress in PROGRESS.md, architecture in ARCHITECTURE.md, decisions here, user-facing supported features in README.md. Preserve historical TODO and production plan evidence.


## Wave 1 batch 2 — durable job state
- Use standard-library SQLite, BEGIN IMMEDIATE for atomic claims and state/event writes, foreign keys and schema user_version. No new runtime dependency.
- Lease/attempt token fences stale completion; expired jobs fail closed because a worker might still be alive. Explicit reconciliation and retry are future work.
- Cancellation is a state request until a worker acknowledges completion; it is not a process kill. Dependencies require complete predecessors.
- User deferred native/local/browser verification until Local Commander returns; CI continues. No production gate is waived.


## Wave 1 batch 3
- Extract existing artifact helpers first, preserve assisted imports and legacy routes.
- Read-only durable API under /api/production/jobs hides attempt tokens.
- Worker uses trusted callbacks, never commands from job payloads; real adapters must verify outputs before confirming success.
- Editorial frames are zero-based half-open ranges with rational FPS; v1 forbids overlapping clips on one track. Source duration validation, transitions and legacy adapters remain planned.


## Wave 1 batch 4
- Separate project and job SQLite stores; revisions append-only with optimistic head checks and content hashes. Job submission references an existing immutable revision; no cross-database atomicity claim.
- Fingerprint explicitly supplied inputs, runtime and settings. Cache reuse requires verified artifacts and pinned dependencies.
- Native callback invokes existing director into attempt-specific outputs; external callback verifies returned artifacts only. No provider API calls or automatic approval.
- Introduce navigation without replacing legacy UI routes. Keep workflows operational while shared services are integrated.


## Wave 1 batch 5
- Native import pins only inspected dependencies into a content-addressed snapshot. Verify before and after copy and before execution; fail closed on corruption.
- Start with an explicit run-once CLI instead of an automatic daemon. This limits unexpected resource usage and preserves user control. No claim of subprocess termination or cache reuse.


## Batch 6
Use GitHub-hosted Actions as a secondary execution environment for bounded CPU rendering, FFmpeg and Chromium smoke. Upload evidence, limit run time and retention, avoid secrets in default jobs. Local GPU/runtime and live provider verification remain separate. Job results commit with the terminal state and retry requires explicit reconciliation. Cache publication is immutable and lookup verifies bytes; no automatic render reuse yet.


## Batch 7
Ignore access-time changes in artifact verification; retain file identity and mutation checks. Log native diagnostics locally without exposing errors in the job API. Provider execution defaults to zero authorized spend; explicit trusted estimate and approval required. Do not claim estimates as hard billing caps or post-download checks as hard storage limits.


## Batch 8
Use a POSIX process group for bounded native execution; terminate descendants on cancellation/deadline. Unsupported Windows bounded mode fails explicitly rather than silently losing safeguards. Reserve estimated provider cost transactionally before calls, never automatically refund uncertain attempts. Trusted authorization is separate from stored request data; paid calls remain opt-in and no default UI/CLI triggers them.


## Batch 9
Native reuse is opt-in, keyed by inspected input hashes and explicit trusted runtime identity covering code, binaries, dependencies and hardware. Copy verified media rather than sharing mutable files; no reuse of prior approval or run manifests. Default execution remains fresh. Corrupt entries fail closed to a miss; automated repair and eviction are not implemented.

## Batch 10
Reconcile actual costs only with explicit evidence, preserving immutable reservations and settlements. Unsettled reservations retain estimated cost; actual overrun blocks new reservations. Managed providers persist operation identifiers and stop local polling on cancellation; do not assert provider-side cancellation. Resource limits are optional POSIX per-process/per-file controls, not aggregate quotas. Keep Wave 1 acceptance open until evidence supports it.

## Batch 11
Keep private production storage out of generic static serving for GET and HEAD. Expose only registered, verified passive media from completed jobs via an explicit review endpoint. Do not serve run HTML, provider metadata or database files through that endpoint.

## Batch 12
Use streaming single byte ranges for passive media and reject directory listing. Aggregate watchdogs are sampled safeguards, not hard quotas. Cancellation of recorded remote operations requires an explicit trusted adapter capability and never implies terminal state or refunded cost. Native project queue submission does not start an implicit worker.

## Wave 1 checkpoint
Freeze foundation feature expansion at the verified hosted baseline. Treat production hardening as explicit deferred gates, not completed capabilities. Start Wave 2 in a dependent branch without merging main. Improve cancellation polling to at most one second between checks; verify the same opened media descriptor before serving ranges. Mutable files can still change during transfer; loopback and trusted local filesystem remain assumptions.

## Wave 2 integrated pass
Use existing React bundle with pathname-selected workspace; retain legacy routes. Native source selection confined to workspace/benchmarks; revision edits copy verified inputs into temporary staging and invoke existing engine validation before immutable import. Queueing remains separate from worker execution. Shot timeline is a read-only sequence, not the editorial engine. Do not equate form-based scene editing with a live 3D viewport.

## Wave 2 extensions
Use a lightweight projected position proxy without adding a 3D dependency; do not represent it as native evaluated geometry. Preserve full production spec validation when saving field and shot edits. Store visual decisions append-only against verified manifest and revision, separate from release approval. Hybrid library links pin a native revision but reference a legacy assisted session; they do not imply integrated execution.

## Workspace verification correction
Explicitly label project/source/revision selectors, propagate failed revision loads to action error handling, clear media selection on project change, validate server-defined fields on revision save and expose persisted visual review history.

Use explicit distinct input labels. Expose existing evaluated mesh and legacy module tools without claiming native workspace geometry parity. Camera-only retime helper rejects known unsupported channels; integration and comprehensive channel coverage remain pending.

Hybrid workspace queue explicitly submits the pinned native component to the existing native runtime, rather than pretending a linked legacy session is an executable hybrid graph. Camera retiming uses the existing conservative backend helper; no silent retiming of unsupported channels.

Explicit keyed tracks may be retimed proportionally with strictly ordered frame indices. Reject unsupported implicit timing sources rather than silently modifying them.

Export bounded first-frame evaluated mesh snapshots as verified artifacts; do not claim live Blender synchronization. Reuse actual production schema and legacy module definitions rather than duplicating ranges. Hybrid assembly is explicit, revision-pinned, local and silent at 720p/24fps; paid provider generation is never automatic. Shared worker requires explicit CLI execution.

## Wave 2 scope boundary
Freeze the development workspace only after essential acceptance checks pass. Advanced editorial, live geometry/physics and external/hybrid orchestration belong to Waves 5, 7 and 8 respectively. Deferral does not waive requirements. No merge to main or release certification implied.

Wave 2 development scope accepted at a490d1d with all CI jobs green. Freeze baseline, not production certification. Preserve deferred work and Wave 1 release gates.

## Wave 3 asset foundation
Use local content-addressed bundles and a separate SQLite index. Versions pin metadata, content hashes and dependencies; rights metadata is declarative, not clearance. Native catalog publication preserves the entire source closure and imports via existing validated snapshots. No automatic external downloads.

Reuse native catalog entries by cloning into a new validated revision; never mutate source versions. External file reuse requires explicit supported license and matching provenance hash. Approved assisted outputs require reviewed rights/consent and matching bytes. Passive preview routes serve verified media only; no remote downloads. License allowlist is conservative policy, not legal clearance.

## Wave 3 derivatives
Model conversion and preview generation create new immutable derived versions with pinned source dependency. Use local Blender with autoexec disabled and bounded POSIX process execution. Support static mesh conversion for OBJ, FBX, glTF/GLB and STL; no universal format or rig fidelity claim. Attribution exports declared provenance, not legal clearance. Untrusted model sandboxing remains a release gate.

Mesh snapshot exporters must traverse evaluated dependency-graph object instances rather than just scene.objects, so native linked collection meshes are included. Preserve local bounded derivative error diagnostics for failed CI runs.

For isolated asset previews, realize collection instance meshes into temporary ordinary scene objects with world transforms and collection offsets; never save mutations to the source scene. Validate nonempty converted polygons before publication.

Native conversion fixtures must assert real file records before invoking Blender; distinguish malformed test data from importer defects.

Wave 3 development acceptance approved at 2ec3f7b. Preserve deferred format fidelity, untrusted import isolation and advanced runtime orchestration requirements. Main remains unchanged.

## Wave 4 director boundary
Creative plans are immutable reviewed data in director-plans.sqlite, separate from executable native snapshots. Reuse existing provider and native authoring contracts. No automatic paid call or rendering. Exact frame totals, shot continuity links, pinned assets and explicit approvals are validated; factual source claims are not independently verified.

Wave 4 provider calls require explicit authorization, use operator-configured provider/model/endpoint and allow at most two requests per generation. Native compiler checks exact approved shot IDs/order/scenes/frames/lenses/fps/aspect and explicit asset bindings; stage library reuse in temporary runtime before final snapshot. Assisted/hybrid handoff preserves approved shot instructions in session sidecar and retains manual stage gates. No automatic paid execution.

Director handoff UI resets authoring state on explicit revision-open, not asynchronously on saved state effect. Browser acceptance checks actual HTTP status and contract content before asserting rendered textbox. Bound director save/compile requests at 4/16 MiB respectively.

## Wave 4 development freeze
Accepted at aea363ed660c3943a3f501a4ecd12f513dad909f: regression 48177826501 and runtime 48177826584 passed all five checks. Freeze development scope only; real provider compatibility and creative quality remain uncertified. Wave 5 starts on dependent branch; main unchanged.

## Wave 5 editorial boundary
Editorial projects use the existing ProjectStore and durable shared executor. Source references are verified library versions or completed job manifests. Video tracks are ordered opaque layers over black; gaps expose lower layers. Audio tracks are explicit, mixed with gain and overlap fades. Frame indices are zero-based. LocalStorage stores a recoverable draft; saved revisions remain authoritative. No automatic render or paid dependencies.

Composite preview reuses the saved-revision export compositor and shared worker (not instant live compositing). Captions export as separate SRT. Drag/drop snaps to integer frames; overlaps still require explicit valid transitions. Waveform decoding bounded to 600 seconds and 160 peak bins.

Advanced candidate e85d649 passed both Python jobs and native runtime; frontend and browser build failed due to omitted waveform/preview state declarations. Added typed state, revision-specific preview frame rate, bounded polling lifecycle and cleanup. Rerun pending; no freeze.

At bb75659 both Python checks, frontend build and native runtime passed. Browser timed out locating caption text. Added explicit accessible name and stable drag/drop test identifiers; retained actual caption editing and cross-track drag assertions. CI rerun pending.

At 4a56360 regression and native passed; browser progressed past caption editing but drag hit-testing failed (fieldset intercepted pointer events). Editorial lanes are flex children containing absolute-positioned clips, so explicitly assign full-width flex basis and minimum sizing. Browser asserts lane width before real drag/drop. Rerun pending; freeze not yet approved.

## Wave 5 development freeze
Accepted development baseline d2a33ab4a6824ba54e581bd4beb34e839bf89e60: Regression 48194134357 and Runtime smoke 48194134356 passed all five checks, including native browser drag and destination persistence. Freeze verified scope only. Composite preview is render-backed, captions export as SRT sidecar, and direct browser playback/scrubbing, broader real-media cases and target-device certification remain deferred. No Wave 6 branch or implementation authorized; main unchanged. Revisit deferred work from Waves 1–5 when a local execution host becomes available.

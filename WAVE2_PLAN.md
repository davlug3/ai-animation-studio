# Wave 2 — Unified production workspace

Goal: one React workspace for native, assisted and hybrid production, from project selection to review. Preserve existing legacy tools until parity is verified. No mandatory paid API.

## Implementation sequence
1. Shared navigation, responsive layout, workspace status and accessible loading/error/empty states.
2. Project library and immutable revision selection; import native sources via controlled local workflow; assisted/hybrid session links.
3. Production overview and explicit queue/cancel/retry controls with real job events and progress; no automatic paid submissions.
4. Scene/shot inspector and reusable runtime parameter controls; edits create validated revisions; preserve source files.
5. Media review gallery, video controls, checksums and separate approval; comparison views and clear stale/cached labels.
6. Integrate existing timeline and legacy tools incrementally; document supported boundaries.
7. Browser acceptance: desktop/mobile, keyboard, missing project, stale revision, queue, cancel, failed retry, completed review; regression and native CPU smoke must pass.

## Gates
- Existing routes remain functional; no rewrite of Blender engine.
- No mock-only claim of production execution. No external paid requests by default.
- Wave 1 release-hardening limitations remain in WAVE1_AUDIT.md.
- Start on dependent branch; do not merge main without explicit approval and green checks.

Status: initialized plan; workspace feature implementation pending.

## Integrated implementation checkpoint
Implemented first-pass navigation, native library/import/revision selection, scene/shot and render forms, queue and job controls, shot-sequence overview, verified media preview, legacy route links and expanded browser workflow tests. Pending CI and full acceptance. Remaining: actual live viewport, generic parameter-definition-driven editing, timeline editing, approval/comparison workflow, assisted/hybrid shared state and browser coverage for cancellation/retry/completed media. Preserve Wave 1 deferred release gates.

## Integrated extensions checkpoint
First implementations added in all five workstreams: projected scene proxies with translation, server-defined render fields, shot reorder/duration, pinned comparison and persisted visual decisions, assisted/hybrid library links. Full evaluated geometry, generic legacy runtime parameters, nonlinear trimming/retiming, visible review history, and unified hybrid editing/execution remain open. CI pending; no production acceptance claim.

## Verification correction
Native and frontend passed at 04e4dc5; browser failed exact Source selector. Corrected accessible labels and expanded tests; added review history and server field validation. Rerun required. Full evaluated geometry and nonlinear/hybrid editing remain open.

## Acceptance follow-up
Regression passed at 3f8bc93. Browser failed ambiguous Project ID locator; correction and transform controls added, legacy mesh/module tools linked, standalone camera retime helper added. Rerun required. Native evaluated geometry integration, retime UI and comprehensive animation support, generic parameter integration, hybrid execution and final browser acceptance remain open. Do not freeze Wave 2 yet.

## Retiming and hybrid component queue
Previous regression and native smoke passed. Added camera-only retiming UI/API and explicit pinned-native component queue for hybrid links; tests extended. Full evaluated mesh integration, comprehensive parameter registry, channel-aware trim/retiming and integrated hybrid assembly remain open; latest CI pending.

Previous baseline 14998a6 passed all CI. Keyed retiming extended; new CI pending. Evaluated mesh integration, generic runtime parameters and hybrid assembly remain open.

## Integrated extensions checkpoint
Added bounded evaluated mesh snapshots, schema-driven native settings and generic runnable legacy module controls, revision-pinned hybrid video assembly and shared worker. Acceptance pending. Remaining: live geometry editing/playback, verified assisted-session media ingestion, audio and complete nonlinear/rig/physics timing, shared export end-to-end test and release acceptance. Do not freeze yet.

## Approved scope boundary
Use WAVE2_ACCEPTANCE.md as the current acceptance gate, superseding broader historical checkpoints. Advanced nonlinear/audio editing → Wave 5; live mesh/gizmos/rig/physics → Wave 7; assisted ingestion/full hybrid orchestration → Wave 8. Regression mock correction and native+shared assembly smoke assertions added. Freeze only after green checks; no merge to main.

## Frozen development baseline
Accepted at a490d1d: regression 48106831894 and runtime 48106831831 both passed. Essential scope frozen; deferred features tracked in WAVE2_ACCEPTANCE.md. Main unchanged.

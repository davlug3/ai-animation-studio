# Wave 4 — Intelligent AI Director

Goal: turn natural-language briefs into reviewed production plans and validated native/assisted/hybrid production inputs, without mandatory paid dependencies.

1. Provider-neutral brief and structured plan contracts; immutable revision and approval history.
2. Story, character, shot, camera, narration, timing, continuity and factual claim validation.
3. Version-pinned asset discovery, dependency verification and rights warnings.
4. Explicit local/provider generation, bounded requests, validation feedback and revision-aware repair.
5. Approved-plan handoff to native authoring/compiler and assisted/hybrid shot contracts; deterministic feasibility checks, no silent unsupported execution.
6. Unified Director UI with editing, version history, feasibility reports and explicit approval/authoring controls.
7. Acceptance: malformed plan rejection, frame and continuity checks, pinned asset integrity, stale revisions, no implicit provider calls, native compiled render and browser workflow.

Initial implementation covers foundational contracts, validation, revision/approval store, manual handoff and UI. Remaining steps include direct providers, compilation, richer continuity/feasibility, revision UI and end-to-end acceptance. CI pending. Main unchanged; no production certification.

## Integrated candidate
Initial baseline 4ab4c62 passed both workflows. Added explicit provider calls, one repair, ranked asset suggestions, revision-aware regeneration/history, approved native compilation, assisted/hybrid handoff and feasibility warnings; browser and native smoke expanded. New CI pending. Manual native authoring response, assisted stage review, human factual verification, actual provider endpoint smoke and broader visual fidelity remain boundaries. No freeze until acceptance passes.

## Wave 4 development freeze
Accepted at aea363ed660c3943a3f501a4ecd12f513dad909f: regression 48177826501 and runtime 48177826584 passed all five checks. Freeze development scope only; real provider compatibility and creative quality remain uncertified. Wave 5 starts on dependent branch; main unchanged.

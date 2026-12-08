# Wave 3 — Asset management

Goal: reusable local asset library for native and assisted production with versioned content, discovery, provenance, licensing and dependency tracking.

1. Immutable content-addressed bundles, SQLite index, explicit import and integrity tests.
2. Search/filter, provenance metadata, dependency closure and workspace publishing UI.
3. Reuse native catalogs through existing validated source snapshots.
4. Individual native asset/material insertion with ID conflict handling and dependency copying.
5. Verified media ingestion, previews/thumbnails, license policy and provenance export.
6. Acceptance: regression, native render with reused assets, browser publish/search/reuse, tamper/path rejection and dependency closure tests.

Initial implementation: steps 1–3 added; acceptance pending. Steps 4–6 open. No automatic paid calls, no main merge. Wave 2 frozen at 30b53e7; deferred Wave 5/7/8/10 work unchanged.

## Integrated reuse checkpoint
Steps 4–6 initial implementation: catalog entry insertion and material application, version-pinned evidence, conservative license checks, assisted approved media import, passive media previews, native render and browser reuse acceptance coverage. Runtime workflow now triggers for Wave 3. Remaining: CI fixes/verification, generated model thumbnails, richer license/attribution export and arbitrary model conversion. Scope acceptance not yet frozen.

## Final development acceptance candidate
Baseline 4b5a52f passed all five CI jobs. Added static format conversion, generated thumbnails, interactive bounded evaluated geometry previews, verified dependency-closure attribution export and runtime acceptance checks. Freeze only after all new CI jobs pass. Supported scope is static OBJ/FBX/glTF/GLB/STL conversion, with actual OBJ runtime smoke; broader format fidelity, rig preservation, untrusted-import isolation and fully durable derivative job orchestration remain release/later-wave requirements. No main merge.

## Frozen development baseline
Accepted at 2ec3f7b: regression 48116701218 and runtime 48116701605 passed. Deferred requirements remain in WAVE3_ACCEPTANCE.md.

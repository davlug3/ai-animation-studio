# Wave 3 development acceptance

Required: immutable asset bundles; search, tags, provenance and dependencies; native catalog and individual asset/material reuse; approved assisted media intake; verified passive previews; local static conversion and generated thumbnail/interactive geometry; attribution export; green Python/frontend/native/browser CI. Runtime smoke exercises OBJ conversion, thumbnail, evaluated mesh, reuse render and assembly. Other listed importers need broader fixture coverage before production certification.

Acceptance candidate pending new CI. Deferred: rig/animation conversion fidelity and advanced interactive viewport (Wave 7), hybrid ingestion orchestration (Wave 8), untrusted importer isolation and broader format certification (Wave 10). Local derivative requests currently synchronous and bounded, not queued. Rights metadata is declared and must be checked before distribution. Main unchanged.

At 9b89971, regression and browser passed; native preview failed. Candidate correction includes evaluated collection instances and improved bounded local diagnostic logging. Rerun required before freeze.

At e2bb3c2, four checks passed; native failed with no geometry within preview budget. Added explicit collection realization and polygon checks. Acceptance remains pending.

At 984c2f2 four checks passed, native conversion failed polygon validation. Found literal escaped newline sequences in generated OBJ fixture; corrected and added pre-import line assertion and importer diagnostics. No freeze until rerun passes.

## Accepted development baseline
Commit 2ec3f7ba5d756640fc9f1734fda4d4b4882910b7 passed regression 48116701218 and runtime 48116701605 (all five jobs). Freeze development scope only. No main merge or production certification.

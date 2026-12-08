# Wave 2 development acceptance (scope freeze candidate)

## Required at this checkpoint
- Responsive unified workspace with project import, revision navigation, explicit queue and review.
- Native authored scene controls and bounded evaluated geometry from completed jobs.
- Schema-driven render settings and runnable legacy module registry.
- Shot ordering and explicit camera/object key retiming.
- Linked assisted/hybrid projects, explicit native queue, verified clip assembly (silent video).
- Persisted visual decisions, manifest integrity, no implicit paid execution.
- Green Python 3.11/3.13, frontend build, native CPU + shared assembly smoke, browser smoke.

## Deferred by destination (not waived)
| Wave | Deliverables |
|---|---|
| 3 | Asset library, catalog/search, provenance and dependency management |
| 5 | Nonlinear multitrack editor, audio, transitions, splitting, undo/redo, timeline recovery |
| 7 | Live evaluated geometry, animation playback, picking/gizmos, rig-motion retiming, physics rebake, large-scene rendering |
| 8 | Assisted artifact ingestion/provenance, external provider integration, hybrid audio/video orchestration |
| 10 | Cross-platform/GPU/security/resource certification and full visual production acceptance |

Preset persistence, keyboard enhancements and draft recovery should follow the relevant editor work in Waves 5/7. Wave 1 release gates remain in WAVE1_AUDIT.md.

## Evidence
At 4449865, frontend and browser passed; Python regression failed because existing mocked subprocess tests did not account for the added geometry export. Native smoke was running at check. This candidate updates those mocks and adds actual mesh/FFmpeg shared-assembly assertions. No freeze until new checks pass. Main remains unchanged. Scope freeze does not imply release certification.

## Final development acceptance
Accepted commit a490d1d1ae062ae65ca1d2dbb92cbaeade73322e. Regression 48106831894 passed Python 3.11/3.13 and frontend. Runtime 48106831831 passed native (including mesh and shared assembly) and browser. Scope frozen; production certification remains pending. No main merge.

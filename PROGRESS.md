# Reeler development progress

## 2026-12-08 — Wave 1 foundation
Baseline: `48f70036799909ec5f0ac560b021b161dfb3a214`. Work is isolated on `wave-1-foundation`; main is unchanged.
Status vocabulary: planned, implemented, verified, accepted, blocked. Implementation is not verification.

| Work item | Status | Evidence / next action |
|---|---|---|
| CORE-01 inventory | implemented | Existing README, production plan, source tree and TODO reviewed. Historical 244 tests reported; fresh baseline not run. |
| CORE-02 shared contracts | implemented | studio/production_contracts.py; tests/test_production_contracts.py. Standalone contract, not wired into existing engines. |
| CORE-03/04 service/API extraction | planned | Preserve assisted and editor APIs; extract behind compatibility adapters after baseline. |
| CORE-05 SQLite persistence | planned | Architecture specifies transactional storage; migration not implemented. |
| CORE-06 durable jobs | planned | Job contract defined; scheduler, recovery and cancellation pending. |
| CORE-07/08 dependency and progress | planned | Validate task DAG first; cache fingerprints and event delivery pending. |
| CORE-09/10/11 CLI, diagnostics, secrets | planned | Retain existing entry points and settings until tested. |
| CORE-12 CI | implemented | Regression workflow proposed; actual GitHub execution pending. |
| CORE-13 schema evolution | partial | Versioned production contract; migration and compatibility tests pending. |
| UI shell, asset registry, editorial integration | planned | See ARCHITECTURE.md; existing interfaces untouched. |
| Native benchmark and browser verification | blocked | All paired Local Commander devices offline at audit; no native render or browser test performed. |

Next: obtain fresh CI and native baseline, fix failures, implement transactional repository and durable jobs, then extract services with parity tests. No visual or provider acceptance claimed.

# Wave 1 acceptance audit (batch 10)

Status: implementation review, not release certification. Main is unchanged.

| Gate | Evidence / disposition |
| --- | --- |
| Durable revisions and jobs | Existing SQLite transactions, lease fencing and immutable snapshots; regression passed through batch 9. |
| Native runtime | Hosted CPU and browser smoke passed through batch 8. Batch 10 pending. |
| External generation | Trusted runtime registration, estimated reservation, immutable operator-entered billing settlements, managed operation tracking and bounded downloads. No live paid calls. |
| Cancellation | Native POSIX process group supervised. Managed providers stop local polling; remote cancellation is NOT confirmed or implemented. Retain reservation and reconcile remotely before retry. |
| Resource limits | Optional inherited POSIX per-process address space and per-file size limits. Not aggregate memory or directory quota. |
| Cache | Opt-in explicit runtime identity, verified copies. No fresh inspection or review regeneration. |
| UI | Job listing, cancel, explicit reconciled retry, artifact manifest display. No full visual artifact review or project editor integration. |
| Security | Block direct GET to durable storage paths. Audit encoded paths, HEAD and legacy static-serving fallback before release. Never expose this loopback server publicly. |
| Acceptance | Open: batch 10 CI, actual provider billing and cancellation verification, aggregate resource quotas, browser workflow beyond smoke, GPU/Windows validation, full compatibility and security audit. |

Do not merge or claim Wave 1 accepted on this document alone.

## Batch 11 update
Batch 10 failed one resource test; explicit buffered flush correction pending CI. Added resolved-path static fallback GET/HEAD guard and checksum-verified passive review endpoint. Remaining: static directory listings, file serving race resistance, media range streaming, full frontend project workflow, aggregate quotas, actual provider cancellation and billing evidence, final hosted acceptance.

## Batch 12 update
Added media range streaming and HEAD, disabled static directory listing, native project queue control, aggregate watchdogs and explicit remote cancellation capability dispatch. Outstanding: hard aggregate OS quotas, actual built-in provider cancellation and live billing evidence, race-resistant media serving, full project editor integration, and final CI/acceptance. Sampled limits are not hard ceilings. No paid calls made.

## Baseline disposition — batch 13
Verified commit ee9d42e: [regression](https://github.com/davlug3/ai-animation-studio/actions/runs/48087278260) passed Python 3.11 (275 tests), Python 3.13 and frontend; [runtime smoke](https://github.com/davlug3/ai-animation-studio/actions/runs/48087278160) passed native CPU and Chromium. Batch 13 improves cancellation polling and hashes the opened media descriptor before range streaming; CI pending. This reduces path replacement risk, not concurrent in-place mutation risk. Hosted foundation baseline is accepted for dependent development only. Full release certification remains open: actual provider cancel/billing, hard aggregate isolation, GPU/Windows, full visual review and comprehensive security tests. Main remains untouched.

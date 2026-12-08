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

# Wave 5 development acceptance

Required: frame-based video/audio tracks; verified media source pins; trimming, splitting and repositioning; crossfade overlap constraints; audio gain and mixing; undo/redo; local draft recovery; immutable saved revisions and stale-head rejection; durable export with frame-count verification; green Python/frontend/native/browser checks. Candidate pending CI. Video layers opaque; source audio explicit; local recovery limited to current browser; advanced preview and post-production controls remain open.

Advanced candidate: waveform peaks, wipe transition rendering, SRT content and manifest, preset validation, browser preset/caption/drag-drop checks. Render-backed playback reuses verified export; actual browser playback and scrubbing not separately exercised. Freeze pending CI.

Advanced candidate e85d649 passed both Python jobs and native runtime; frontend and browser build failed due to omitted waveform/preview state declarations. Added typed state, revision-specific preview frame rate, bounded polling lifecycle and cleanup. Rerun pending; no freeze.

At bb75659 both Python checks, frontend build and native runtime passed. Browser timed out locating caption text. Added explicit accessible name and stable drag/drop test identifiers; retained actual caption editing and cross-track drag assertions. CI rerun pending.

At 4a56360 regression and native passed; browser progressed past caption editing but drag hit-testing failed (fieldset intercepted pointer events). Editorial lanes are flex children containing absolute-positioned clips, so explicitly assign full-width flex basis and minimum sizing. Browser asserts lane width before real drag/drop. Rerun pending; freeze not yet approved.

At a77bf72 the lane size checks and drag hit-testing passed, but destination persistence timed out. Added local drag identity, explicit move effects and native drag-enter handling. Browser drives stepped pointer movement with both lanes visible and checks DOM relocation plus persisted state. CI pending.

## Wave 5 development freeze
Accepted development baseline d2a33ab4a6824ba54e581bd4beb34e839bf89e60: Regression 48194134357 and Runtime smoke 48194134356 passed all five checks, including native browser drag and destination persistence. Freeze verified scope only. Composite preview is render-backed, captions export as SRT sidecar, and direct browser playback/scrubbing, broader real-media cases and target-device certification remain deferred. No Wave 6 branch or implementation authorized; main unchanged. Revisit deferred work from Waves 1–5 when a local execution host becomes available.

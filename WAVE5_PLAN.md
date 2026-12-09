# Wave 5 — Editorial and post-production

Scope: immutable frame-based multitrack media editing, trims/splits/placement, ordered video layers, crossfades, audio mixing/gain, undo/redo, draft recovery and verified durable FFmpeg export. Use existing project/job stores and asset library; no destructive edits.

Acceptance candidate implemented. Tests cover real synthetic video/audio crossfade and layer export, stale revisions, overlap rejection, native-job media assembly and browser draft recovery. CI pending. Remaining advanced editorial UX: waveform, drag editing, synchronized composite preview, broader transitions, caption authoring and export presets. Do not certify beyond tested scope or merge main.

Advanced candidate implemented: drag/drop, waveforms, render-backed preview, transitions, captions/SRT, presets. Tests added; CI pending. Live compositing, burn-in subtitles and full playback UI acceptance remain limitations.

## Wave 5 development freeze
Accepted development baseline d2a33ab4a6824ba54e581bd4beb34e839bf89e60: Regression 48194134357 and Runtime smoke 48194134356 passed all five checks, including native browser drag and destination persistence. Freeze verified scope only. Composite preview is render-backed, captions export as SRT sidecar, and direct browser playback/scrubbing, broader real-media cases and target-device certification remain deferred. No Wave 6 branch or implementation authorized; main unchanged. Revisit deferred work from Waves 1–5 when a local execution host becomes available.

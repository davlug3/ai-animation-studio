# Wave 5 — Editorial and post-production

Scope: immutable frame-based multitrack media editing, trims/splits/placement, ordered video layers, crossfades, audio mixing/gain, undo/redo, draft recovery and verified durable FFmpeg export. Use existing project/job stores and asset library; no destructive edits.

Acceptance candidate implemented. Tests cover real synthetic video/audio crossfade and layer export, stale revisions, overlap rejection, native-job media assembly and browser draft recovery. CI pending. Remaining advanced editorial UX: waveform, drag editing, synchronized composite preview, broader transitions, caption authoring and export presets. Do not certify beyond tested scope or merge main.

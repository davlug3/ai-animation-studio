# Wave 5 development acceptance

Required: frame-based video/audio tracks; verified media source pins; trimming, splitting and repositioning; crossfade overlap constraints; audio gain and mixing; undo/redo; local draft recovery; immutable saved revisions and stale-head rejection; durable export with frame-count verification; green Python/frontend/native/browser checks. Candidate pending CI. Video layers opaque; source audio explicit; local recovery limited to current browser; advanced preview and post-production controls remain open.

Advanced candidate: waveform peaks, wipe transition rendering, SRT content and manifest, preset validation, browser preset/caption/drag-drop checks. Render-backed playback reuses verified export; actual browser playback and scrubbing not separately exercised. Freeze pending CI.

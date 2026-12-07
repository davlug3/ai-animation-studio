# Session handoff — 2026-12-07

## Current status

- Branch: `main`
- Working tree: audit fixes are uncommitted.
- Latest commit: see `git log -1`.
- Active execution plan: `docs/PRODUCTION_PLAN.md`

## Latest completed work

- Added `studio/reel_probe.py` to project shot text bounds through the Blender camera and measure Reels safe-area compliance.
- Updated `studio/reel.py` to include measured safe-area checks in `qa_report.json`, improve text wrapping, and tune typography for 9:16 Reels.
- Added `studio/audio.py` and `studio/tts.py` for optional voiceover, music, and TTS audio.
- Added `studio/pipeline.py` as the prompt-to-preview director.
- Added `project.json`, `SKILL.md`, `pyproject.toml` and `LICENSE`.
- Wired an audio-present gate into `qa_report.json`.
- Expanded `tests/test_reel.py` and added `tests/test_pipeline.py`.
- Updated `TODO.md` with the latest checkpoint.

## Verification

- Runtime: Blender 5.0.1 CPU; local `ffmpeg`/`ffprobe` 8.0.1.
- Prior render: 360x640, 24 fps, 145 frames, 6.04 seconds.
- Audio end-to-end: `status=ok`, `audio=present`, `audio_gate=pass`; master and captioned master both have AAC audio.
- Pipeline end-to-end: `project.json` with 5 storyboard panels, 5 shots, classification, research, rights and gates.
- Packaging: wheel includes 3 schema files and 5 parameter files.
- Tests: `python3 -m unittest discover -s tests` -> 160 passed.
- Visual approval: still pending.

## Next actions

1. Visually review `output/reel-smoke-07/production.captioned.mp4` and the shot PNGs.
2. Approve or reject the research claims and rights metadata in `project.json`.
3. Review `/tmp/opencode/reel-final-proof-20261207/review/index.html`; image inspection is not available to this model.
4. Live-test the optional LLM planner and record planner provenance.

## Checkpoint — 2026-12-07 (rendered improve loop)

- Added `studio.pipeline improve-rendered`.
- Bounded safe-area rendered revision; fresh output per iteration; baseline preserved.
- Re-render + `probe_safe_area`; comparison review page.
- Actual `beat_p3` proof cleared in 2 iterations.
- Remaining human gates: research, rights, visual.

## Audio support

- `studio/audio.py` normalizes voiceover/music, mixes timed clips, and muxes AAC audio without re-encoding video.
- `studio/tts.py` provides opt-in `openai-compatible` and `command` TTS adapters.
- `studio.reel build` accepts `--voiceover`, `--music`, `--music-gain`, `--tts-provider`, `--tts-model`, `--tts-base-url`, `--tts-voice`, and `--tts-command`.
- `qa_report.json` now fails the audio gate when no mixed audio track exists.

## Audit fixes

- `pyproject.toml` and `MANIFEST.in` now ship `studio/schemas` and `studio/parameters`.
- `studio/reel.py` consumes the generated shotlist frame counts and records storyboard metadata.
- Storyboard panels influence per-beat material selection.
- `studio/research.py` finds verified web sources.
- `studio/video_providers.py` adds Flow/Runway manual adapters.
- `studio/pipeline.py` exposes `approve`, `critique`, `improve`, `improve-rendered`, `export`, `import`; supports `approve --visual`, `build --research`, `build --video-provider`, and the command provider.
- Added packaging, TTS and pipeline tests.
- Corrected Python 3.11+ and install documentation.

## Important limitations

- Safe-area verification is geometric, not aesthetic.
- Burned captions have not been visually inspected.
- Audio is only present when a voiceover, TTS source, or music file is supplied.
- The `final` render profile rendered at 1080x1920, 30 fps, 64 samples requested; visual approval is pending.
- Fluid simulation remains experimental on the current runtime.
# Next-session handover

**Read first:** `AGENTS.md`, `docs/PRODUCTION_PLAN.md`, `SKILL.md`, `HANDOFF.md`, `TODO.md`, `README.md`, current `git status`, `git diff`, `git log -5`, remote `origin/main`. Work on authorized host; fresh outputs; never overwrite accepted outputs; preserve unrelated changes; no secrets in repo. Commit/push only when requested + verify resulting remote Git state.

## Resume

- Branch `main`; remote `origin`.
- Implementation baseline `f3d5eb8`; docs checkpoint committed + pushed separately when `git rev-parse HEAD` advances. `origin/main` should match after push.
- Tests baseline **219**. Re-run full suite + JS + `git diff --check`; don’t rely on stale counts.
- Runtime on this host (probed 2026-12-07): Blender 4.0.2 (PRoot `ubuntu`), FFmpeg/FFprobe 9.1, Python 3.14.6, 8 cores, no GPU, ~1.5 GiB free. Recording: `output/runtime/runtime.json`; re-probe with `python3 -m studio.probe --output output/runtime`.
- Latest checkpoint: `TODO.md` 2026-12-07 runtime audit + release gate + D6 greenhouse. `output/d6-greenhouse-01/review/index.html` awaits human visual review.
- Documentation + checkpoint history `TODO.md`, `DECISIONS.md`, `ROADMAP.md`, `HANDOFF.md`, `HANDOVER.md`, `SKILL.md`, `README.md`, `docs/`.

## Choose what to do

Recommended next slice (without external keys):

```text
Take a new original prompt. Choose Creative Blender / Assisted external-AI / Convenience.
Create fresh output. Make one concrete scene or shot. Render/rendered output if Blender.
Inspect actual evidence. Revise one measured defect in new output. Run full checks. Commit/push if requested.
```

### Creative Blender

```sh
python3 -m studio.pipeline creative response.json output/fresh-scene --device CPU
python3 -m studio.pipeline creative-prompt --prompt "ORIGINAL BRIEF" output/fresh-scene-ai --provider command --provider-args trusted-adapter
```

- Validate supported schema + capability + original/licensed asset provenance.
- Real `.blend`, rendered frames, per-shot previews, `run.json`, `inspection.json`, `review`.
- **Don’t stop at primitives arranged as human form**; improve supported real geometry + materials + lighting + composition + animation + render QA when requested.
- **No generated-video substitution.**

### Assisted external AI

```sh
python3 -m studio.pipeline assisted new output/assisted/fresh-project --prompt "ORIGINAL IDEA" --app google-flow
python3 -m studio.pipeline assisted shots output/assisted/fresh-project --app google-flow
python3 -m studio.pipeline assisted add-output output/assisted/fresh-project --stage production --shot shot_01 --kind video --path /path/to/output.mp4 --rights licensed --consent approved --source "source + provenance"
```

- `/assisted`, `/studio#pipeline`, `/pipeline`; `reeler-assisted`; `reeler-pipeline assisted`.
- No Blender; no auto-drive; copy prompts to ChatGPT / Google Flow / Runway / Google Veo / other; return output + rights + provenance + observations.
- Revise named shot only; preserve accepted shots + baseline; explicit approvals.
- **Google Flow no verified official API**; separate `google-veo`, `runway-api`, `google-veo`, etc. not Google Flow API.

### Portable package

```sh
python3 -m studio.pipeline package --project output/reel/project.json --dest output/fresh-package
python3 -m studio.pipeline verify-package --bundle output/fresh-package
```

- Confirm source + licensed assets + retained stems + captions + QA + provenance + checksums + reproduction + rights + disclosure.
- Clean-directory rebuild + checksum verification + actual inspection; no generated-video replacement.

## Verification commands

```sh
python3 -m unittest discover -s tests
find review -name '*.js' -not -path '*/node_modules/*' -print0 | xargs -0 -n1 node --check
git diff --check
git diff --cached --check
```

Build wheel in fresh temporary output:

```sh
python3 -m pip wheel . --no-deps -w /tmp/opencode/reeler-wheel-fresh
```

Rendered test outputs (do not commit generated outputs):

```text
/tmp/opencode/reeler-creative-cli-test
/tmp/opencode/reeler-agent-v2-render
/tmp/opencode/reeler-audio-sync-d3-fresh
```

## Open blockers

- Actual human inspection/listening/approval; actual image-pixel inspection unavailable in current model.
- Factual + research + domain expert + rights + consent + attribution + disclosure verification.
- Full spoken-word + phoneme + lip synchronization; optional lexical transcription only when trusted recognizer configured; none tested locally.
- **D5 complete final render** + **D6 complete unrelated film** + production-quality full package + clean independent reproduction + acceptance.
- **D3 full audio/content sync + approval**; timing tested on synthetic local output; `audio=missing` + failed QA outputs intentionally remain failed.
- Live provider keys + permission + supported models + provider output + provider-specific verification.
- Google Flow no official API; ChatGPT/Claude keys; Runway + Google Veo keys; Runway + Veo model availability; no external generated test outputs.
- Arbitrary unsupported Blender operations; generated photoreal + licensed + audio + lip-sync + arbitrary scene claims.
- Full web + CLI + production readiness + cache invalidation + jobs + approvals + automatic revision scope + packaging details beyond implemented.

## Source map

- `studio/pipeline.py` convenience + `creative` + `creative-prompt` + `assisted` + revision + package CLI + rendered + audio.
- `studio/creative.py` `render_creative_response`, `render_creative_prompt`.
- `studio/planner.py` strict external-agent + provider `{brief,production,assets}` validation.
- `studio/director.py`, `studio/revision.py`, `studio/spec`, `studio/capabilities`, `studio/materials`, `studio/scene_v2`, `studio/render` Blender + inspection + revision.
- `studio/assisted.py` external-AI conversational sessions + prompt packs + artifacts + provenance + approvals + evaluation.
- `review/assisted.html`, `review/assisted.js`, `review/pipeline.html`, `review/pipeline.js`.
- `studio/reel.py`, `studio/audio.py`, `studio/audio_sync.py`, `studio/tts.py`; `rendered_script` in `reel`.
- `studio/video_providers.py`, `studio/provider_registry.py`, `studio/providers.py`, `studio/mockups.py`.
- `studio/package.py`.
- `SKILL.md`, `README.md`, `docs/external-agent.md`, `docs/ai-authoring.md`, `docs/PRODUCTION_PLAN.md`, `TODO`, `DECISIONS`, `ROADMAP`, `HANDOFF`, `HANDOVER`.

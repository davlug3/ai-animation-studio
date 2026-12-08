# Current session handoff — 2026-12-07

## Current status

- **Product:** Reeler; repo directory + Python package remain `ai-animation-studio` / `studio`.
- **Branch:** `main`
- **Remote:** `origin/main`
- **Implementation baseline:** `9c04d86` — `feat(assisted): group steps and add contract guidance`
- **Documentation checkpoint:** this handoff update; commit + push when checks pass. Latest revision at any time: `git rev-parse HEAD`.
- **Latest work (uncommitted at time of writing):** assisted suggestion-library modal, optional AI drafts against configured text providers, reusable native dialog, and settings modal conversion. Details in `TODO.md` latest checkpoint.
- **Working tree:** generated test output is not committed; source/test/doc changes from the suggestion-library pass are pending commit.
- **Active execution plan:** `docs/PRODUCTION_PLAN.md`; checkpoint recorded in `TODO.md`.
- **Handover for next session:** `HANDOVER.md`.

Recent implemented checkpoints on `main`:

1. `9c04d86` — Grouped assisted steps 2–10 into collapsible sections and added contract/guidance language.
2. `1d152f9` — Versioned pure-JSON assisted stage contracts, strict import/validate, schema CLI/API, and contract docs.
3. `f3d5eb8` — Creative Blender + Assisted external-AI modes; `creative`, `creative-prompt`, `assisted`; `/assisted`; shared CLI/API; `reeler-assisted`; docs + tests.
4. `8dc896b` — `creative` arbitrary supported agent-authored Blender v2 rendering without title-card/style/shot-count/copy-preset restrictions.
5. `f640623` — optional provider-invented scripts; rendered shotlist timing; captions + voiceover alignment; `audio_sync`; optional lexical transcription; shot-grid + packaging prerequisites + provider adapters.
6. `900fe07` — Runway + Google Veo; AI mockups; shot grid; atomic portable packages; provider/security.
7. `d56bc98`, `a88fd0a` — full pipeline workspace; persistent context + approved revision; research + rendered improvement + providers.

## Choose a mode

### Creative Blender

```sh
python3 -m studio.pipeline creative response.json output/my-creative-reel-01 --device CPU
```

- Input `{brief,production,assets}` validated against supported v2 schema + capability registry.
- Real Blender native scene + render + inspection + per-shot previews + review + revision.
- No required title-card, five shots, style pack, examples, copy truncation, or arbitrary unsupported features.
- Fresh output; preserve approved baselines; revise into new outputs.

### Creative Blender from a plain-language AI prompt

```sh
python3 -m studio.pipeline creative-prompt \
  --prompt "YOUR COMPLETE ORIGINAL BRIEF" output/my-ai-creative-reel \
  --provider command --provider-args trusted-agent-adapter
```

- Providers `command`, `ollama`, `openai-compatible`, `chatgpt`, `claude`.
- Provider invents supported content; Reeler validates + renders Blender.
- No generated-video shortcut.
- `render_creative_prompt` shared engine.

### Assisted external AI — explicitly no Blender

```sh
python3 -m studio.pipeline assisted new output/assisted/my-project \
  --prompt "YOUR COMPLETE ORIGINAL IDEA" --app google-flow \
  --duration 30 --aspect 9:16 --style "warm cinematic"
```

- `renderer="external-ai"`, `mode="assisted-ai"`, `blender_used=false`.
- Apps ChatGPT / Google Flow / Runway / Google Veo / other.
- Conversational `chat`, per-stage `prompt`, per-shot `shots`, `add-output`, targeted `revise`, explicit `approve`, `evaluate`, `show`.
- Per-stage prompts; per-shot production prompts + references + camera + motion + audio; research + fact check; storyboard/shotlist; audio; review; revision; final.
- Versioned pure-JSON stage contracts (`reeler.assisted.stage-input` / `reeler.assisted.stage-output`); strict validated imports; `assisted schema --stage ...`; see `docs/assisted-contracts.md`.
- Suggestion-library modal with 58 curated setup items; optional AI drafts use the first configured text provider and degrade safely to the local library. Suggestions only fill editable forms and are never approval.
- Outputs + local checksum + optional FFprobe + source + provenance + rights + consent + disclosure; no secrets.
- **No auto-driving ChatGPT/Google Flow/Runway/Google Veo.**
- **Google Flow has no verified official API in Reeler.**
- Explicitly chosen external-AI generated output is separate; not silently replace Blender output.
- Web `/assisted`, `/assist`, `/external-ai`; `/studio#pipeline` + `/pipeline` links; `reeler-assisted`; `reeler-pipeline assisted`; `studio-pipeline assisted`; `reeler assisted`; `python3 -m studio.assisted`.
- CLI aliases `reeler`, `reeler-pipeline`, `studio`, `studio-pipeline`.

### Convenience reel

Only when five short title cards + built-in styles are acceptable:

```sh
python3 -m studio.pipeline build --prompt "..." output/... --profile draft
```

### Simple pipeline vs convenience vs creative

- `studio.pipeline plan` + `build` uses optional `reel.plan_script_llm`, five title-card shots, simple generated storyboards, style packs, rendered shotlist + audio + caption checks, approvals + package.
- `creative` / `creative-prompt` full supported Blender scene, not convenience restrictions.
- `assisted` no Blender, external apps, not Reeler rendered output.
- No arbitrary unsupported content, production-quality guarantee, generated assets, generated-video substitution, or automatic approval.

## What changed since earlier `HANDOFF.md`

- Prompt-to-preview + research + storyboard + shotlist + audio + QA + mockups + shot grid + rendered revision.
- `rendered_script` + rendered `shotlist` + `audio_sync` + `captions.srt` + `production` + `production.captioned`.
- `audio_content_sync_gate` optional transcription; lexical checks only.
- `RunwayAPIProvider` + `GoogleVeoProvider`; Google Flow manual; ChatGPT + Claude + Ollama + OpenAI-compatible + trusted command; secret scrubbing.
- `package` + `verify-package` portable checksummed output.
- `SKILL` + README + TODO + DECISIONS + HANDOFF + HANDOVER updated.

## Verification recorded

- `python3 -m unittest discover -s tests` — **219 passed**
- All `review/**/*.js` `node --check` checks — passed
- `git diff --check` — passed
- `git diff --cached --check` — passed
- `python3 -m studio.probe --output output/runtime` — actual host: Blender 4.0.2 (PRoot), FFmpeg/FFprobe 9.1, Python 3.14.6, 8 cores, no GPU, ~1.5 GiB free; Cycles CPU usable; fluid experimental/unverified.
- Native release-gate smoke `output/runtime-smoke-03/reel` — draft 5×12 frames, 2.5 s, audio + sync gates pass, `release_gate=fail` with expected blockers; `package --require-release` refused; non-strict package verified 21 files.
- D6 `benchmarks/d6-greenhouse/response.json` → `output/d6-greenhouse-01` — 3×20 frames at 480x270/8 samples, CPU; structural inspection 3/3 pass; measured frames; review page + previews verified over HTTP. Visual approval pending.
- Wheel build + clean-venv checks — passed, including `reeler-assisted`
- Real Blender rendered test `/tmp/opencode/reeler-creative-cli-test`
- Real Blender scene test `/tmp/opencode/reeler-agent-v2-render`
- Real rendered timing test `/tmp/opencode/reeler-audio-sync-d3-fresh`
- Real HTTP `/assisted` + API test `output/assisted/assisted-web-test-2`
- Native `scene.blend`, rendered PNG + previews, `run.json`, `inspection.json`, `review`, `review.json`, `captions`, `audio_sync`, QA checks verified where outputs exist.
- Numeric/render checks are **not** visual, audio, factual, rights, or production acceptance.

Runtime on this checkout (probed, not assumed): Blender 4.0.2 via `proot-distro login ubuntu`; FFmpeg + FFprobe 9.1; Python 3.14.6; 8 CPU cores; no GPU; ~1.5 GiB free disk. Probe: `python3 -m studio.probe --output output/runtime`. Earlier records of Blender 5.0.1 / FFmpeg 8.0.1 are historical. No provider API keys currently needed for deterministic / agent-authored Blender or assisted manual modes.

## Remaining incomplete / blocked

- **Production-quality output is not guaranteed by prompt.** Actual generated scene quality requires supported assets + scene construction + rendered evidence + measured QA + targeted revision + human review.
- No actual **image-pixel inspection** in current model.
- No actual **human listening**, visual, caption, audio-sync, acoustic, phoneme, viseme, lip-sync, pronunciation, factual, research, rights, consent, attribution, disclosure, release, or visual approval unless separately recorded.
- No arbitrary generated scenes, photoreal guarantees, unsupported Blender operations, unlicensed assets, or external generated replacements.
- **Spoken-word content** only checked with optional trusted transcription; **no local recognizer** tested; lexical recall/precision not phoneme/lip sync.
- **Live provider testing blocked:** ChatGPT / OpenAI, Claude, Runway, Google Veo, Google Flow or other external apps require valid credentials + permission + supported model + acceptable provider terms. No secrets in repo.
- **Google Flow official API not verified**; manual/assisted only; no third-party auto-driving.
- **External-AI output** needs source + generated output + provenance + rights + consent + verification + human review.
- **Research/fact checking** not automatic semantic proof; human/domain expert verification required for factual/scientific.
- **D3** full speaking sync + audio content audit + visual/audio approval incomplete; earlier `audio=missing` outputs intentionally fail.
- **D5 complete final render** + **D6 complete unrelated film** + production-quality full package + clean-checkout independent review not verified.
- **Full web app** + **full CLI** incomplete; `assisted`, `creative`, `creative-prompt`, `render`, `render-shot`, `revision`, `package`, `providers`, `mockup`, `stage`, `shot grid`, etc. don’t imply every proposed screen/action/flag.
- **Provider scene generation** in `creative-prompt` uses `studio.planner` **original procedural only**; licensed local assets use `studio.director` + `blend_collection` + provenance + validation + rights. No arbitrary external assets injected by `studio.planner`.
- **No silent fallbacks** from unsupported content to title-card / generated video; failures are explicit.
- **Rendered output** presence + checksum + structural QA ≠ production acceptance.
- No cloud/paid service, generated video, API key, external upload, secrets, generated outputs, or approved outputs silently added.

## Next actions

1. Re-read `HANDOVER.md`, `AGENTS.md`, `docs/PRODUCTION_PLAN.md`, `SKILL.md`, current Git status + diff; check remote `origin/main`; preserve unrelated changes.
2. Choose output mode + scene + source/rights + production-quality acceptance checks + human verifier.
3. Run full regression + JS + `git diff --check` + wheel + real render/HTTP test in fresh output; inspect actual output if image/audio access is available; record exactly what was checked.
4. Fresh targeted revision for measured + observed defects; preserve stable IDs + accepted shots + baseline.
5. Package only after verified source + assets + captions + audio + QA + provenance + rights + reproduction + approval; verify checksums + clean directory rebuild.

---
name: reeler
description: Turn a plain-language prompt into production-oriented editable Blender scenes + renders, or conversational external-AI production; invent supported original content, verify, revise, package.
---

# Reeler skill

Use this skill when the user wants a short video, animation, reel, scene, storyboard, shotlist, audio plan, external-AI handoff, or full Blender production from a prompt. **Ask or infer which output mode they want; don’t silently force Blender.**

## Choose output mode

1. **Creative Blender** — editable native Blender + rendered output + inspection + revision. `creative` or `creative-prompt`.
2. **Assisted external AI** — no Blender; conversational per-stage prompts + outputs + provenance + revision for ChatGPT / Google Flow / Runway / Google Veo / other external apps. `assisted`, `/assisted`.
3. **Convenience reel** — only acceptable when five short title cards + built-in styles are fine.
4. **Factual/scientific** — verified sources + human expert + rights checks; don’t invent facts.

**Production-quality target** means specific intent, original/licensed assets, validated supported capabilities, real rendered evidence, measured QA, targeted revision, provenance + approvals—not a promise from a prompt. Unsupported content remains explicitly unsupported. **Mode boundary:** `creative*` renders Blender; `assisted` outputs external-AI handoffs + verified returned artifacts; it never claims Blender output. Generated video in `assisted` is separate explicitly chosen output, not silent replacement for Blender mode. No generated-video substitution in `creative*`.

### Assisted external AI workflow

```sh
python3 -m studio.pipeline assisted new output/assisted/my-project \
  --prompt "YOUR COMPLETE ORIGINAL IDEA; invent missing details if safe" \
  --app google-flow --duration 30 --aspect 9:16 --style "warm cinematic" \
  --output-type video
```

`--app`: `chatgpt`, `google-flow`, `runway`, `google-veo`, `other`. No provider key/Blender needed for local guidance. No secrets in session content.

```sh
python3 -m studio.pipeline assisted chat output/assisted/my-project \
  --stage intent --message "What details do we need? Make it emotional." --app chatgpt
python3 -m studio.pipeline assisted prompt output/assisted/my-project research --app chatgpt
python3 -m studio.pipeline assisted prompt output/assisted/my-project shotlist --app google-flow
python3 -m studio.pipeline assisted shots output/assisted/my-project --app google-flow
```

Stages: `intent`, `research`, `structure`, `script`, `storyboard`, `shotlist`, `audio`, `mockups`, `production`, `render`, `review`, `revision`, `final`. Per-shot stable IDs + prompts. Per stage copy prompt → external app → return output + provenance. Web `/assisted`, `/assist`, `/external-ai`, `/studio#pipeline` link; conversation + shot grid + output + revision + evaluation. Shared CLI + API. `python3 -m studio.assisted`, `reeler-assisted`, `reeler-pipeline assisted`, `studio-pipeline assisted`.

**App guides**

* **ChatGPT** research/fact-check + concept + script + storyboard + shotlist + audio + review; attach licensed references; verify sources/rights; no secrets.
* **Google Flow** per-shot video + image references + audio; choose supported model/settings + aspect + duration; download; return source/rights/provenance; **manual only; no verified official Flow API; no auto-driving**.
* **Runway** per-shot generated video + references; verify supported model + duration + aspect + audio + source + consent + provider terms; manual mode + separate optional Reeler `runway-api`.
* **Google Veo** verify product/model availability + settings + account/project permission + rights; manual app output or separate optional `google-veo`; don’t call Google Flow API.
* **Other** record app/model + version + exact prompt + settings + inputs + output + license + consent + disclosure.

Add outputs:

```sh
python3 -m studio.pipeline assisted add-output output/assisted/my-project \
  --stage production --shot shot_01 --kind video --path /path/to/shot.mp4 \
  --provider google-flow --model "user-selected" --rights licensed --consent approved \
  --source "licensed references + provider output" --notes "check sync"
```

Supported output kinds `text`, `transcript`, `image`, `video`, `audio`, `file`, `url`, `prompt`. Local output `path` must exist; SHA-256 + bytes + optional FFprobe; source URL recorded not factual/rights verified. Pasted content checked for accidental secrets. Source outputs don’t imply approval.

Targeted revision:

```sh
python3 -m studio.pipeline assisted revise output/assisted/my-project \
  --stage review --shot shot_03 --message "Fix lighting only; preserve shot_01 shot_02; render fresh; keep baseline."
```

Approve only verified items `--research --factual --rights --voice-consent --visual --audio --render --captions --release`. `approve` records explicit human claims; doesn’t independently verify. `evaluate`. Research/rights/factual/visual/audio + disclosure + output QA + human approval separate.

## Creative Blender workflow

### Creative mode — invention, distinctive scenes, arbitrary supported shots/styles, no required preset

Do not force `studio.pipeline build`, its five title-card shots, generated storyboards, copy clamps, or style packs. Use full Blender v2.

1. Read `docs/external-agent.md`, `studio.director contract`, `studio.capabilities`, `studio.planner request`, v2 schemas, and repo status. Check rights/provenance.
2. Invent original supported content; author `brief`, `production`, `assets`. Preserve `brief.prompt`; report approximations and unsupported capabilities. Do not pretend arbitrary unsupported effects, characters, assets, audio, or generated video are available.
3. Render into fresh output:

```sh
python3 -m studio.pipeline creative response.json output/my-creative-reel --device CPU
```

Equivalent shared `studio.director` route: `studio.planner import` → `inspect` → `execute`, into fresh project/output. Revise into **new** outputs preserving accepted baselines; `studio.director revise`, `--previous`. Inspect actual rendered output + `run.json` + `inspection.json` + `review` + QA. Structural/numeric QA is not visual/audio approval; use human review when available.

### Creative from AI prompt (configured provider)

```sh
python3 -m studio.pipeline creative-prompt \
  --prompt "YOUR COMPLETE ORIGINAL BRIEF; invent supported details" \
  output/my-ai-creative-reel --provider command \
  --provider-args trusted-agent-adapter
```

Providers `command`, `ollama`, `openai-compatible`, `chatgpt`, `claude`. `command` uses trusted argv JSON adapter; HTTP providers need `--model`, `--base-url`, local environment key. `render_creative_prompt`. No generated video shortcut. Validate + render + inspect + revise. No secrets in prompts/repo. Supported capabilities + asset/rights boundaries remain.

**Production scene checklist** (agent should actively inspect + revise, not merely render primitives): match prompt + style; original/licensed assets + UVs + provenance; scale + composition + framing + safe margins; real meshes + materials + lighting + environment + render settings; camera + shot pacing + transitions + motion + temporal continuity + artifacts; contact + collision + readability + exposure + color + artifacts; per-shot rendered evidence + measured QA + human visual + listening + factual/rights + release approval. Prefer reusable native Blender + supported operations; don’t hardcode scene-specific engines. Final package includes editable `.blend`, source + revision + assets + audio + captions + provenance + licenses + QA + reproduction.

### Convenience title-card pipeline — only when five short title cards + built-in styles are acceptable

1. Run `python3 -m studio.pipeline plan --prompt "..." --output project.json`.
2. Inspect `classification`, `research`, `rights`, `storyboard`, `shotlist` and `qa`.
3. Resolve blocked research or rights before publishing.
4. Run `python3 -m studio.pipeline build --prompt "..." --output output/reel --profile draft`.
5. Review the generated `production.captioned.mp4`, frames and `qa_report.json`.
6. Run `python3 -m studio.pipeline critique --project output/reel/project.json`.
7. Run `python3 -m studio.pipeline improve-rendered --project output/reel/project.json --dest output/reel-improved --max-iterations 3`.
8. Revise the project JSON and rebuild; never overwrite approved output.

**Video provider in Blender mode** `manual`, `flow`, `google-flow`, `runway`, `runway-api`, `google-veo`. `manual` / `flow` / `google-flow` record handoff provenance; `runway` uses documented Runway API when `RUNWAYML_API_SECRET` / `RUNWAY_API_KEY` + supported model + permission; `runway-api` requires key; `google-veo` uses documented Veo `predictLongRunning` when `GOOGLE_API_KEY` / `GEMINI_API_KEY` + currently supported `GOOGLE_VEO_MODEL` + permission. Google Flow itself remains manual-only; no verified Flow API. External generated video is separate optional output and can’t replace Blender in `creative*`. Use `assisted` for explicitly external-AI-only production.

**Existing Blender commands** `approve --research --rights --visual`, `improve`, `improve-rendered`, `critique`, `export`, `import`, `chat`, `chat-apply`, `context`, `context-add`, `mockup`, `mockup --ai-command`, `stage`, `render-shot`, `render`, `package`, `verify-package`, `creative`, `creative-prompt`.

## Contracts

* The external chat agent is the primary director.
* **Context persistence** `context/`, `brief.md`, `decisions.jsonl`, `summary.md`, `history/`, `context`, `context-add`.
* **Chat proposals** `chat`, `chat-apply --approve`; validated diff; nothing silently applied.
* Optional providers `command`, Ollama, OpenAI-compatible, ChatGPT, Claude; per-stage where adapters exist.
* AI-enhanced per-shot mockups require `mockups.provider=command` + trusted `command` (`{input} {output} {prompt}`); SVG baseline available. No secrets.
* Shot grid `/pipeline`, `/studio#pipeline`; per-shot `render-shot`; stable ids; pending visual approval.
* Audio checks `rendered` timing, contiguous captions, source matching, rendered/audio duration, output streams, captioned output, `audio_sync`; presence/timing not spoken/lip sync proof.
* Optional `transcription_command` / `--transcription-command` / `REELER_TRANSCRIPTION_COMMAND`; lexical recall/precision only; no phoneme proof; human listening.
* With `provider`, optional validated AI script planning rebuilds `reel` structure/storyboard/shotlist/audio; deterministic fallback + provenance. Full `creative-prompt` uses `studio.planner`.
* Blender is native renderer in `creative*`, not `assisted`. External video providers cannot replace Blender output in Blender mode; `assisted` is explicitly external-AI output.
* Factual claims require sources + human verification. Third-party assets + voice + music + generated output require rights + attribution + consent where applicable + disclosure. Visual + listening + release approvals manual + separate.

## Guardrails

* Do not claim end-to-end when any step was manual.
* Do not present draft as final or `ready_to_publish` without actual checks + explicit approvals.
* Do not substitute generated video for Blender output unless user explicitly chooses `assisted` external-AI mode; never silently.
* Do not invent unsupported renderer features, generated photoreal assets, provider features, facts, sources, licenses, consent, API support.
* Do not silently approve unverified claims, rights, generated output, audio, visuals, research, or release.
* Do not paste secrets into prompts, sessions, outputs, repo, provenance.
* Preserve accepted outputs + stable IDs; revise targeted changes in fresh outputs; no silently overwriting approved output.
* No claim actual browser/image/listening inspection unless actually performed + observed. Numeric QA separate.

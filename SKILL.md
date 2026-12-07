---
name: reeler
description: Turn a plain-language prompt into a classified, researched, storyboarded, shotlisted, audio-planned Blender preview.
---

# Reeler skill

Use this skill when the user wants a short video or animation from a prompt.

## Workflow

### Creative mode — invention, distinctive scenes, arbitrary supported shots/styles, no required preset

Do not force `studio.pipeline build`, its five title-card shots, generated storyboards, copy clamps, or style packs. Use full Blender v2.

1. Read `docs/external-agent.md`, `studio.director contract`, `studio.capabilities`, `studio.planner request`, v2 schemas, and repo status. Check rights/provenance.
2. Invent original supported content; author `brief`, `production`, `assets`. Preserve `brief.prompt`; report approximations and unsupported capabilities. Do not pretend arbitrary unsupported effects, characters, assets, audio, or generated video are available.
3. Render into fresh output:

```sh
python3 -m studio.pipeline creative response.json output/my-creative-reel --device CPU
```

Equivalent shared `studio.director` route: `studio.planner import` → `inspect` → `execute`, into fresh project/output. Revise into **new** outputs preserving accepted baselines; `studio.director revise`, `--previous`. Inspect actual rendered output + `run.json` + `inspection.json` + `review` + QA. Structural/numeric QA is not visual/audio approval; use human review when available.

### Convenience title-card pipeline — only when five short title cards + built-in styles are acceptable

1. Run `python3 -m studio.pipeline plan --prompt "..." --output project.json`.
2. Inspect `classification`, `research`, `rights`, `storyboard`, `shotlist` and `qa`.
3. Resolve blocked research or rights before publishing.
4. Run `python3 -m studio.pipeline build --prompt "..." --output output/reel --profile draft`.
5. Review the generated `production.captioned.mp4`, frames and `qa_report.json`.
6. Run `python3 -m studio.pipeline critique --project output/reel/project.json`.
7. Run `python3 -m studio.pipeline improve-rendered --project output/reel/project.json --dest output/reel-improved --max-iterations 3`.
8. Revise the project JSON and rebuild; never overwrite approved output.

Providers may be `command`, `ollama` or `openai-compatible`. Storyboard, shotlist and audio plan are rebuilt from agent/provider-invented script timing; scene illustration remains deterministic title-card rendering in this simple pipeline. Use `--research` to fetch and verify web sources. Optional AI script planning uses the `script` provider stage; failures fall back to deterministic output with recorded planner provenance.

Video provider `manual`, `flow`, `google-flow` or `runway` records a manual/assisted handoff with provenance; `runway` uses the documented optional Runway API when `RUNWAYML_API_SECRET` or `RUNWAY_API_KEY` is set. Explicit `runway-api` requires that key. `google-veo` uses the documented Google Veo `predictLongRunning` API when `GOOGLE_API_KEY` or `GEMINI_API_KEY` is set; select a currently supported `GOOGLE_VEO_MODEL`. Google Flow itself remains manual-only; no official Flow API or third-party auto-driving is claimed. External generated video supplements but never replaces Blender output.

Additional commands: `creative`, `approve --research --rights --visual`, `improve`, `improve-rendered`, `critique`, `export`, `import`, `chat`, `chat-apply`, `context`, `context-add`, `mockup`, `mockup --ai-command`, `stage`, `render-shot`, `package`, `verify-package`.

## Contracts

* The external chat agent is the primary director.
* **Context persistence**
  * `context/` files.
  * `brief.md`, `decisions.jsonl`, `summary.md`, `history/`.
  * `context`, `context-add`.

* **Chat proposals**
  * `chat` outputs a validated diff.
  * `chat-apply --approve`.
  * Nothing is silently applied.
* Optional providers: command, Ollama, OpenAI-compatible, ChatGPT, Claude; optional per-step providers where adapters exist.
* AI-enhanced per-shot mockups require `mockups.provider=command` plus a trusted `command` argv template (`{input} {output} {prompt}`); baseline SVG mockups remain available. No secrets in templates.
* Shot grid `/pipeline` and `/studio#pipeline`; per-shot `render-shot`; stable shot ids; pending visual approval.
* Audio checks include rendered shotlist timing, contiguous captions, source matching, rendered/audio duration, output streams, captioned output and `audio_sync`; presence/timing is not spoken-content or lip-sync proof.
* Optional `transcription_command` / `--transcription-command` / `REELER_TRANSCRIPTION_COMMAND` runs a trusted transcription CLI `{input}` → `{output}` and checks lexical recall/precision only; no phoneme synchronization. Human listening remains required.
* With `provider`, optional validated AI script planning rebuilds structure/storyboard/shotlist/audio; deterministic fallback and planner provenance are recorded. Without provider or agent-authored JSON, invention is not automatic.
* Blender is the native renderer. External video providers cannot substitute for Blender output.
* Factual claims require sources.
* Third-party assets require rights metadata.
* Voice requires consent metadata.
* Visual approval is manual and separate from numerical QA.

## Guardrails

* Do not claim end-to-end when a step was manual.
* Do not present a draft as final.
* Do not substitute generated video for Blender output.
* Do not silently approve unverified claims.
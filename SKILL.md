---
name: reeler
description: Turn a plain-language prompt into a classified, researched, storyboarded, shotlisted, audio-planned Blender preview.
---

# Reeler skill

Use this skill when the user wants a short video or animation from a prompt.

## Workflow

1. Run `python3 -m studio.pipeline plan --prompt "..." --output project.json`.
2. Inspect `classification`, `research`, `rights`, `storyboard`, `shotlist` and `qa`.
3. Resolve blocked research or rights before publishing.
4. Run `python3 -m studio.pipeline build --prompt "..." --output output/reel --profile draft`.
5. Review the generated `production.captioned.mp4`, frames and `qa_report.json`.
6. Run `python3 -m studio.pipeline critique --project output/reel/project.json`.
7. Run `python3 -m studio.pipeline improve-rendered --project output/reel/project.json --dest output/reel-improved --max-iterations 3`.
8. Revise the project JSON and rebuild; never overwrite approved output.

Providers may be `command`, `ollama` or `openai-compatible`. Storyboard, shotlist and audio plan are deterministic. Use `--research` to fetch and verify web sources.

Video provider `manual`, `flow`, `google-flow` or `runway` records a manual/assisted handoff with provenance; `runway` uses the documented optional Runway API when `RUNWAYML_API_SECRET` or `RUNWAY_API_KEY` is set. Explicit `runway-api` requires that key. `google-veo` uses the documented Google Veo `predictLongRunning` API when `GOOGLE_API_KEY` or `GEMINI_API_KEY` is set; select a currently supported `GOOGLE_VEO_MODEL`. Google Flow itself remains manual-only; no official Flow API or third-party auto-driving is claimed. External generated video supplements but never replaces Blender output.

Additional commands: `approve --research --rights --visual`, `improve`, `improve-rendered`, `critique`, `export`, `import`, `chat`, `chat-apply`, `context`, `context-add`, `mockup`, `mockup --ai-command`, `stage`, `render-shot`, `package`, `verify-package`.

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
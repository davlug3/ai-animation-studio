# Reeler

Development tracking: [PROGRESS.md](PROGRESS.md) · [DECISIONS.md](DECISIONS.md) · [ARCHITECTURE.md](ARCHITECTURE.md). Wave 1 introduces standalone foundation contracts and a SQLite durable job-state repository (not yet wired into production execution); existing user workflows remain unchanged. See progress for verification status.

Local-first, provider-independent AI-assisted Blender production framework for viral reels, motion graphics and 3D animation.

Reeler turns natural-language instructions into complete, visually coherent, editable Blender scenes: geometry, assets, materials, environments, lighting, cameras, animation, effects and rendering. AI plans and selects capabilities; the deterministic engine validates and executes specifications. The same engine is reused across unrelated scenes.

> The repository directory and legacy Python package modules remain `ai-animation-studio` / `studio`. The product name is **Reeler**. `reeler`, `reeler-pipeline`, `reeler-assisted`, `studio`, and `studio-pipeline` console scripts are provided; `studio-pipeline` remains the legacy alias.

## Vision

- Complete assistance in creating videos: motion graphics, animations, short-form video, and generally 3D video.
- Main use case: **viral reels made with AI that stand out from the crowd.** Also random videos, art and experimental motion graphics.
- Generate a (mostly) **full video concept from a single prompt**, or produce chunks (a script, a storyboard, a shotlist, a draft) and assist working artists.
- **Blender is the production tool**, used both for quick drafts and for full production.
- **Provider-independent:** external AI providers (ChatGPT, Claude, Google Flow and others) should be usable at every step.
- Runs as a **skill** inside AI agent software and as a **standalone framework**.
- **Persistent context:** a project remembers its brief, decisions, style and conversation across sessions and across providers.
- **Chatbox:** talk to the AI about a project from inside the app, and let it propose changes you approve.
- **Full interfaces:** a full-fledged local web app (GUI) and a complete CLI, both thin clients over the same engine.

## Status at a glance

The current repository provides a JSON-driven builder and renderer with experimental animation and editing tools. Automatic prompt-to-production orchestration is not yet complete. External AI agents can author the existing specifications; no bundled AI provider is required for shell-only use.

| Area | State |
|------|-------|
| JSON production spec v2: validate, build, render | Working |
| Prompt-to-preview director pipeline (research plan, script, storyboard, shotlist, audio, QA report) | Working, draft quality |
| Voiceover, TTS, music, audio mixing, captions (reel pipeline) | Implemented; phonemes and lip-sync are not |
| Local providers: Ollama and OpenAI-compatible endpoints | Implemented, with deterministic fallback |
| Rigid rigs, weighted humanoid meshes, motion sequencing, locomotion | Prototype |
| Facial expressions, mocap retargeting, deform rigs, timeline edits | Prototype |
| Browser review, parameter, timeline and viewport pages | Prototype |
| Per-shot mockups | Implemented (SVG drafts; optional AI-enhanced PNG through a trusted CLI adapter); live AI image providers are not bundled |
| Persistent project context (brief, decisions, history carried across sessions and providers) | Implemented for project-local CLI and web; provider-specific memory is not required |
| In-app chatbox for talking to AI about a project | CLI + web proposal/approval implemented |
| Full web app: dashboard, stage views, shot grid, timeline, viewport, approvals, job monitor | Partial; pipeline dashboard + responsive per-shot shot grid, timeline, viewport, render-shot and prototype pages exist; not every proposed screen/action exists |
| Unified CLI covering every pipeline stage, with machine-readable output | Partial (`stage`, `--from-stage`, `--to-stage`, `render-shot`, `mockups`; JSON output; per-stage `--shot`; not every stage is exposed yet) |
| ChatGPT, Claude, Google Flow, Runway and Google Veo adapters | ChatGPT + Claude implemented; optional Runway API + Google Veo implemented; Flow/Google Flow manual-only; no official Flow API is claimed |
| Packaged skills for ChatGPT, Claude and other agent hosts | Root `SKILL.md` implemented; per-host packages are planned |
| Automated render approval, content-fingerprint cache invalidation | Not implemented |

See [ROADMAP.md](ROADMAP.md) for authoritative priorities and acceptance gates. [TODO.md](TODO.md) preserves specialist animation work and historical audits.

## Three ways to drive it

| Mode | How |
|------|-----|
| **Prompt-driven** | `studio.pipeline` plans and builds a draft from a plain-language prompt. |
| **Chat-driven** | Iterate conversationally in Blender `/pipeline`, `/studio`, or separate external-AI `/assisted`; persistent context; validated proposal/approval + revision; `assisted chat`. |
| **UI-driven** | Browser pages for review, parameter editing, keyframe timelines and geometry viewing (prototype); a full web app is planned. |
| **Code-driven** | Author JSON productions + `creative`, `creative-prompt`, `assisted`, rendering, revision, packaging; shared engine; partial unified CLI; full CLI remains incomplete. |

All three operate on the same project files, so you can start from a prompt, tweak in the browser, and finish in code.

## The pipeline

```
Prompt
  |
  v
1. Research -> 2. Script -> 3. Storyboard -> 4. Shotlist
                                                  |
                                                  v
                                           5. Mockup per shot
                                                  |
                                 +----------------+----------------+
                                 v                                 v
                    6a. AI-enhanced mockups            6b. Full Blender production
                                 +----------------+----------------+
                                                  v
                                         7. Render / Download
```

1. **Research:** acts as researcher, proofreader and domain consultant; records a research plan and claim status. Source URLs can be checked, `verify_claim` checks lexical support, `verify_claim_deep` adds recency, possible contradiction and optional provider checks; human review verifies nuance.
2. **Script:** grounded in researched facts, or invented facts only where fiction needs them.
3. **Storyboard:** generated by AI, by Blender, or by any open-source CLI-compatible tool.
4. **Shotlist:** framing, camera, motion, duration and assets per shot.
5. **Mockup per shot:** a visual mockup for each shotlist entry. SVG draft mockups are generated; optional AI-enhanced PNG mockups use a trusted CLI adapter.
6. **Production:** full Blender production; AI-enhanced mockups assist planning and are not substituted for rendered Blender output.
7. **Render / download.**

Every stage can run on its own. Factual claims and third-party rights block publish until approved; visual approval remains manual.

### Assisted external-AI production: explicitly choose no Blender

**Assisted production** is Reeler's guided workflow for making videos with external AI tools — without Blender. Use it when you want to produce a reel using ChatGPT, Google Flow, Runway, Google Veo, Kilo Gateway, or another AI app, while Reeler keeps track of your brief, prompts, returned outputs, rights, approvals, and release checks.

Blender is **not** used in assisted mode (`renderer="external-ai"`, `blender_used=false`). Reeler never substitutes generated video for Blender output, and it never auto-drives external apps. You copy prompts into the external app, then paste the results back into Reeler.

#### When to use assisted mode
- You want to use ChatGPT, Claude, Google Flow, Runway, Google Veo, Kilo Gateway, or another AI app for generation.
- You don't want to install or run Blender.
- You want a structured, stage-by-stage workflow with human approvals at every gate.
- You need to track provenance, rights, consent, and disclosure for each output.

#### What you do (user workflow)

**1. Open `/assisted`**
```
python3 -m studio.editor_server
```
Then open `http://127.0.0.1:8088/assisted` (canonical) or `/assist` / `/external-ai`. Click **New session**, describe what you want to make, pick an external app (default: ChatGPT), length, aspect ratio, and output type. **Browse suggestions** opens a library of 58 curated briefs, styles, hooks, audiences, and constraints; an optional **AI drafts** tab can generate more starting points when a text provider is configured. Suggestions only fill editable form fields and are never approval.

**2. Answer the interview**
Reeler asks a short set of required questions per stage: where it will be published, audience, goal, length, tone, factual vs fiction, references, AI disclosure, voice consent, music license, and more. Answer them in the browser interview form. Later stages reuse your answers.

**3. Work stage by stage**
Ten guided stages appear in order:
1. Goal + constraints
2. Research + fact check
3. Concept + structure
4. Script + narration
5. Storyboard + references
6. Shotlist + production sheets
7. Audio + voiceover + music + SFX
8. Mockups + references
9. Generate per-shot video + assets
10. Collect outputs + assemble

For each stage, Reeler shows a copy-ready prompt. Paste it into your external app (or use in-chat mode if your provider supports it), then return the result. Reeler records the output, source, provider, model, rights, and consent.

**4. Set API keys (Settings panel)**
Click the **Settings** (gear) icon in the topbar. Paste API keys for the providers you plan to use:
- **Kilo Gateway** — OpenAI-compatible gateway at `ai-gateway.kilo.ai/api/v1`; access to hundreds of models including generous free tiers. Use `KILO_API_KEY` or `KILOCODE_API_KEY`.
- **OpenAI / ChatGPT** — `OPENAI_API_KEY`
- **Anthropic / Claude** — `ANTHROPIC_API_KEY`
- **Google / Gemini / Veo** — `GOOGLE_API_KEY` or `GEMINI_API_KEY`
- **Runway** — `RUNWAYML_API_SECRET` or `RUNWAY_API_KEY`
- **Ollama** — local, no key required (`OLLAMA_HOST`)

Keys are stored locally in a gitignored file (`output/secrets.json`), never committed, never shown in full in the UI (only masked last-4 characters). Use **Test connection** to verify a key before relying on it.

**5. Accept or revise outputs**
Each stage's output stays unapproved until you explicitly accept it. For shots, accept individual shots before treating them as final. Accepted shots are preserved; revisions target only named issues into fresh outputs while keeping the baseline.

**6. Record rights and disclosure**
Record AI disclosure, disclosure text, voice consent, music/image-video rights, attribution, and third-party sources (`Name | License | Source`). This is a record, not an approval — release approval remains a separate, explicit human decision.

**7. Review, approve, release**
Review actual outputs (full speed, slow motion, per shot), check facts, safe area, readability, continuity, audio sync, captions, rights, and disclosure. Record explicit approvals with a named reviewer. Only then package; `package --require-release` refuses a bundle whose fail-closed release gate fails.

#### What assisted mode does NOT claim
- **No auto-driving:** Reeler does not log into ChatGPT, Flow, Runway, Veo, or any other app for you.
- **No official Flow API:** Google Flow remains manual-only; no third-party auto-driving was added.
- **No visual/factual/rights approval:** Numeric checks, file existence, and recorded approvals do not verify quality, ownership, consent, or accuracy. Human review remains required.
- **No Blender output:** assisted mode produces external-AI artifacts only.

#### CLI alternative
Everything in the browser can also be done from the shell:
```sh
# Create a session
python3 -m studio.pipeline assisted new output/assisted/my-reel \
  --prompt "A 20s vertical teaser for a reusable water bottle" \
  --app chatgpt --duration 20 --aspect 9:16 --output-type video

# See interview questions for a stage
python3 -m studio.pipeline assisted questions output/assisted/my-reel --stage intent

# Record an answer
python3 -m studio.pipeline assisted answer output/assisted/my-reel \
  --question platform --value "YouTube Shorts"

# Get the JSON input contract for a stage
python3 -m studio.pipeline assisted prompt output/assisted/my-reel shotlist --mode handoff

# Import the external AI's JSON output (validated against the stage schema)
python3 -m studio.pipeline assisted stage-output output/assisted/my-reel shotlist \
  --json '{"contract":"reeler.assisted.stage-output","contract_version":1,"stage":"shotlist","status":"complete","summary":"Two-shot hook","data":{"shots":[{"id":"shot_01","title":"Hook","duration_seconds":3,"prompt":"..."}]}}'

# Print any contract schema
python3 -m studio.assisted schema --stage shotlist --kind output

# Record rights and disclosure
python3 -m studio.pipeline assisted rights output/assisted/my-reel \
  --json '{"ai_disclosure":true,"disclosure_text":"Made with AI assistance","voice_consent":"approved"}'

# Accept an output with a named reviewer
python3 -m studio.pipeline assisted approve-output output/assisted/my-reel OUTPUT_ID \
  --reviewer "Your Name" --note "Visual checked at full speed"

# Assemble and package (fail-closed release gate)
python3 -m studio.pipeline assisted assemble output/assisted/my-reel
python3 -m studio.pipeline assisted package output/assisted/my-reel output/packages/my-reel --require-release
python3 -m studio.pipeline assisted verify output/packages/my-reel --require-release
```

See `docs/assisted-agent.md` for the full agent workflow and safety rules, and `docs/assisted-contracts.md` for the pure-JSON stage input/output contracts.

### Creative rendering: no required examples, presets, title-card structure, or shot limits

The convenience pipeline above intentionally produces five short title cards. It is **not Reeler’s creative ceiling**. For invented scenes, arbitrary supported shots, custom pacing, camera, materials, lighting, motion, original styling, or no style pack, use agent-authored Blender v2 **Creative mode**.

```sh
# Discover supported operations/schema; invent original content.
python3 -m studio.planner request "YOUR COMPLETE IDEA"
# Author response.json: {brief, production, assets}
python3 -m studio.pipeline creative response.json output/my-creative-reel-01 --device CPU
```

Creative mode routes through `studio.planner.validate_response` + `studio.director.execute`. It accepts any production supported by Reeler’s actual v2 schema/capability registry; it rejects unsupported operations/assets rather than truncating or silently downgrading to a title card. No example content, `clean-explainer` / `editorial` / `cinematic` style pack, fixed five-shot structure, or copy limits are imposed by `creative`. Agent/provider invention remains possible; engine support remains the boundary. Fresh outputs; revise into new outputs preserving approved baselines.

### Per-shot mockups and shot grid

```sh
# SVG baseline per shot
python3 -m studio.pipeline mockup --project output/reel/project.json --output output/reel/mockups --shot p1

# Optional AI-enhanced PNG per shot through a trusted local CLI.
# Argv placeholders: {input} {output} {prompt} {text}. No shell is used; no secrets belong in this template.
python3 -m studio.pipeline mockup --project output/reel/project.json --output output/reel-ai-mockups \
  --ai-command 'my-image-tool {input} {output} {prompt}'
```

Registered shared CLI/web/provider configuration:

```sh
python3 -m studio.pipeline providers --project output/reel/project.json \
  --set-stage mockups --provider command --command 'my-image-tool {input} {output} {prompt}'
python3 -m studio.pipeline stage --project output/reel/project.json --stage mockups
```

The web shot grid at `/pipeline` (also `/studio#pipeline`) shows per-shot thumbnails, storyboard/camera direction, timing, frame range, audio/animation fields, rendered frames, editable scene links, per-shot render actions and pending approval. The shared API is `GET /api/pipeline/shots?id=PROJECT`.

### Portable packages

```sh
python3 -m studio.pipeline package --project output/reel/project.json --dest output/reel-portable
python3 -m studio.pipeline verify-package --bundle output/reel-portable
```

Packages are created in a fresh directory and never overwrite approved outputs. They retain `project.json`, `context/`, editable per-shot `render/*/scene.blend`, retained audio, captions, QA, production/captioned masters, mockups, review evidence, licenses/provenance, runtime version, reproduction instructions and SHA-256 checksums. Credentials, provider secrets, caches, `context/providers.json`, known machine paths, render-frame caches and temporary outputs are excluded. Checksums are not factual, rights, audio-sync or visual approval. See `REPRODUCTION.md` inside each package.

## Provider support

Each step is designed to accept an external AI provider through a provider abstraction, so providers can be mixed per step.

| Provider | Status |
|----------|--------|
| Ollama (any local model) | Implemented |
| OpenAI-compatible endpoint (local base URL) | Implemented |
| ChatGPT / OpenAI-compatible | Implemented |
| Claude | Implemented (Anthropic messages API; API key from environment) |
| Google Flow | Manual adapter; no official Flow API or auto-driving claim |
| Runway | Manual adapter by default; optional documented Runway API when `RUNWAYML_API_SECRET` or `RUNWAY_API_KEY` is set |
| Runway API | Documented async `image_to_video` / `text_to_video`; key-gated; not live-tested without provider access |
| Google Veo | Optional documented `predictLongRunning` adapter; `GOOGLE_API_KEY` or `GEMINI_API_KEY`; select a currently supported `GOOGLE_VEO_MODEL`; not live-tested |

Planning uses JSON-only output and falls back to deterministic heuristics if the provider fails. Providers without an API should be supported through manual hand-off (copy the prompt out, paste the result back).

## Interfaces (planned)

Today the pieces are scattered: `studio` for validate/build/render, `studio.pipeline` for prompt-to-preview, `studio.editor_server` for a handful of prototype pages, and many Blender scripts. The goal is two complete, consistent front ends over one engine.

**One engine, many clients.** The web app, the CLI, the chatbox and external agents all talk to the same local engine API. Anything you can do in one you can do in the others, and all of them read and write the same project files. Everything stays local-first: the server binds loopback by default, and no account or cloud service is required.

### Web app (GUI)

A full local web application, growing out of the existing review, editor, timeline and viewport pages.

* **Project dashboard:** list, create, open and duplicate projects; see stage status at a glance.
* **Pipeline view:** one workspace per stage (research, script, storyboard, shotlist, mockups, production, render), each editable by hand or by AI, with stages re-runnable independently.
* **Shot grid and shot detail:** thumbnails per shot, camera, timing and animation tracks, with draft re-render per shot.
* **Timeline and viewport:** keyframe editing and an interactive 3D view of completed builds.
* **Approvals queue:** one place for the gates that require a human: factual claims, third-party rights and visual approval.
* **Job and render monitor:** live progress, logs, cancel and retry, device selection (CPU, CUDA, OPTIX).
* **Asset and style library:** catalog browsing with licensing info, style packs, reusable characters and rigs.
* **Context and chat panel:** view and edit persistent project context, and talk to the AI (see Chatbox below).
* **Provider settings:** choose providers per step, test connections, set local model endpoints. Secrets are never written into project files.
* **Open in Blender:** jump from any shot to its editable `.blend` file.

Open decision: the front-end stack. The engine currently has no required Python packages, so the web app should be an optional layer that does not make the core depend on it.

### CLI

A single entry point covering the whole pipeline, usable by people, scripts and AI agents.

```sh
# Proposed commands (not final; existing commands are listed in Quick start)
studio new "A short explainer about why the sky is blue"
studio run --from research --to shotlist
studio mockup --shot 3
studio build --shot 3 --profile draft
studio render --shot 3 --device CPU
studio approve claims
studio chat
studio serve                      # launch the web app
studio providers list|test
studio context show|edit
studio jobs list|logs|cancel
studio export --format mp4
```

Intent:

* **Every stage addressable:** run, resume or re-run any stage or shot, with `--from` and `--to` ranges.
* **Machine-readable:** `--json` output, stable exit codes and a non-interactive mode, so agents and CI can drive it reliably.
* **Interactive when wanted:** progress display, confirmations before destructive actions, shell completion.
* **Same gates as the GUI:** claims, rights and visual approvals cannot be skipped by flags.
* **Backward compatible:** `studio validate|build|render` and `studio.pipeline` keep working.

## Context persistence

Project-local persistent context. `plan`, `build`, `chat`, `approve`, and `context-add` read and write project context; `chat` uses the persistent packet. A project can close, switch providers, or be handed to another agent without moving memory into provider storage.

Implemented:

* **Lives in the project, not in a provider.** Context is plain files beside `project.json`, so it is local-first, diffable and Git-friendly. It never depends on a provider's own memory feature.
* **What it holds:** creative brief, style pack choices, approved and rejected decisions with reasons, research notes and claim status, rights notes, open questions, rolling summary, history.
* **Provider-independent assembly:** Reeler builds a context packet for Ollama, OpenAI-compatible, ChatGPT, Claude, command, or manual copy-paste hand-off. Flow/Google Flow remains manual; Runway API and Google Veo are optional key-gated video providers.
* **Two scopes:** per-project context is implemented; optional user-level `~/.reeler/providers.json` provider preferences are supported.
* **Safe by default:** no API keys or secrets are stored; provider registry sanitization removes secret-like keys; users can inspect, edit or delete any entry.

Current layout:

```
<project>/
  project.json
  context/
    brief.md          creative brief and goals
    decisions.jsonl   approvals, rejections, reasons, timestamps
    summary.md        rolling summary for provider prompts
    history/          chat transcripts per session
    context.json
    providers.json
```

Staleness-aware references and bounded-summary compaction are not fully implemented.

## Chatbox

A chat interface for talking to the AI about a project, instead of only running one-shot commands.

Implemented:

* **Where:** Pipeline web panel served by the loopback-only local server; `studio.pipeline chat`, `chat-apply`, `context`, `context-add`.
* **Provider choice:** pick provider per conversation or per step where adapters exist. Manual hand-off is supported for providers without an API.
* **Grounded in the project:** chat receives persistent context plus current spec; pipeline can refer to shots by stable IDs.
* **Proposes, never silently applies:** proposed changes arrive as validated diffs and are applied only after `approve`.
* **Can start work:** Pipeline web `render`, `render-shot`; `improve-rendered`, `revise`, `approve`, `export`, and `import` are available through CLI/shared engine.
* **Persistent:** approved/rejected decisions are saved to project context; conversation transcripts per session are not fully persisted.
* **Respects existing gates:** factual claims, third-party rights, visual approval, render gates cannot be bypassed by chat.

## Use as a skill or as a framework

- **As a skill:** `AGENTS.md` is guidance for automated agents. An agent can author the existing JSON specifications and call the CLI. Packaged skills per host are planned.
- **As a standalone framework:** run everything locally from a shell. No API keys or paid services are needed.

## Quick start

Install Python 3.11+ and Blender. No Python packages are required for source-tree use.

For an installed app:

```sh
python3 -m pip install .
studio validate projects/demo/production.json
studio-pipeline plan --prompt "A short explainer" --output project.json
```

From the source tree:

```sh
python -m studio validate projects/demo/production.json
python -m studio build projects/demo/production.json --blender blender
python -m studio render projects/demo/production.json --blender blender
```

Use `--blender /path/to/blender` (Windows executable paths are also supported on Windows). WSL users invoking Windows Blender need paths accessible to Windows and a native Windows Python invocation, or should use native Linux Blender. `--device CPU`, `CUDA` or `OPTIX` selects Cycles execution; unsupported GPU configurations fail rather than silently falling back. Each shot is a separate `.blend` file; existing rendered frames are retained. Use a fresh output directory after scene changes (automatic content fingerprint invalidation is not implemented).

Demo: two shots of a geometric robot in a studio. It demonstrates reusable geometry, lighting, camera animation and headless rendering, not finished film-quality acting.

Colab is optional: open `notebooks/production.ipynb`, mount Drive if desired, install Blender, and invoke the same commands. Keep assets and outputs on persistent storage to survive session termination. Use Git for code and small specifications; do not commit large assets or renders.

## Prompt-to-preview pipeline

The director layer turns a plain-language prompt into a canonical project and a Blender draft:

```sh
python3 -m studio.pipeline plan --prompt "A scientific explainer about why the sky is blue." --output project.json
python3 -m studio.pipeline build --prompt "A scientific explainer about why the sky is blue." --output output/reel --profile draft
```

The build emits `project.json`, editable `.blend` scenes, `production.mp4`, `production.captioned.mp4`, captions, audio stems and `qa_report.json`.

The pipeline records:

* Video classification: artistic, factful, fiction, scientific or hybrid.
* Research plan and claim status.
* Structure, script, storyboard and shotlist.
* Audio plan and rights metadata.
* Style pack and anti-slop gates.

For free or small local models, point `--provider ollama` at any local Ollama model, or use `--provider openai-compatible` with a local base URL.

### Rendered shot timing and audio synchronization

Per-shot `shotlist[].frames` drives actual rendered duration; rendered shot timing is reused for captions, voiceover cue scheduling, and QA. Five shots need not each have equal length. Existing source projects and rendered outputs are not rewritten.

Every rendered reel records `audio_sync` in `qa_report.json`: contiguous SRT timing, source-caption match, caption ending vs rendered duration, rendered audio/video duration, output streams, captioned-master presence, and mixed-source presence. `audio_sync_gate`, `audio_timing_sync_gate`, and `audio_content_sync_gate` are separate. **Presence + timing checks are not proof of spoken-word accuracy, acoustic timing, phoneme/viseme alignment, lip synchronization, caption visual appearance, or listening approval.**

Optional spoken-content verification uses an explicitly trusted local transcription CLI, not shell execution:

```sh
python3 -m studio.pipeline build ... \
  --transcription-command 'my-transcriber {input} {output}'
```

The command must read `{input}` audio and write plain text to `{output}`. Reeler checks **lexical recall/precision against generated voiceover**, not phoneme synchronization or pronunciation. Equivalent `transcription_command`, `render-shot`, `stage`, and `REELER_TRANSCRIPTION_COMMAND` paths are supported. With no transcription command, `audio_content_sync_gate=not_checked`; human listening remains required.

### Rights, consent and release gate

Every reel build writes `release.json` and reports `release_gate`, `release_blockers` and `ready_to_publish` in `qa_report.json`. The gate is fail-closed: missing licenses, missing voice/music consent, undeclared AI disclosure, unnamed reviewer or missing human approval block publication. Nothing is auto-approved.

```sh
python3 -m studio.pipeline build --prompt "..." --output output/reel \
  --voiceover vo.wav --music music.wav \
  --voice-license original --voice-consent approved \
  --music-license cc0 --music-consent approved \
  --ai-disclosure true --disclosure-text "Synthetic voice; procedural 3D scenes." \
  --reviewer "Reviewer Name" --approve-rights --approve-voice-consent --approve-music
```

Only a human should pass approval flags. `package --require-release` and `verify-package --require-release` refuse a bundle whose release gate fails; package verification also rejects a checksum mismatch against the release manifest's recorded outputs. The gate checks metadata and explicit approvals — it cannot verify ownership, consent, facts, quality or visual appearance.

### AI-authored content

The simple renderer invents no content unless a provider is configured. With `--provider`, Reeler uses optional `reel.plan_script_llm` for the `script` stage (also independently runnable through `stage --stage script` or registered `script` provider), then rebuilds structure, storyboard, shotlist, audio timing, and captions. Provider output is validated; failures use deterministic fallback with `_planner`, `_planner_provider`, `_planner_error`, and related provenance fields; provider error contents are not retained. No provider key is required. Agents can also author canonical `project.json`, revise validated proposals, or use `docs/external-agent.md` for real agent-authored Blender v2 scenes.

## Working without an AI agent

Everything in this repo is runnable from a shell. The examples below use `python3`; substitute `python` if your system provides that alias and lacks `python3`.

### 1. Validate, build and render a production

```sh
python3 -m studio validate projects/schema-demo/production.json
python3 -m studio build projects/schema-demo/production.json --output output/schema-demo
python3 -m studio render projects/schema-demo/production.json --output output/schema-demo
```

The same three commands work for `projects/demo`, `projects/rig-demo`, `projects/humanoid-demo`, `projects/locomotion-demo`, `projects/travel-demo` and the other project directories. Generated `.blend` files, frames and review media live under `output/`, which is gitignored. Use a fresh `--output` directory after changing a spec or asset: frame-cache invalidation is not automatic.

### 2. Run the checks

```sh
python3 -m unittest discover -s tests
```

Blender-side audits are scripts run inside Blender against a generated scene. For example:

```sh
blender -b output/upright-body/body.blend --python-exit-code 1 \
  --python scripts/audit_deformation.py -- output/upright-body/deformation-audit.json
blender -b output/upright-body/body.blend --python-exit-code 1 \
  --python scripts/audit_rotation_steps.py -- output/upright-body/rotation-steps.json
```

Numerical checks are smoke tests; they do not establish visual quality.

### 3. Use the browser pages

```sh
python3 -m studio.editor_server
```

Then open `http://127.0.0.1:8088/`. The server binds loopback only and serves `output/` as its web root:

* `/` — motion/facial review page, driven by `output/review.json`
* `/studio#pipeline` — Reeler pipeline dashboard; `/pipeline` standalone pipeline view
* `/editor.html` — parameter editor, backed by `/api/modules` and `/api/jobs`
* `/timeline.html` — keyframe timeline editor
* `/viewport.html` — interactive geometry viewer for completed builds

A clean clone has an empty `output/`, so the pages need data before they are useful: build/render a demo first, or copy an existing `output/` directory. The editor discovers modules from `studio/parameters/*.pipeline.json` and reads the matching definition from `output/parameters/`; copy new definitions there if you add a module.

### 4. Tune parameters without editing Python

Definitions live in `studio/parameters/*.json`. Each field has `min`, `max`, `step` and `default`, and validation rejects out-of-range or off-step values. Pass an override JSON file as the second argument to a Blender script:

```sh
printf '{"smile":0.8,"blink_period":32}\n' > /tmp/facial-settings.json
blender -b output/upright-body/body.blend --python-exit-code 1 \
  --python scripts/add_facial_rig.py -- output/facial-body /tmp/facial-settings.json
```

The same convention applies to `scripts/lock_mocap_upright.py`, `scripts/continuous_body_upright.py` and `scripts/build_deform_rig.py`. Exported configurations from the browser editor are plain JSON and can be passed to these scripts the same way.

### 5. Advanced mocap and facial example

This chain operates on a prebuilt scene with stable object IDs (`hero`, `hero.rig`, shoe meshes, and so on). The example source `output/retarget-grounded/scene.blend` is generated locally and gitignored, so a fresh clone cannot reproduce it verbatim — use an existing `output/` directory or prepare a compatible base scene first. From a full working copy:

```sh
blender -b output/retarget-grounded/scene.blend --python-exit-code 1 \
  --python scripts/retarget_mocap.py -- output/retarget-grounded
blender -b output/retarget-grounded/grounded.blend --python-exit-code 1 \
  --python scripts/lock_mocap_upright.py -- output/upright-motion
blender -b output/upright-motion/locked.blend --python-exit-code 1 \
  --python scripts/continuous_body_upright.py -- output/upright-body
blender -b output/upright-body/body.blend --python-exit-code 1 \
  --python scripts/add_facial_rig.py -- output/facial-body
```

Render matched review views with `scripts/render_review.py` (full body) or `scripts/render_facial_review.py` (portrait). Both take an output directory and a frame list or `all`, for example:

```sh
blender -b output/facial-body/body.blend --python-exit-code 1 \
  --python scripts/render_facial_review.py -- output/facial-preview all side,front,quarter
```

To publish a new review version, add its paths to `output/review.json` and copy the updated `review/` files into `output/`. Never present media as ready until every referenced file exists and the server responds.

## Repository layout

```
studio/            engine: validator, builder, renderer, pipeline, editor server
studio/schemas/    JSON Schema Draft 2020-12 definitions
studio/parameters/ tunable parameter definitions
scripts/           Blender-side scripts: rigs, retargeting, audits, demo generators
projects/          example productions (demo, schema-demo, rig-demo, ...)
notebooks/         optional Colab notebook
tests/             unit tests
review/            review pages copied into output/
output/            generated .blend files, frames, media (gitignored)
```

## Production specification v2

The original v1 demo is retained for compatibility. New productions should use `projects/schema-demo/production.json` and its sibling `assets.json` as a starting point.

```sh
python -m studio validate projects/schema-demo/production.json
python -m studio build projects/schema-demo/production.json --output output/schema-demo
python -m studio render projects/schema-demo/production.json --output output/schema-demo
python -m unittest discover -s tests
```

The JSON Schema Draft 2020-12 definitions live in `studio/schemas/`. The dependency-free runtime validator implements the subset used by these definitions, plus cross-reference, hierarchy and timing checks. It is not a general-purpose JSON Schema implementation.

- Asset catalog: stable IDs, material definitions, licensing, procedural parts or a named collection from a project-relative .blend file. Imported collections are instanced as a whole; they are not yet internally rig-addressable.
- Scene: reusable asset instances with independent transforms, area lights and world strength.
- Shot: scene reference, duration in frames, camera focal length, camera keyframes and object/part animation tracks. Each shot produces an editable Blender file.
- Coordinates are Blender Z-up, metres, XYZ vectors; Euler rotations use degrees. Primitive parts have unit dimensions before scale; their static scale describes mesh dimensions, not pivot scale. Part positions and rotations are local to the parent pivot. Animated part scale applies to the pivot and its descendants. Animation keys specify absolute local values. Frames are 1-based.
- Keep the catalog and referenced files beneath the production directory for portable execution. Imported .blend files should be self-contained with packed textures.
- Use a fresh output directory after changing production or asset content. Existing frame cache invalidation is not automatic. Preview quality is intentionally low in the example.
- Termux: install Blender in an Ubuntu PRoot container named `ubuntu`; the CLI automatically uses it if native Blender is unavailable. Local desktops and Colab use native Blender. The project does not depend on Colab.

The v2 production specification itself does not describe skeletal rigs, constraints, retargeting, facial animation, dialogue, physics or texture cataloging. Those are implemented by separate prototype scripts and their own parameter definitions; automated render approval and synchronized video export are still absent.

## Rigid skeletal animation

See `projects/rig-demo/` for a reusable articulated character with four bones, FK rotation limits, a two-bone IK chain, a pole target, and a named motion clip. Bone rest coordinates and IK target positions are asset-local, in metres; rotation values are degrees in local XYZ bone axes. Rigid parts bind to a bone while retaining their authored rest pose. Each shot may select one named clip per character instance, with a 1-based start frame. Clips hold their endpoint poses outside their active interval. Motion blending, retargeting, weighted skin deformation and organic character rigs are not yet supported.

```sh
python -m studio validate projects/rig-demo/production.json
python -m studio build projects/rig-demo/production.json --output output/rig-demo
python -m studio render projects/rig-demo/production.json --output output/rig-demo
```

Run `scripts/check_rig.py` inside Blender against each generated rig-demo scene to verify IK tracking throughout the shot, authored FK limits and rigid part attachment. This is a numerical smoke test, not a visual quality test.

## Weighted humanoid meshes

The optional asset `skins` field defines mesh vertices, polygon faces, materials, and normalized per-vertex bone weights in asset-local rest coordinates. Blender creates vertex groups and a volume-preserving Armature modifier. Rigid and skinned geometry may coexist on one rig. The example has 16 bones and separate stylized body meshes; it is not a finished anatomical character or automatic skinning system.

```sh
python scripts/generate_humanoid_demo.py
python -m studio validate projects/humanoid-demo/production.json
python -m studio build projects/humanoid-demo/production.json --output output/humanoid-demo
python -m studio render projects/humanoid-demo/production.json --output output/humanoid-demo
```

Run `scripts/check_skin.py` inside Blender on each humanoid-demo shot to check vertex motion, weight normalization, finite coordinates and rest-pose recovery. Use fresh output directories when modifying asset content. No new dependencies are required.

## Motion sequencing and locomotion

Multiple clips may be scheduled per character with `motions` entries. Overlapping pairs crossfade using smoothstep weights and frame-sampled Euler/IK channels. Three-way overlaps and nested intervals are rejected. Gaps hold the last pose; channels missing from a clip use their default rest values. This is not yet quaternion blending, retargeting or a physics-based gait solver.

`projects/locomotion-demo` demonstrates idle, walk and run transitions in place. `projects/travel-demo` demonstrates flat-ground forward walking using synchronized root translation, vertical bob and stance ankle targets. Regenerate the examples with `scripts/generate_locomotion_demo.py` and `scripts/generate_travel_demo.py`. Run `scripts/check_travel.py` inside Blender on the travel-demo shot to measure IK accuracy and stance ankle displacement. This does not verify shoe orientation, sole contact, collision avoidance or dynamic balance.

## Design principles

1. **Prompt in, video out, but every step is optional and inspectable.**
2. **One project state, many interfaces.** Prompt, UI and code never diverge.
3. **No provider lock-in.** Any step can be swapped to a different AI.
4. **Facts first.** Research precedes scripting; fiction is labeled as fiction.
5. **Open tools where possible.** Blender and CLI-compatible open-source tools are preferred.
6. **Assist artists, don't replace them.** Drafts and chunks are first-class outputs.
7. **Context belongs to the project.** Memory travels with the files, not with a provider, and the user can always read and edit it.
8. **The AI proposes, the engine validates, the user approves.**
9. **One engine, many clients.** The web app, CLI, chat and agents are thin front ends over the same engine and project files.


### Experimental Wave 1 services
Developer-only modules now include a durable job callback runner, read-only job status/event API and versioned media contracts. Existing production flows do not yet enqueue these jobs automatically. See PROGRESS.md for verification and limitations.


Wave 1 batch 4 adds experimental project revision storage, shared submission services, artifact verification, native callback and returned-media adapters, and React workspace navigation source. These developer foundations do not replace existing production workflows. See PROGRESS.md for integration and verification limits.


### Experimental native runtime CLI
With an existing validated native project directory, use:

```sh
python -m studio.production_runtime import-native my-project path/to/native-project
python -m studio.production_runtime submit-native my-project REVISION_ID
python -m studio.production_runtime run-native-once
python -m studio.production_runtime status JOB_ID
python -m studio.production_runtime events
```

The import returns a revision ID and submission returns job IDs. The run-once command explicitly executes a queued native job using the configured local Blender installation and existing director defaults. Input snapshots are checksum-verified; output remains subject to human review. This experimental path has not been native-runtime verified yet. The existing CLI and web workflows are unchanged.


### Hosted runtime verification
The Runtime smoke GitHub Actions workflow runs a small native CPU render and browser smoke on the foundation branch or manual dispatch. Download native-smoke-evidence and browser-smoke-evidence from the workflow run. This is not final-quality or GPU verification. The experimental job monitor and job-control API require the rebuilt frontend; workers still run explicitly. Cache manifests and result registration are developer foundations; no automatic reuse or paid provider calls occur.


Hosted smoke evidence revealed a likely filesystem access-time false positive after successful native rendering; the verifier now ignores atime changes and awaits rerun confirmation. Experimental provider preflight and callback modules require explicit approval and a trusted cost estimate. They are not wired to the default runtime and do not enforce provider billing or hard process limits.


Hosted regression and runtime smoke passed for batch 7. Batch 8 introduces bounded POSIX native execution and an experimental external worker API with trusted provider registry, explicit authorization and cumulative estimated-cost reservations. Windows bounded runtime and live provider verification remain pending; existing legacy director can still be used. Estimated cost caps are not guarantees of actual provider billing.


Experimental native media reuse: add `--cache-identity YOUR_PINNED_RUNTIME_ID` to `python -m studio.production_runtime run-native-once`. The identity must cover code, Blender, FFmpeg, dependencies, hardware and settings; change it whenever these change. Default execution is uncached. Cache hits copy verified media into a fresh attempt and retain pending approval; they do not generate fresh inspection/review pages. Do not use incomplete identities for production acceptance.

Batch 10 adds operator billing reconciliation, managed provider operation tracking, bounded streaming downloads and optional native CLI flags `--max-memory-bytes` and `--max-file-bytes`. These are per-process/per-file limits, not aggregate quotas. Local polling cancellation does not cancel a remote paid task. The job monitor shows artifact manifests and explicit reconciled retry. See WAVE1_AUDIT.md; release acceptance remains open.

Completed production jobs now expose registered image/video/audio review links in the job monitor. The server verifies the artifact checksum before serving it and blocks generic GET/HEAD access to named private storage. Full media streaming and security acceptance remain pending.

The production monitor can queue imported native projects and review registered media using single-range streaming. Optional native flags `--aggregate-memory-bytes` and `--aggregate-output-bytes` enable sampled watchdogs, not hard aggregate quotas. Remote cancellation service requires an adapter implementing cancellation; current built-in provider remote endpoints are not wired. No paid calls occur by default.

Wave 1 hosted baseline (ee9d42e) passed regression and runtime smoke. Wave 2 will unify the production workspace; existing native and assisted workflows remain supported. This is not a production security certification; paid provider, GPU/Windows and hard aggregate isolation gates remain deferred. See WAVE2_PLAN.md.

## Unified workspace (Wave 2)
Start the existing editor server after building the React frontend, then open http://127.0.0.1:8088/workspace (also /). Import a native source, choose a revision, edit camera/light/render settings, save a new immutable revision and queue a render. Run the existing native worker explicitly to execute queued jobs. Review registered media in Review. Existing /studio, /pipeline and /assisted remain accessible. The scene inspector is form-based; full timeline editing, live 3D viewport, hybrid editing and visual approval are not yet integrated. CI verification pending.

Wave 2 workspace extensions add position-proxy scene interaction, server-defined render fields, shot reorder/duration editing, pinned media comparisons, recorded visual decisions and linked assisted/hybrid projects. These are not a live Blender mesh viewport, full nonlinear editor or hybrid executor. Existing assisted and native tools remain available; CI pending.

Workspace review now displays recorded visual decisions. Render settings are validated against server-defined field constraints and the native engine. Browser acceptance rerun remains pending.

Scene controls include location, rotation and scale; use the linked legacy evaluated mesh viewer for supported existing geometry builds. Full workspace mesh integration remains pending.

Timeline camera-only retiming is available in the workspace; unsupported animated channels require separate editing. Hybrid links can queue the pinned native component without any paid request. Assisted stages and final hybrid assembly remain manual.

The timeline supports proportional retiming of explicit camera and object animation keys, subject to supported-channel checks and native revision validation.

Workspace now includes evaluated first-frame geometry for newly rendered native jobs, runtime module definitions with explicit build submission, and hybrid clip assembly. Run `python -m studio.production_runtime run-shared-once` to process a queued assembly. Assembly currently outputs silent 720p/24fps MP4 from verified job clips. Legacy assisted file import, audio and full retiming remain pending.

Wave 2 development acceptance is governed by WAVE2_ACCEPTANCE.md. Advanced editorial, 3D and hybrid capabilities remain assigned to Waves 5, 7 and 8. Latest acceptance rerun pending.

Wave 2 development acceptance passed at a490d1d (all five CI jobs). Advanced capabilities remain deferred as documented. Wave 3 begins on a dependent branch.

Wave 3 asset library: use Assets in the workspace, place files in output/asset-inbox/<bundle-name>, declare source/author/license, select files and publish. Versions are immutable; search, filter and verify pinned dependencies. Publish a native catalog from a selected revision and reuse it as a new project. CI pending; individual asset insertion and previews remain open.

Assets supports inserting catalog models into a native scene, applying a catalog material to a procedural part, previewing verified local media, and importing approved assisted outputs. Reuse requires supported rights and creates a new revision. Model thumbnails and arbitrary file conversion remain pending. CI acceptance pending.

In Assets, select a model bundle and convert a supported static model (OBJ, FBX, GLB, glTF, STL) to a reusable native catalog, or select a catalog entry to generate its thumbnail and interactive orbit preview. Both require local Blender and create new derived versions. Export attribution and licenses as JSON. Use trusted local model files only; conversion does not preserve rigs or animation. New CI pending.

Wave 3 native preview acceptance rerun pending after evaluated collection-instance export correction. Previous regression/browser passed.

Native preview correction: validate converted polygons and realize collection meshes in temporary preview scenes. CI pending.

Wave 3 acceptance follow-up: corrected malformed OBJ smoke fixture; native rerun pending.

Wave 3 development acceptance passed at 2ec3f7b (all five CI jobs); asset library scope frozen. Broader format certification remains deferred.

Wave 4 begins with the Director workspace: enter a brief, generate a provider-neutral JSON request, paste an agent plan, validate/save an immutable revision and explicitly approve it. No provider call or render is automatic. Native compilation and direct provider integration are next. Wave 3 remains frozen.

Director generation uses REELER_DIRECTOR_PROVIDER (default ollama), REELER_DIRECTOR_MODEL, and optional REELER_DIRECTOR_BASE_URL configured on the server; remote calls may cost money and require explicit confirmation. One validation repair attempt is permitted. Approved plans can produce native authoring contracts and compile agent JSON with explicit catalog bindings; assisted/hybrid handoffs create a linked session with a director-handoff.json sidecar for manual stage review. New CI pending.

Wave 4 browser acceptance correction pushed after native and regression passed. Rerun pending.

## Wave 4 development freeze
Accepted at aea363ed660c3943a3f501a4ecd12f513dad909f: regression 48177826501 and runtime 48177826584 passed all five checks. Freeze development scope only; real provider compatibility and creative quality remain uncertified. Wave 5 starts on dependent branch; main unchanged.

Wave 5 introduces Editorial in the workspace. Select completed job media or versioned audio/video library assets; add tracks and clips, edit frame ranges, split, overlap with crossfades, set audio gain, undo/redo and recover local drafts. Save a revision, queue export and run python -m studio.production_runtime run-shared-once. FFmpeg/FFprobe required. Explicit audio tracks only. New CI pending.

Editorial adds six transitions, drag/drop, waveform analysis, resolution presets and caption SRT export. Composite playback requires saving and processing a shared-worker job; it is not instantaneous live preview. Advanced candidate CI pending.

Advanced candidate e85d649 passed both Python jobs and native runtime; frontend and browser build failed due to omitted waveform/preview state declarations. Added typed state, revision-specific preview frame rate, bounded polling lifecycle and cleanup. Rerun pending; no freeze.

At bb75659 both Python checks, frontend build and native runtime passed. Browser timed out locating caption text. Added explicit accessible name and stable drag/drop test identifiers; retained actual caption editing and cross-track drag assertions. CI rerun pending.

At 4a56360 regression and native passed; browser progressed past caption editing but drag hit-testing failed (fieldset intercepted pointer events). Editorial lanes are flex children containing absolute-positioned clips, so explicitly assign full-width flex basis and minimum sizing. Browser asserts lane width before real drag/drop. Rerun pending; freeze not yet approved.

## Wave 5 development freeze
Accepted development baseline d2a33ab4a6824ba54e581bd4beb34e839bf89e60: Regression 48194134357 and Runtime smoke 48194134356 passed all five checks, including native browser drag and destination persistence. Freeze verified scope only. Composite preview is render-backed, captions export as SRT sidecar, and direct browser playback/scrubbing, broader real-media cases and target-device certification remain deferred. No Wave 6 branch or implementation authorized; main unchanged. Revisit deferred work from Waves 1–5 when a local execution host becomes available.

### Local native GPU worker

On POSIX hosts use `python -m studio.production_runtime run-native-once --blender /path/to/blender --device CUDA`. CPU remains the default. The requested GPU must be available; no silent fallback. Select the appropriate renderer build and driver first. Cache identity includes the selected executable and device.

### Windows Blender through WSL2

Set host environment variables before starting the editor server and native worker:

```bash
export REELER_BLENDER="$HOME/.local/opt/blender-5.0.1-linux-x64/blender"
export REELER_WINDOWS_BLENDER=/mnt/d/blender-5.3.1-windows-x64/blender.exe
export LD_LIBRARY_PATH=/usr/lib/wsl/lib:${LD_LIBRARY_PATH:-}
```

Select the runtime and device under Workspace → Settings → Host rendering device. The native worker reads saved preferences; CLI overrides take precedence. Windows Blender uses translated paths and a Windows Job Object supervisor with bundled Python. Linux memory/per-file limits are rejected for Windows processes. Native Windows execution outside WSL is not certified.

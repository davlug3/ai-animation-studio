# Assisted external AI agent workflow

This mode is for **external-AI production without Blender**. It is explicitly separate from `creative*` Blender mode and must never claim native Blender output.

## Modes

### ChatGPT in-chat (agent-native)
Use when ChatGPT/Local Commander is the agent operating this repo.

1. Create or open a session.
2. Read `next` and `questions`.
3. Ask/record missing interview answers.
4. For each stage, produce the actual stage output in chat (`--mode in_chat`) as one JSON object matching `response.schema`, or use the JSON input contract from `prompt`.
5. Validate and import returned stage JSON with `stage-output`; attach returned files/URLs with `add-output`.
6. For manual-only apps (Google Flow, Runway, Veo), copy the JSON contract, generate per-shot handoff prompts, and wait for returned artifacts.
7. Assemble, review actual media, approve specific outputs/shots, then package with release gate.

No model API key is required for the local guided flow. Do not paste secrets.

### Manual handoff
Use when the human is copying JSON contracts into external UIs.

1. Create session and complete interview.
2. Run `prompt` / `shots` with `--mode handoff`.
3. User pastes the JSON input contract into the external app.
4. User returns the stage-output JSON with `stage-output`, and files/URLs with `add-output`.
5. Repeat per stage/shot; revise only named shots.

## Web frontend (React + Vite)

The `/assisted` browser page is a React 19 + TypeScript + Vite single-page app. Source lives in `frontend/`; the production shell and assets are built into `review/`.

```sh
cd frontend
node node_modules/typescript/bin/tsc --noEmit
node node_modules/vite/bin/vite.js build
```

The build emits `review/assisted.html`, `review/assisted.js`, and `review/assisted.css`. The server serves them at `/tools/assisted.html`, `/tools/assisted.js`, and `/tools/assisted.css`; `/assisted` remains the canonical page.

Do not claim external-AI output from this page. It only exposes the same guided workflow, JSON contracts, outputs, rights, review, and release gate. The outputs are still produced by the CLI/API, not by an AI app.

## API Keys & Provider Settings

The Settings panel (gear icon in the topbar) lets you paste API keys for AI providers. Keys are stored locally in a gitignored file (`output/secrets.json`), never committed, and never echoed back in full over HTTP. Only masked values (last 4 characters) are shown in the UI.

Supported providers:

| Provider | Env var fallback | Default base URL | Notes |
|---|---|---|---|
| Kilo Gateway | `KILO_API_KEY`, `KILOCODE_API_KEY` | `https://ai-gateway.kilo.ai/api/v1` | OpenAI-compatible gateway; access to hundreds of models including generous free tiers |
| OpenAI / ChatGPT | `OPENAI_API_KEY` | `https://api.openai.com/v1` | |
| Anthropic / Claude | `ANTHROPIC_API_KEY` | `https://api.anthropic.com/v1` | |
| Google / Gemini / Veo | `GOOGLE_API_KEY`, `GEMINI_API_KEY` | `https://generativelanguage.googleapis.com/v1beta` | |
| Runway | `RUNWAYML_API_SECRET`, `RUNWAY_API_KEY` | `https://api.dev.runwayml.com` | |
| Ollama (local) | `OLLAMA_HOST` | `http://127.0.0.1:11434` | No key required |

The Kilo Gateway provider is OpenAI-compatible and routes through `ai-gateway.kilo.ai/api/v1` with Bearer token auth. It supports models from Anthropic, OpenAI, Google, and many others, including free-tier models. Use the "Test connection" button to verify a key before saving.

API endpoints:

```sh
GET  /api/settings/keys      # masked key status per provider (no raw keys)
POST /api/settings/keys      # body: { provider, key, base_url? }
POST /api/settings/keys/:id/delete
POST /api/settings/keys/:id/test   # body: { model?, base_url? }
```

### Optional AI setup suggestions

The setup form's **Suggestion library** modal contains 58 curated briefs, visual styles, opening hooks, audience lines, and production/rights constraints. It also has an optional **AI drafts** tab. The local library works with no key; AI drafts use the first configured text provider in `kilo`, `openai`, `claude`, `ollama` order.

```sh
GET  /api/assisted/suggestions       # safe provider status; no key is returned
POST /api/assisted/suggestions       # body: { brief, focus, style?, duration_seconds?, aspect_ratio?, output_type?, app?, count? }
```

If no provider is configured, the POST returns `ok: false` with `code: "no_provider"` and the UI keeps the local library available. Provider results are normalized and capped at eight items. Suggestions only fill editable form values; they are not factual review, rights clearance, visual/audio approval, or release readiness. A provider response can be wrong or generic and must be reviewed before creating a session.

## Commands

```sh
# create
python3 -m studio.pipeline assisted new output/assisted/demo \
  --prompt "Original 20s product teaser" --app chatgpt --duration 20 --aspect 9:16 --output-type video

# interview
python3 -m studio.pipeline assisted questions output/assisted/demo --stage intent
python3 -m studio.pipeline assisted answer output/assisted/demo --question platform --value "YouTube Shorts"
python3 -m studio.pipeline assisted rights output/assisted/demo --json '{"ai_disclosure":true,"disclosure_text":"Made with AI assistance"}'
python3 -m studio.pipeline assisted next output/assisted/demo

# stage prompt/output (pure JSON contracts)
python3 -m studio.pipeline assisted prompt output/assisted/demo research --mode in_chat
python3 -m studio.pipeline assisted stage-output output/assisted/demo shotlist \
  --json '{"contract":"reeler.assisted.stage-output","contract_version":1,"stage":"shotlist","status":"complete","summary":"Two-shot hook","data":{"shots":[{"id":"shot_01","title":"Hook","duration_seconds":3,"prompt":"..."}]}}'

# contract reference
python3 -m studio.assisted schema --stage shotlist --kind output

# artifact intake
python3 -m studio.pipeline assisted add-output output/assisted/demo production \
  --shot shot_01 --kind video --path /path/to/shot_01.mp4 \
  --provider google-flow --model "selected in app" --rights licensed --consent not-required \
  --source "licensed reference + Flow export" --notes "check motion blur"

# review / revision
python3 -m studio.pipeline assisted approve-output output/assisted/demo OUTPUT_ID --reviewer "Name" --note "visual checked"
python3 -m studio.pipeline assisted revise output/assisted/demo "Fix only shot_01 framing" --stage review --shot shot_01

# assemble / package
python3 -m studio.pipeline assisted assemble output/assisted/demo
python3 -m studio.pipeline assisted package output/assisted/demo output/assisted-packages/demo --require-release
python3 -m studio.pipeline assisted verify output/assisted-packages/demo --require-release
```

The `/assisted` browser page is organized as ten numbered steps grouped into three collapsible sections: **Steps 2–4 plan**, **Steps 5–6 capture**, and **Steps 7–10 package/release**. Only one section opens at a time; jump links and next-action buttons open the target section automatically. Step 1 stays visible. The page offers example briefs, style chips, duration presets, recommended aspect/output labels, and clickable suggestions for common interview answers. It also includes **Rights + disclosure** controls for AI disclosure, disclosure text, voice consent, music license, image/video rights, attribution, and third-party `Name | License | Source` entries. Saving rights records facts only; release approval remains a separate explicit human decision.

Browser verification (headless Chromium) covered desktop 1440px and mobile 390px: three collapsible step groups opening one at a time, jump-to-step opening the target group, no horizontal overflow, no console errors, stage/prompt/mode/answer/rights/theme interactions, the visible JSON handoff/status guidance, output-form stage sync, and the Rail next-step target mapping. The suggestion-library pass additionally checked modal open/close, Escape/backdrop close, initial focus inside the dialog, arrow-key tab selection and filtering, style replacement, hook appending, the settings modal with no-key Ollama and stored-key Kilo connection tests, a no-provider state, and AI drafts against a local fake OpenAI-compatible provider. The React build/typecheck commands are documented above; this evidence does not establish factual, rights, visual, listening, or release approval. The fake provider was a local fixture, not a live external model test.

## Output contracts

Every stage uses the versioned pure-JSON envelopes documented in [assisted-contracts.md](assisted-contracts.md):

- **Input** (`reeler.assisted.stage-input`): stage, mode, session brief/answers, task requirements + guardrails, prior context, and the exact output schema.
- **Output** (`reeler.assisted.stage-output`): `contract`, `contract_version`, `stage`, `status`, `summary`, `data`, plus optional `assumptions`, `sources`, `rights`, `warnings`, `open_questions`.
- **shotlist**: `data.shots[]`; each shot needs a stable `id` and a `prompt`. Import is strict and normalizes shot numbers.
- **production/render**: artifact files stay attached through `add-output` (path copied/checksummed) or recorded as unverified URLs.
- Every output records source/provider/model/rights/consent/notes.

Validation failures write nothing and return structured `errors` (`path`, `code`, `message`). Approval-like fields are rejected: AI output cannot grant acceptance or release.

### Common failures and fixes

| Symptom | Likely cause | Fix |
|---|---|---|
| `$.stage [const] must equal '…'` | The output belongs to a different stage than the one selected. | Select the matching stage or ask for the requested stage. |
| `$.data… [required] is required` | The AI omitted a required key. | Ask it to return the full envelope; do not hand-edit only `data`. |
| `[additional] is not allowed` | Extra/unknown keys were added. | Remove keys not in the stage schema. |
| `[forbidden]` on `approved` / `release_gate` | The AI tried to grant approval. | Remove the field; a human approves in step 9. |
| `[json]` parse error | Prose or multiple objects were returned. | Return one JSON object only; a single code fence is tolerated. |
| Shotlist rejected | Missing stable `id` or `prompt`, duplicate IDs, or empty list. | Return at least one shot with a unique `id` and a `prompt`. |
| Secret rejected | A key/password appeared in the payload. | Remove secrets; they are never stored or echoed. |

### UI flow to explain to users

1. **Step 3:** copy the stage's JSON input contract.
2. External AI returns one `reeler.assisted.stage-output` object.
3. **Step 5:** *Validate JSON* is a dry run; *Import stage output* saves it.
4. Attach returned files/URLs with the artifact form (provenance, not approval).
5. **Steps 6–10:** review shots, rights, real media, then record human approval; package only after that.

## Release gate

`evaluate` is fail-closed. Release-ready requires:
- required stage outputs present (intent questions complete, shotlist JSON imported);
- explicit approvals: research, factual, rights, voice consent, music rights when music is used, visual, audio, render, captions, release;
- rights metadata complete (`ai_disclosure` declared, disclosure text when required, asset licenses/sources, audio consent, third-party sources);
- named reviewer;
- checksummed final output files.

It still does **not** prove facts, rights ownership, consent, visual quality, or audio sync. Human review remains separate.

## Safety

- No secrets in prompts, answers, outputs, provenance, or package.
- No generated-video substitution for Blender mode.
- No overwriting existing sessions/packages.
- Preserve accepted shots; revisions are targeted and snapshot the session.
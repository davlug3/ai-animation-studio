# Assisted external AI agent workflow

This mode is for **external-AI production without Blender**. It is explicitly separate from `creative*` Blender mode and must never claim native Blender output.

## Modes

### ChatGPT in-chat (agent-native)
Use when ChatGPT/Local Commander is the agent operating this repo.

1. Create or open a session.
2. Read `next` and `questions`.
3. Ask/record missing interview answers.
4. For each stage, produce the actual stage output in chat (`--mode in_chat`) or use the prompt pack as the contract.
5. Import returned outputs with `stage-output` / `add-output`.
6. For manual-only apps (Google Flow, Runway, Veo), generate per-shot handoff prompts and wait for returned artifacts.
7. Assemble, review actual media, approve specific outputs/shots, then package with release gate.

No model API key is required for the local guided flow. Do not paste secrets.

### Manual handoff
Use when the human is copying prompts into external UIs.

1. Create session and complete interview.
2. Run `prompt` / `shots` with `--mode handoff`.
3. User runs prompt in external app.
4. User returns text/file/URL; record with `add-output` or `stage-output`.
5. Repeat per stage/shot; revise only named shots.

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

# stage prompt/output
python3 -m studio.pipeline assisted prompt output/assisted/demo research --mode in_chat
python3 -m studio.pipeline assisted stage-output output/assisted/demo shotlist \
  --json '{"shots":[{"id":"shot_01","title":"Hook","duration_seconds":3,"prompt":"..."}]}'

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

The `/assisted` browser page is organized as ten numbered steps with a sticky quick-start panel, jump links, a prominent next-action card, clickable stage chips and clear status feedback. It offers example briefs, style chips, duration presets, recommended aspect/output labels, and clickable suggestions for common interview answers. It also includes **Rights + disclosure** controls for AI disclosure, disclosure text, voice consent, music license, image/video rights, attribution, and third-party `Name | License | Source` entries. Saving rights records facts only; release approval remains a separate explicit human decision.

## Output contracts

- **shotlist**: JSON object with `shots[]`; each shot needs stable `id` (or `shot_number`) plus prompt/camera/action/timing fields. Import is strict.
- **research/script/storyboard/audio/review**: structured text or JSON; record provenance and rights.
- **production/render**: local file path (copied/checksummed), or URL recorded as unverified.
- Every output records source/provider/model/rights/consent/notes.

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
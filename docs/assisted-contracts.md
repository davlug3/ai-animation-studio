# Assisted stage contracts

Every stage in assisted mode exchanges two pure-JSON documents with the external AI. The contracts are versioned, validated on import, and shipped as JSON Schema under `studio/schemas/`.

- `reeler.assisted.stage-input` — Reeler → external AI
- `reeler.assisted.stage-output` — external AI → Reeler
- `contract_version`: `1`

No Markdown prompt is sent. `prompt_pack()["prompt"]` is the serialized input envelope, and `prompt_pack()["input"]` is the same document as an object.

## Input envelope

```json
{
  "contract": "reeler.assisted.stage-input",
  "contract_version": 1,
  "stage": "shotlist",
  "mode": "handoff",
  "session": { "id": "…", "app": "google-flow", "brief": {}, "answers": {} },
  "task": {
    "title": "Shotlist + production sheets",
    "purpose": "Create stable shot IDs, duration, camera, motion, assets, audio, negative constraints, and per-shot prompts.",
    "output_contract": "Complete per-shot production sheets + image/video/audio prompts",
    "requirements": ["Return exactly one JSON object matching response.schema…"],
    "guardrails": ["Invent original content…"]
  },
  "context": {
    "goal": "…",
    "duration_seconds": 30,
    "aspect_ratio": "9:16",
    "output_type": "video",
    "approved_outputs": [],
    "recent_stage_outputs": [],
    "previous_stage_outputs": [],
    "shotlist": [],
    "questions": {}
  },
  "shot": null,
  "response": {
    "contract": "reeler.assisted.stage-output",
    "contract_version": 1,
    "statuses": ["complete", "partial", "needs_clarification", "blocked"],
    "schema": { "…": "full JSON Schema for this stage" }
  }
}
```

The `response.schema` value is exactly `stage_output_schema(stage)`; the external AI should return one object matching it.

## Output envelope

```json
{
  "contract": "reeler.assisted.stage-output",
  "contract_version": 1,
  "stage": "shotlist",
  "status": "complete",
  "summary": "Six-shot vertical sequence with a product hero.",
  "data": { "shots": [] },
  "assumptions": [],
  "sources": [],
  "rights": {
    "disclosure_required": true,
    "disclosure_text": "Contains AI-generated visuals.",
    "notes": []
  },
  "warnings": [],
  "open_questions": []
}
```

Required: `contract`, `contract_version`, `stage`, `status`, `summary`, `data`.
Optional (normalized to defaults): `assumptions`, `sources`, `rights`, `warnings`, `open_questions`.

`status` is one of `complete`, `partial`, `needs_clarification`, `blocked`.

Rules:

- `stage` must match the stage that was requested.
- `data` must match that stage's schema below.
- Unknown envelope keys are rejected.
- Approval-like keys (`approved`, `approvals`, `visual_approval`, `ready_to_publish`, `release_gate`) are rejected anywhere in the document. Only a human records acceptance.
- Prose outside the JSON is rejected. A single wrapping Markdown code fence is tolerated.
- Secrets are rejected before anything is written.

## Stage `data` fields

| Stage | Required | Optional / notable |
|---|---|---|
| `intent` | `brief`, `confirmed` | `missing[]`, `risks[]` |
| `research` | `notes`, `sources[]`, `claims[]` | `rights_notes[]`, `open_questions[]`; source `title` required, claim `status` is `verified / unverified / fiction / contradicted` |
| `structure` | `concept`, `hook`, `beats[]` | `arc`, `cta`, `production_notes[]`; beat `id` required |
| `script` | `shots[]` | `voiceover_notes`, `fact_notes[]`; shot `id` required, `dialogue[]`, `on_screen[]`, `duration_seconds`, `claim_ids[]` |
| `storyboard` | `shots[]` | `continuity_notes[]`; shot `id` required plus composition/subject/camera/motion/lighting/style/continuity/transition/reference_prompt |
| `shotlist` | `shots[]` | shot `id` and `prompt` required; `shot_number`, `duration_seconds`, `camera`, `location`, `characters[]`, `action`, `audio`, `negative`, `reference_images[]` |
| `audio` | `cues[]`, `mix_notes` | `caption_notes[]`; cue `id` + `kind` required (`voiceover / tts / music / ambience / foley / sfx`) |
| `mockups` | `shots[]` | `rights_notes[]`; shot `id`, `prompt`, `verdict` (`keep / revise`) required |
| `production` | `shots[]` | `notes[]`; shot `id`, `prompt`, `status` (`generated / failed / pending`) required plus provider/model/settings/output/source/attempts |
| `render` | `outputs[]`, `assembly` | `verification[]`; output `id` + `kind` required; assembly `order[]` required |
| `review` | `overall`, `shots[]`, `remaining_risks[]` | `recommendations[]`; verdicts are `pass / revise / reject` — recommendations are not approvals |
| `revision` | `revisions[]`, `baseline_preserved`, `revision_prompt` | revision `shot`, `reason`, `new_prompt` required; `changes[]`, `unchanged[]`, `before_output_id` |
| `final` | `deliverables[]`, `provenance[]`, `limitations[]`, `reproducibility[]` | `licenses[]`; deliverable `id` + `kind` required; provenance `item` + `source` |

## Validation errors

Invalid imports write nothing. The CLI raises a `ContractError`; the HTTP API returns `400` with:

```json
{
  "error": "Stage output contract validation failed: 2 error(s)",
  "errors": [
    { "path": "$.stage", "code": "const", "message": "must equal 'shotlist'" },
    { "path": "$.data.shots[0].prompt", "code": "required", "message": "is required" }
  ]
}
```

## Commands

```sh
# print a contract (standalone CLI needs no session)
python3 -m studio.assisted schema --stage shotlist --kind input
python3 -m studio.assisted schema --stage shotlist --kind output
python3 -m studio.assisted schema --stage shotlist --kind data

# through the unified CLI (session positional is required by that parser)
python3 -m studio.pipeline assisted schema output/assisted/demo --stage shotlist

# build the JSON input for a stage
python3 -m studio.pipeline assisted prompt output/assisted/demo shotlist --app chatgpt

# validate without writing, then import
python3 -m studio.pipeline assisted stage-output output/assisted/demo shotlist \
  --json '{"contract":"reeler.assisted.stage-output","contract_version":1,"stage":"shotlist","status":"complete","summary":"Two shots","data":{"shots":[{"id":"shot_01","prompt":"Open on the product"}]}}'
```

`add-output` remains the path for returned artifacts (video, image, audio, URL, file) and freeform notes. Structured stage JSON, including the shotlist, goes through `stage-output`.

## HTTP API

```sh
POST /api/assisted/stage-output           # validate + import
POST /api/assisted/stage-output/validate  # validate only, never writes
GET  /api/assisted/schema?stage=shotlist&kind=input|output|data
```

## UI behavior

The `/assisted` page groups steps 2–10 into three collapsible sections: plan (2–4), bring results back (5–6), and package/release (7–10). Only one section opens at a time; jump links and next actions open the matching section.

In step 5:

- **Validate JSON** is a dry run. It never writes.
- **Import stage output** validates and saves to the session.
- Contract errors show the JSON path, error code, message, and a short fix hint. Imported output is never an approval; approve outputs and record the release gate in steps 9–10.
- Attached files and URLs record provenance only and do not satisfy a stage JSON contract.

## Compatibility

Sessions written before contract v1 remain readable. Their outputs are marked `contract_status: "legacy"`, and `evaluate()` reports `contract_coverage` without adding release blockers.

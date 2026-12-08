"""Versioned JSON contracts for assisted external-AI production.

Every assisted stage exchanges two pure-JSON documents:

* ``reeler.assisted.stage-input``  - Reeler -> external AI (task + context + response schema)
* ``reeler.assisted.stage-output`` - external AI -> Reeler (envelope + stage data)

The module owns the schemas, a dependency-free validator for the JSON Schema
subset it uses, and normalization. It deliberately does not import
``studio.assisted`` so the CLI, HTTP server, tests, and docs can share it
without a circular import.
"""
from __future__ import annotations

import copy
import json

INPUT_CONTRACT = "reeler.assisted.stage-input"
OUTPUT_CONTRACT = "reeler.assisted.stage-output"
CONTRACT_VERSION = 1
OUTPUT_STATUSES = ("complete", "partial", "needs_clarification", "blocked")

# Fields that would let an external AI grant itself acceptance. Human approval
# is a separate recorded action, so these are rejected anywhere in an output.
FORBIDDEN_OUTPUT_KEYS = ("approved", "approvals", "visual_approval", "ready_to_publish", "release_gate")


class ContractError(ValueError):
    """Invalid assisted contract payload with machine-readable errors."""

    def __init__(self, message: str, errors: list | None = None):
        super().__init__(message)
        self.errors = errors or []


# ---------------------------------------------------------------------------
# Schema builders (JSON Schema draft-2020-12 compatible subset)
# ---------------------------------------------------------------------------

def _string(**kw) -> dict:
    return {"type": "string", **kw}


def _number(**kw) -> dict:
    return {"type": "number", **kw}


def _integer(**kw) -> dict:
    return {"type": "integer", **kw}


def _boolean() -> dict:
    return {"type": "boolean"}


def _array(items: dict | None = None, **kw) -> dict:
    schema = {"type": "array", **kw}
    if items is not None:
        schema["items"] = items
    return schema


def _object(properties: dict | None = None, required: tuple | list = (), additional: bool | dict = False, **kw) -> dict:
    schema = {
        "type": "object",
        "properties": properties or {},
        "additionalProperties": additional,
        **kw,
    }
    if required:
        schema["required"] = list(required)
    return schema


def _enum(*values) -> dict:
    return {"enum": list(values)}


# ---------------------------------------------------------------------------
# Per-stage data schemas
# ---------------------------------------------------------------------------

_STRING_LIST = _array(_string(), maxItems=200)

_INTENT = _object(
    {
        "brief": {"type": "object", "description": "Confirmed brief fields the production should follow."},
        "confirmed": _boolean(),
        "missing": _STRING_LIST,
        "risks": _STRING_LIST,
    },
    required=("brief", "confirmed"),
)

_RESEARCH = _object(
    {
        "notes": _string(minLength=1),
        "sources": _array(
            _object(
                {
                    "id": _string(),
                    "title": _string(),
                    "url": _string(),
                    "accessed": _string(),
                    "supports": _STRING_LIST,
                },
                required=("title",),
                additional=True,
            )
        ),
        "claims": _array(
            _object(
                {
                    "claim": _string(minLength=1),
                    "status": _enum("verified", "unverified", "fiction", "contradicted"),
                    "source_ids": _STRING_LIST,
                    "notes": _string(),
                },
                required=("claim", "status"),
            )
        ),
        "rights_notes": _STRING_LIST,
        "open_questions": _STRING_LIST,
    },
    required=("notes", "sources", "claims"),
)

_STRUCTURE = _object(
    {
        "concept": _string(minLength=1),
        "hook": _string(minLength=1),
        "arc": _string(),
        "beats": _array(
            _object(
                {
                    "id": _string(minLength=1),
                    "name": _string(),
                    "purpose": _string(),
                    "description": _string(),
                    "duration_seconds": _number(minimum=0),
                },
                required=("id",),
            ),
            minItems=1,
        ),
        "cta": _string(),
        "production_notes": _STRING_LIST,
    },
    required=("concept", "hook", "beats"),
)

_SCRIPT = _object(
    {
        "shots": _array(
            _object(
                {
                    "id": _string(minLength=1),
                    "narration": _string(),
                    "dialogue": _array(
                        _object({"speaker": _string(), "line": _string()}, required=("speaker", "line"))
                    ),
                    "on_screen": _STRING_LIST,
                    "duration_seconds": _number(minimum=0),
                    "claim_ids": _STRING_LIST,
                },
                required=("id",),
            ),
            minItems=1,
        ),
        "voiceover_notes": _string(),
        "fact_notes": _STRING_LIST,
    },
    required=("shots",),
)

_STORYBOARD = _object(
    {
        "shots": _array(
            _object(
                {
                    "id": _string(minLength=1),
                    "composition": _string(),
                    "subject": _string(),
                    "environment": _string(),
                    "camera": _string(),
                    "motion": _string(),
                    "lighting": _string(),
                    "style": _string(),
                    "continuity": _string(),
                    "transition": _string(),
                    "reference_prompt": _string(),
                },
                required=("id",),
                additional=True,
            ),
            minItems=1,
        ),
        "continuity_notes": _STRING_LIST,
    },
    required=("shots",),
)

SHOT_SCHEMA = _object(
    {
        "id": _string(minLength=1, maxLength=200),
        "shot_number": _integer(minimum=1),
        "title": _string(),
        "purpose": _string(),
        "duration_seconds": _number(minimum=0, maximum=3600),
        "camera": _string(),
        "location": _string(),
        "characters": _STRING_LIST,
        "action": _string(),
        "audio": _string(),
        "negative": _string(),
        "reference_images": _STRING_LIST,
        "prompt": _string(minLength=1),
    },
    required=("id", "prompt"),
    additional=True,
)

_SHOTLIST = _object(
    {"shots": _array(SHOT_SCHEMA, minItems=1, maxItems=200)},
    required=("shots",),
)

_AUDIO = _object(
    {
        "cues": _array(
            _object(
                {
                    "id": _string(minLength=1),
                    "shot": _string(),
                    "kind": _enum("voiceover", "tts", "music", "ambience", "foley", "sfx"),
                    "description": _string(),
                    "start_seconds": _number(minimum=0),
                    "duration_seconds": _number(minimum=0),
                    "prompt": _string(),
                    "source": _string(),
                    "license": _string(),
                    "consent": _string(),
                },
                required=("id", "kind"),
            )
        ),
        "mix_notes": _string(),
        "caption_notes": _STRING_LIST,
    },
    required=("cues", "mix_notes"),
)

_MOCKUPS = _object(
    {
        "shots": _array(
            _object(
                {
                    "id": _string(minLength=1),
                    "prompt": _string(minLength=1),
                    "reference_path": _string(),
                    "observations": _string(),
                    "verdict": _enum("keep", "revise"),
                },
                required=("id", "prompt", "verdict"),
            )
        ),
        "rights_notes": _STRING_LIST,
    },
    required=("shots",),
)

_PRODUCTION = _object(
    {
        "shots": _array(
            _object(
                {
                    "id": _string(minLength=1),
                    "provider": _string(),
                    "model": _string(),
                    "prompt": _string(minLength=1),
                    "settings": {"type": "object"},
                    "status": _enum("generated", "failed", "pending"),
                    "output_path": _string(),
                    "source_url": _string(),
                    "attempts": _array(_object({"prompt": _string(), "notes": _string()})),
                    "notes": _string(),
                },
                required=("id", "prompt", "status"),
                additional=True,
            )
        ),
        "notes": _STRING_LIST,
    },
    required=("shots",),
)

_RENDER = _object(
    {
        "outputs": _array(
            _object(
                {
                    "id": _string(minLength=1),
                    "kind": _enum("video", "image", "audio", "file", "url"),
                    "path": _string(),
                    "source_url": _string(),
                    "duration_seconds": _number(minimum=0),
                    "aspect_ratio": _string(),
                    "sha256": _string(),
                },
                required=("id", "kind"),
            )
        ),
        "assembly": _object(
            {
                "order": _STRING_LIST,
                "transitions": _string(),
                "captions": _string(),
                "audio_sync": _string(),
            },
            required=("order",),
        ),
        "verification": _STRING_LIST,
    },
    required=("outputs", "assembly"),
)

_REVIEW = _object(
    {
        "overall": _enum("pass", "revise", "reject"),
        "shots": _array(
            _object(
                {
                    "id": _string(minLength=1),
                    "verdict": _enum("pass", "revise", "reject"),
                    "issues": _STRING_LIST,
                    "evidence": _STRING_LIST,
                },
                required=("id", "verdict"),
            )
        ),
        "recommendations": _STRING_LIST,
        "remaining_risks": _STRING_LIST,
    },
    required=("overall", "shots", "remaining_risks"),
)

_REVISION = _object(
    {
        "revisions": _array(
            _object(
                {
                    "shot": _string(minLength=1),
                    "reason": _string(minLength=1),
                    "changes": _STRING_LIST,
                    "unchanged": _STRING_LIST,
                    "new_prompt": _string(minLength=1),
                    "before_output_id": _string(),
                },
                required=("shot", "reason", "new_prompt"),
            ),
            minItems=1,
        ),
        "baseline_preserved": _boolean(),
        "revision_prompt": _string(minLength=1),
    },
    required=("revisions", "baseline_preserved", "revision_prompt"),
)

_FINAL = _object(
    {
        "deliverables": _array(
            _object(
                {
                    "id": _string(minLength=1),
                    "kind": _string(),
                    "path": _string(),
                    "source_url": _string(),
                    "sha256": _string(),
                },
                required=("id", "kind"),
            )
        ),
        "provenance": _array(
            _object(
                {
                    "item": _string(minLength=1),
                    "source": _string(minLength=1),
                    "license": _string(),
                    "consent": _string(),
                },
                required=("item", "source"),
            )
        ),
        "licenses": _STRING_LIST,
        "limitations": _STRING_LIST,
        "reproducibility": _STRING_LIST,
    },
    required=("deliverables", "provenance", "limitations", "reproducibility"),
)

# Order matches studio.assisted.STAGES; a test enforces that.
STAGE_DATA_SCHEMAS = {
    "intent": _INTENT,
    "research": _RESEARCH,
    "structure": _STRUCTURE,
    "script": _SCRIPT,
    "storyboard": _STORYBOARD,
    "shotlist": _SHOTLIST,
    "audio": _AUDIO,
    "mockups": _MOCKUPS,
    "production": _PRODUCTION,
    "render": _RENDER,
    "review": _REVIEW,
    "revision": _REVISION,
    "final": _FINAL,
}


# ---------------------------------------------------------------------------
# Envelopes
# ---------------------------------------------------------------------------

_SOURCE_SCHEMA = _object(
    {
        "title": _string(),
        "url": _string(),
        "accessed": _string(),
        "note": _string(),
    },
    required=("title",),
    additional=True,
)

_RIGHTS_SCHEMA = _object(
    {
        "disclosure_required": {"type": ["boolean", "null"]},
        "disclosure_text": _string(),
        "notes": _STRING_LIST,
    },
)

_ENVELOPE_PROPERTIES = {
    "contract": {"const": OUTPUT_CONTRACT},
    "contract_version": {"const": CONTRACT_VERSION},
    "stage": {"enum": list(STAGE_DATA_SCHEMAS)},
    "status": _enum(*OUTPUT_STATUSES),
    "summary": _string(minLength=1, maxLength=20000),
    "data": {"type": "object"},
    "assumptions": _STRING_LIST,
    "sources": _array(_SOURCE_SCHEMA),
    "rights": _RIGHTS_SCHEMA,
    "warnings": _STRING_LIST,
    "open_questions": _STRING_LIST,
}

_ENVELOPE_REQUIRED = ("contract", "contract_version", "stage", "status", "summary", "data")


def _require_stage(stage: str) -> str:
    stage = str(stage or "")
    if stage not in STAGE_DATA_SCHEMAS:
        raise ContractError(
            "Unknown assisted stage: " + stage,
            [{"path": "$.stage", "code": "enum", "message": "must be one of " + ", ".join(STAGE_DATA_SCHEMAS)}],
        )
    return stage


def stage_output_schema(stage: str) -> dict:
    """Full output envelope with the stage's data schema bound in."""
    stage = _require_stage(stage)
    properties = copy.deepcopy(_ENVELOPE_PROPERTIES)
    properties["stage"] = {"const": stage}
    properties["data"] = copy.deepcopy(STAGE_DATA_SCHEMAS[stage])
    return _object(properties, required=_ENVELOPE_REQUIRED)


def stage_input_schema(stage: str) -> dict:
    """Full input envelope Reeler sends to the external AI."""
    stage = _require_stage(stage)
    return _object(
        {
            "contract": {"const": INPUT_CONTRACT},
            "contract_version": {"const": CONTRACT_VERSION},
            "stage": {"const": stage},
            "mode": _enum("handoff", "in_chat"),
            "session": _object(
                {
                    "id": _string(),
                    "app": _string(),
                    "brief": {"type": "object"},
                    "answers": {"type": "object"},
                },
                required=("app",),
            ),
            "task": _object(
                {
                    "title": _string(minLength=1),
                    "purpose": _string(),
                    "output_contract": _string(),
                    "requirements": _STRING_LIST,
                    "guardrails": _STRING_LIST,
                },
                required=("title", "purpose", "output_contract", "requirements", "guardrails"),
            ),
            "context": {"type": "object"},
            "shot": {"type": ["object", "null"]},
            "response": _object(
                {
                    "contract": {"const": OUTPUT_CONTRACT},
                    "contract_version": {"const": CONTRACT_VERSION},
                    "statuses": _array(_string(), minItems=1),
                    "schema": {"type": "object"},
                },
                required=("contract", "contract_version", "statuses", "schema"),
            ),
        },
        required=("contract", "contract_version", "stage", "mode", "session", "task", "context", "shot", "response"),
    )


def combined_output_schema() -> dict:
    """One document describing every stage's valid output (for docs/tooling)."""
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Reeler assisted stage output",
        "description": "One of the per-stage reeler.assisted.stage-output envelopes.",
        "oneOf": [stage_output_schema(stage) for stage in STAGE_DATA_SCHEMAS],
    }


def combined_input_schema() -> dict:
    """Generic input document; response.schema is the per-stage output schema."""
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Reeler assisted stage input",
        "description": "Stage-specific: response.schema is stage_output_schema(stage).",
        "type": "object",
        "properties": {
            "contract": {"const": INPUT_CONTRACT},
            "contract_version": {"const": CONTRACT_VERSION},
            "stage": {"enum": list(STAGE_DATA_SCHEMAS)},
            "mode": _enum("handoff", "in_chat"),
            "session": {"type": "object"},
            "task": {"type": "object"},
            "context": {"type": "object"},
            "shot": {"type": ["object", "null"]},
            "response": {
                "type": "object",
                "properties": {
                    "contract": {"const": OUTPUT_CONTRACT},
                    "contract_version": {"const": CONTRACT_VERSION},
                    "statuses": _array(_string(), minItems=1),
                    "schema": {"type": "object"},
                },
                "required": ["contract", "contract_version", "statuses", "schema"],
                "additionalProperties": False,
            },
        },
        "required": ["contract", "contract_version", "stage", "mode", "session", "task", "context", "shot", "response"],
        "additionalProperties": False,
    }


# ---------------------------------------------------------------------------
# Validator
# ---------------------------------------------------------------------------

def _matches_type(value, expected: str) -> bool:
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "string":
        return isinstance(value, str)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "null":
        return value is None
    return True


def validate(value, schema: dict, path: str = "$") -> list:
    """Validate the JSON Schema subset used by the assisted contracts."""
    errors: list = []
    if not isinstance(schema, dict):
        return errors

    if "const" in schema and value != schema["const"]:
        errors.append({"path": path, "code": "const", "message": f"must equal {schema['const']!r}"})
    if "enum" in schema and value not in schema["enum"]:
        errors.append({"path": path, "code": "enum", "message": "must be one of " + ", ".join(repr(item) for item in schema["enum"])})

    expected = schema.get("type")
    if expected:
        options = expected if isinstance(expected, list) else [expected]
        if not any(_matches_type(value, option) for option in options):
            errors.append({"path": path, "code": "type", "message": "must be " + " or ".join(options)})
            return errors

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append({"path": path, "code": "minLength", "message": f"must be at least {schema['minLength']} characters"})
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append({"path": path, "code": "maxLength", "message": f"must be at most {schema['maxLength']} characters"})

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append({"path": path, "code": "minimum", "message": f"must be >= {schema['minimum']}"})
        if "maximum" in schema and value > schema["maximum"]:
            errors.append({"path": path, "code": "maximum", "message": f"must be <= {schema['maximum']}"})

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errors.append({"path": path, "code": "minItems", "message": f"must contain at least {schema['minItems']} item(s)"})
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append({"path": path, "code": "maxItems", "message": f"must contain at most {schema['maxItems']} item(s)"})
        if isinstance(schema.get("items"), dict):
            for index, item in enumerate(value):
                errors.extend(validate(item, schema["items"], f"{path}[{index}]"))

    if isinstance(value, dict):
        properties = schema.get("properties") or {}
        for name in schema.get("required") or []:
            if name not in value:
                errors.append({"path": f"{path}.{name}", "code": "required", "message": "is required"})
        additional = schema.get("additionalProperties", True)
        for name, item in value.items():
            if name in properties:
                errors.extend(validate(item, properties[name], f"{path}.{name}"))
            elif additional is False:
                errors.append({"path": f"{path}.{name}", "code": "additional", "message": "is not allowed"})
            elif isinstance(additional, dict):
                errors.extend(validate(item, additional, f"{path}.{name}"))

    if "oneOf" in schema:
        matches = sum(1 for sub in schema["oneOf"] if not validate(value, sub, path))
        if matches != 1:
            errors.append({"path": path, "code": "oneOf", "message": "must match exactly one schema"})
    if "anyOf" in schema:
        if not any(not validate(value, sub, path) for sub in schema["anyOf"]):
            errors.append({"path": path, "code": "anyOf", "message": "must match at least one schema"})

    return errors


def _forbidden_keys(value, path: str = "$") -> list:
    errors: list = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key in FORBIDDEN_OUTPUT_KEYS:
                errors.append({"path": f"{path}.{key}", "code": "forbidden", "message": "approval/release fields are human-only and not allowed in AI output"})
            errors.extend(_forbidden_keys(item, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            errors.extend(_forbidden_keys(item, f"{path}[{index}]"))
    return errors


def normalize_stage_output(payload: dict) -> dict:
    """Fill optional envelope keys without inventing stage content."""
    result = copy.deepcopy(payload)
    for key in ("assumptions", "sources", "warnings", "open_questions"):
        result.setdefault(key, [])
    rights = result.setdefault("rights", {})
    rights.setdefault("disclosure_required", None)
    rights.setdefault("disclosure_text", "")
    rights.setdefault("notes", [])
    return result


def validate_stage_output(payload, stage: str) -> dict:
    """Strictly validate and normalize one stage output envelope."""
    stage = _require_stage(stage)
    if not isinstance(payload, dict):
        raise ContractError(
            "Stage output must be a JSON object",
            [{"path": "$", "code": "type", "message": "must be an object"}],
        )
    errors = validate(payload, stage_output_schema(stage))
    errors.extend(_forbidden_keys(payload))
    if errors:
        raise ContractError(f"Stage output contract validation failed: {len(errors)} error(s)", errors)
    return normalize_stage_output(payload)


def validate_stage_input(payload, stage: str) -> dict:
    stage = _require_stage(stage)
    errors = validate(payload, stage_input_schema(stage))
    if errors:
        raise ContractError(f"Stage input contract validation failed: {len(errors)} error(s)", errors)
    return payload


def parse_contract_json(text) -> dict:
    """Parse a pure-JSON response; a wrapping Markdown fence is tolerated."""
    value = str(text or "").strip()
    if value.startswith("```"):
        import re

        value = re.sub(r"^```(?:json)?\s*", "", value, flags=re.I)
        value = re.sub(r"\s*```$", "", value)
    if not value:
        raise ContractError(
            "Stage output JSON is required",
            [{"path": "$", "code": "required", "message": "provide JSON content or a .json file"}],
        )
    try:
        return json.loads(value)
    except ValueError as exc:
        raise ContractError(
            "Stage output is not valid JSON: " + str(exc),
            [{"path": "$", "code": "json", "message": str(exc)}],
        ) from None


def schema_files() -> dict:
    """Shipped schema documents keyed by file name."""
    return {
        "assisted_stage_input.schema.json": combined_input_schema(),
        "assisted_stage_output.schema.json": combined_output_schema(),
    }

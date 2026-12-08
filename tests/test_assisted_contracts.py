import json
import tempfile
import unittest
from pathlib import Path

from studio.assisted import (
    STAGES, add_output, evaluate, import_stage_output, load_session, new_session,
    prompt_pack, validate_stage_output_import,
)
from studio.assisted_contracts import (
    CONTRACT_VERSION, INPUT_CONTRACT, OUTPUT_CONTRACT, STAGE_DATA_SCHEMAS,
    ContractError, parse_contract_json, schema_files, stage_input_schema,
    stage_output_schema, validate, validate_stage_input, validate_stage_output,
)

ROOT = Path(__file__).resolve().parents[1]


def envelope(stage: str, data: dict, **overrides) -> dict:
    payload = {
        "contract": OUTPUT_CONTRACT,
        "contract_version": CONTRACT_VERSION,
        "stage": stage,
        "status": "complete",
        "summary": "Contract test fixture",
        "data": data,
    }
    payload.update(overrides)
    return payload


MINIMAL_DATA = {
    "intent": {"brief": {}, "confirmed": True},
    "research": {"notes": "Checked", "sources": [], "claims": []},
    "structure": {"concept": "Original concept", "hook": "Hook", "beats": [{"id": "beat_01"}]},
    "script": {"shots": [{"id": "shot_01"}]},
    "storyboard": {"shots": [{"id": "shot_01"}]},
    "shotlist": {"shots": [{"id": "shot_01", "prompt": "Blue card"}]},
    "audio": {"cues": [{"id": "cue_01", "kind": "voiceover"}], "mix_notes": "Mono voice"},
    "mockups": {"shots": [{"id": "shot_01", "prompt": "Blue card", "verdict": "keep"}]},
    "production": {"shots": [{"id": "shot_01", "prompt": "Blue card", "status": "generated"}]},
    "render": {"outputs": [{"id": "out_01", "kind": "video"}], "assembly": {"order": ["out_01"]}},
    "review": {"overall": "pass", "shots": [{"id": "shot_01", "verdict": "pass"}], "remaining_risks": []},
    "revision": {"revisions": [{"shot": "shot_01", "reason": "Framing", "new_prompt": "Closer"}], "baseline_preserved": True, "revision_prompt": "Revise shot_01"},
    "final": {"deliverables": [{"id": "d1", "kind": "video"}], "provenance": [{"item": "clip", "source": "fixture"}], "limitations": ["Not visually checked"], "reproducibility": ["Use fixture"]},
}


class AssistedContractTests(unittest.TestCase):
    def test_stage_order_matches_contract_registry(self):
        self.assertEqual([stage["id"] for stage in STAGES], list(STAGE_DATA_SCHEMAS))

    def test_every_stage_accepts_minimal_output_and_rejects_violations(self):
        for stage, data in MINIMAL_DATA.items():
            with self.subTest(stage=stage):
                result = validate_stage_output(envelope(stage, data), stage)
                self.assertEqual(result["contract"], OUTPUT_CONTRACT)
                self.assertEqual(result["assumptions"], [])
                self.assertEqual(result["warnings"], [])
                self.assertIsNone(result["rights"]["disclosure_required"])

                with self.assertRaises(ContractError):
                    validate_stage_output(envelope(stage, data), "intent" if stage != "intent" else "research")
                with self.assertRaises(ContractError):
                    validate_stage_output(envelope(stage, data, contract="other"), stage)
                with self.assertRaises(ContractError):
                    validate_stage_output(envelope(stage, data, contract_version=99), stage)
                with self.assertRaises(ContractError):
                    validate_stage_output(envelope(stage, data, status="approved"), stage)
                with self.assertRaises(ContractError):
                    validate_stage_output(envelope(stage, data, extra="nope"), stage)
                broken = envelope(stage, data)
                broken.pop("data")
                with self.assertRaises(ContractError):
                    validate_stage_output(broken, stage)

    def test_approval_fields_are_rejected_anywhere_in_output(self):
        payload = envelope("shotlist", {"shots": [{"id": "shot_01", "prompt": "x", "approved": True}]})
        with self.assertRaises(ContractError) as caught:
            validate_stage_output(payload, "shotlist")
        self.assertTrue(any(error["code"] == "forbidden" for error in caught.exception.errors))
        payload = envelope("review", {"overall": "pass", "shots": [], "remaining_risks": []}, release_gate="pass")
        with self.assertRaises(ContractError):
            validate_stage_output(payload, "review")

    def test_shotlist_requires_unique_ids_and_prompts(self):
        duplicate = envelope("shotlist", {"shots": [{"id": "shot_01", "prompt": "a"}, {"id": "shot_01", "prompt": "b"}]})
        schema_result = validate_stage_output(duplicate, "shotlist")
        self.assertEqual(len(schema_result["data"]["shots"]), 2)
        with tempfile.TemporaryDirectory() as tmp:
            session = Path(tmp) / "s"
            new_session("Original reel", session)
            with self.assertRaises(ContractError):
                import_stage_output(session, "shotlist", payload=duplicate)
            empty = envelope("shotlist", {"shots": []})
            with self.assertRaises(ContractError):
                import_stage_output(session, "shotlist", payload=empty)

    def test_input_envelope_validates_for_every_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            session_path = Path(tmp) / "s"
            new_session("Original contract reel", session_path, duration_seconds=15)
            session = load_session(session_path)
            for stage in MINIMAL_DATA:
                with self.subTest(stage=stage):
                    pack = prompt_pack(session, stage)
                    parsed = json.loads(pack["prompt"])
                    self.assertEqual(parsed["contract"], INPUT_CONTRACT)
                    self.assertEqual(parsed["stage"], stage)
                    self.assertEqual(parsed["response"]["contract"], OUTPUT_CONTRACT)
                    validate_stage_input(parsed, stage)
                    self.assertEqual(validate(parsed, stage_input_schema(stage)), [])
                    self.assertEqual(pack["response_schema"], stage_output_schema(stage))
                    self.assertFalse(pack["prompt"].lstrip().startswith("#"))

    def test_json_parsing_is_strict_about_prose(self):
        self.assertEqual(parse_contract_json('{"a": 1}'), {"a": 1})
        self.assertEqual(parse_contract_json('```json\n{"a": 1}\n```'), {"a": 1})
        with self.assertRaises(ContractError):
            parse_contract_json('Here is the output: {"a": 1}')
        with self.assertRaises(ContractError):
            parse_contract_json("")

    def test_validate_is_a_dry_run_and_import_records_contract_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            session = Path(tmp) / "s"
            new_session("Original reel", session)
            payload = envelope("shotlist", {"shots": [{"id": "shot_01", "prompt": "Blue card"}]})
            check = validate_stage_output_import(session, "shotlist", payload=payload)
            self.assertTrue(check["ok"])
            self.assertEqual(check["shot_count"], 1)
            self.assertEqual(load_session(session)["outputs"], [])
            result = import_stage_output(session, "shotlist", payload=payload, source="fixture", rights="original", consent="not-required")
            output = result["output"]
            self.assertEqual(output["contract"], OUTPUT_CONTRACT)
            self.assertEqual(output["contract_version"], CONTRACT_VERSION)
            self.assertEqual(output["contract_status"], "valid")
            stored = json.loads(output["content"])
            self.assertEqual(stored["data"]["shots"][0]["id"], "shot_01")
            coverage = evaluate(session)["contract_coverage"]
            self.assertEqual(coverage["contract_valid"], 1)
            self.assertEqual(coverage["legacy"], 0)

    def test_secrets_are_rejected_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            session = Path(tmp) / "s"
            new_session("Original reel", session)
            payload = envelope("research", {"notes": "api_key=supersecret", "sources": [], "claims": []})
            with self.assertRaises(ValueError):
                import_stage_output(session, "research", payload=payload)
            self.assertEqual(load_session(session)["outputs"], [])

    def test_legacy_outputs_remain_readable_and_coverage_is_non_blocking(self):
        with tempfile.TemporaryDirectory() as tmp:
            session_path = Path(tmp) / "s"
            new_session("Original reel", session_path)
            add_output(session_path, "research", "text", content="Legacy notes", rights="original", consent="not-required")
            raw = json.loads((session_path / "session.json").read_text())
            raw["schema_version"] = 1
            raw.pop("contracts", None)
            for output in raw["outputs"]:
                output.pop("contract_status", None)
            (session_path / "session.json").write_text(json.dumps(raw))
            session = load_session(session_path)
            self.assertEqual(session["schema_version"], 3)
            self.assertEqual(session["contracts"]["output"], OUTPUT_CONTRACT)
            self.assertEqual(session["outputs"][0]["contract_status"], "legacy")
            result = evaluate(session_path)
            self.assertEqual(result["contract_coverage"]["legacy"], 1)
            self.assertNotIn("contract", " ".join(result["blockers"]))

    def test_shipped_schema_files_do_not_drift(self):
        schemas = ROOT / "studio" / "schemas"
        for name, document in schema_files().items():
            with self.subTest(name=name):
                expected = json.dumps(document, indent=2) + "\n"
                self.assertEqual((schemas / name).read_text(), expected)


if __name__ == "__main__":
    unittest.main()

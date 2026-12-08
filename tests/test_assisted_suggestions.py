import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio import assisted_suggestions, secrets
from studio.providers import ProviderError


CHOICE = {
    "provider": "kilo",
    "name": "Kilo Gateway",
    "model": "kilo-auto/small",
    "base_url": "https://example.invalid/v1",
    "api_key": "secret-test-key",
}


class AssistedSuggestionTests(unittest.TestCase):
    def test_no_provider_is_non_blocking(self):
        with patch.object(assisted_suggestions, "_choice", return_value=None):
            result = assisted_suggestions.suggest({"brief": "A 20-second vertical teaser"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "no_provider")
        self.assertIn("kilo", result["supported"])

    def test_provider_status_never_exposes_a_key(self):
        with patch.object(assisted_suggestions, "_choice", return_value=CHOICE):
            result = assisted_suggestions.provider_status()
        self.assertTrue(result["configured"])
        self.assertEqual(result["provider"], "kilo")
        self.assertNotIn("secret-test-key", json.dumps(result))

    def test_secondary_environment_variable_is_recognized(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"KILOCODE_API_KEY": "env-kilo-key"}, clear=True):
                with patch.object(secrets, "SECRETS_PATH", Path(tmp) / "missing.json"):
                    choice = assisted_suggestions._choice()
        self.assertIsNotNone(choice)
        self.assertEqual(choice["provider"], "kilo")
        self.assertEqual(choice["api_key"], "env-kilo-key")

    def test_request_requires_a_brief_and_known_focus(self):
        with self.assertRaises(ValueError):
            assisted_suggestions.suggest({"brief": ""})
        with self.assertRaises(ValueError):
            assisted_suggestions.suggest({"brief": "A teaser", "focus": "unknown"})
        with self.assertRaises(ValueError):
            assisted_suggestions.suggest(["not", "an", "object"])

    def test_ai_items_are_normalized_limited_and_key_free(self):
        captured = {}

        def fake(**kwargs):
            captured.update(kwargs)
            return {
                "items": [
                    {
                        "label": "Tactile product teaser",
                        "detail": "A quiet close-up brief.",
                        "prompt": "A 20-second vertical teaser for a bottle.",
                        "style": "Premium studio",
                        "duration_seconds": 20,
                        "aspect_ratio": "9:16",
                        "output_type": "video",
                    }
                ]
                + [{"label": f"Item {index}", "prompt": "Another brief"} for index in range(20)]
            }

        with patch.object(assisted_suggestions, "_choice", return_value=CHOICE):
            result = assisted_suggestions.suggest(
                {
                    "brief": "A short product teaser",
                    "focus": "briefs",
                    "duration_seconds": 20,
                    "aspect_ratio": "9:16",
                },
                generator=fake,
            )

        self.assertTrue(result["ok"])
        self.assertEqual(result["provider"], "kilo")
        self.assertEqual(result["focus"], "briefs")
        self.assertEqual(len(result["items"]), 8)
        self.assertEqual(result["items"][0]["duration"], 20)
        self.assertEqual(result["items"][0]["mode"], "replace")
        self.assertNotIn("secret-test-key", json.dumps(result))
        self.assertEqual(captured["kind"], "kilo")
        self.assertNotIn("secret-test-key", captured["user"])
        self.assertEqual(captured["model"], "kilo-auto/small")

    def test_append_focuses_use_append_mode(self):
        def fake(**kwargs):
            return {"items": [{"label": "No faces", "prompt": "Constraint: no recognizable faces."}]}

        with patch.object(assisted_suggestions, "_choice", return_value=CHOICE):
            result = assisted_suggestions.suggest(
                {"brief": "A short teaser", "focus": "constraints"},
                generator=fake,
            )
        self.assertTrue(result["ok"])
        self.assertEqual(result["items"][0]["mode"], "append")

    def test_provider_failure_is_reported_without_raw_details(self):
        def fake(**kwargs):
            raise ProviderError("Provider returned HTTP 500")

        with patch.object(assisted_suggestions, "_choice", return_value=CHOICE):
            result = assisted_suggestions.suggest(
                {"brief": "A short teaser"},
                generator=fake,
            )
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "provider_error")
        self.assertEqual(result["message"], "Provider returned HTTP 500")
        self.assertNotIn("secret-test-key", json.dumps(result))

    def test_empty_provider_result_is_reported(self):
        with patch.object(assisted_suggestions, "_choice", return_value=CHOICE):
            result = assisted_suggestions.suggest(
                {"brief": "A short teaser"},
                generator=lambda **kwargs: {"items": []},
            )
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "empty")


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio.creative import render_creative_response


class CreativeRenderingTests(unittest.TestCase):
    def test_agent_authored_any_supported_scene_not_forced_title_cards_or_presets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); response_path = root / "response.json"
            response = {
                "brief": {"prompt": "Invent an original scene", "arbitrary": "agent choice"},
                "production": {"scene": "agent-authored", "shots": list(range(17))},
                "assets": {"assets": [], "materials": []},
            }
            response_path.write_text(json.dumps(response))
            out = root / "rendered"
            with patch("studio.creative.validate_response") as validate, patch("studio.creative.execute") as execute:
                result = render_creative_response(response_path, out, blender="blender", device="CPU", ffmpeg="ffmpeg")
            self.assertEqual(result, out)
            request, received_response, source = validate.call_args.args[:3]
            self.assertEqual(request["prompt"], "Invent an original scene")
            self.assertEqual(received_response, response)
            self.assertEqual(received_response["production"]["shots"], list(range(17)))
            self.assertNotIn("style_pack", received_response)
            self.assertEqual(execute.call_args.args[0], source)
            self.assertEqual(execute.call_args.args[1], out)
            self.assertEqual(execute.call_args.kwargs["blender"], "blender")
            self.assertEqual(execute.call_args.kwargs["device"], "CPU")
            self.assertEqual(execute.call_args.kwargs["ffmpeg"], "ffmpeg")

    def test_prompt_can_be_read_from_agent_brief_and_outputs_are_fresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);response=root/"response.json";response.write_text(json.dumps({"brief":{"prompt":"x"},"production":{},"assets":{}}))
            out=root/"out";out.mkdir()
            with self.assertRaises(FileExistsError): render_creative_response(response,out)
            self.assertTrue(out.exists())

    def test_invalid_or_unsupported_content_is_not_silently_rewritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);response=root/"response.json";response.write_text(json.dumps({"brief":{"prompt":"x"},"production":{"anything":True},"assets":{}}))
            with patch("studio.creative.validate_response",side_effect=ValueError("unsupported")):
                with self.assertRaisesRegex(ValueError,"unsupported"): render_creative_response(response,root/"out")


class CreativePromptTests(unittest.TestCase):
    def test_prompt_to_agent_to_validated_blender_render(self):
        from studio.creative import render_creative_prompt
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"rendered";source=Path(tmp)/"rendered-source"
            provider=object()
            with patch("studio.creative.compile_project",return_value=source) as compile_project, patch("studio.creative.execute") as execute:
                result=render_creative_prompt("Invent an original production scene",out,provider,blender="blender",device="CPU",ffmpeg="ffmpeg")
            self.assertEqual(result,out)
            compile_project.assert_called_once_with("Invent an original production scene",provider,source)
            execute.assert_called_once_with(source,out,blender="blender",device="CPU",ffmpeg="ffmpeg")

    def test_prompt_is_required_and_outputs_must_be_fresh(self):
        from studio.creative import render_creative_prompt
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):render_creative_prompt(" ",Path(tmp)/"x",object())
            out=Path(tmp)/"x";out.mkdir()
            with self.assertRaises(FileExistsError):render_creative_prompt("x",out,object())


if __name__=="__main__":unittest.main()

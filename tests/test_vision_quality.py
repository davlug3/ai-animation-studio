import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from studio.vision_quality import review
from studio.providers import KiloProvider

class VisionTests(unittest.TestCase):
    def test_validated_image_message(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"frame.png";p.write_bytes(b"fixture")
            provider=KiloProvider("test",api_key="test")
            provider.post=Mock(return_value={"choices":[{"finish_reason":"stop","message":{"content":'{"observations":[{"frame_index":1,"severity":"info","observation":"Visible cube","recommendation":"Review framing"}]}'}}]})
            with patch("studio.vision_quality.resolve_review_artifact",return_value=p):
                result=review(d,"a"*32,["shot/000001.png"],provider)
            self.assertEqual(result["approval"],"pending")
            messages=provider.post.call_args.args[1]["messages"]
            self.assertTrue(messages[0]["content"][-1]["image_url"]["url"].startswith("data:image/png;base64,"))
    def test_no_unverified_files(self):
        with patch("studio.vision_quality.resolve_review_artifact",side_effect=ValueError("Unverified artifact")):
            with self.assertRaisesRegex(ValueError,"Unverified artifact"):
                review(".","a"*32,["shot/000001.png"])
    def test_invalid_frame_selection(self):
        for paths in [[],["x.png"]*2,["x.blend"]]:
            with self.assertRaises(ValueError):review(".","a"*32,paths)

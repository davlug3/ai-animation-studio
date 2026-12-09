import tempfile
import unittest
from unittest.mock import patch
from studio import render_preferences as prefs

class RenderPreferencesTests(unittest.TestCase):
    def test_persistence_and_validation(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(prefs.load(root)["device"],"CPU")
            with self.assertRaises(ValueError): prefs.save(root,"invalid")
            with patch.object(prefs,"discover",return_value={"devices":["CPU"]}):
                with self.assertRaises(ValueError): prefs.save(root,"CUDA")
            with patch.object(prefs,"discover",return_value={"devices":["CPU","CUDA"]}):
                prefs.save(root,"CUDA")
            self.assertEqual(prefs.load(root)["device"],"CUDA")
            prefs.save(root,"CPU")
            self.assertEqual(prefs.load(root)["device"],"CPU")

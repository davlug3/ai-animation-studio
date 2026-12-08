import tempfile
import unittest
from pathlib import Path
from studio.asset_library import AssetLibrary
from studio.asset_derivatives import attribution,convert

class DerivativeTests(unittest.TestCase):
    def test_attribution_and_format_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"source";source.mkdir()
            (source/"a.txt").write_text("fixture")
            lib=AssetLibrary(root)
            rights={"source":"local","author":"test","license":"CC0-1.0"}
            a=lib.publish(source,"a","model","A",["a.txt"],rights)
            b=lib.publish(source,"b","model","B",["a.txt"],rights,[{"asset":"a","version":a["version"]}])
            report=attribution(root,"b",b["version"])
            self.assertEqual([x["asset"] for x in report["assets"]],["a","b"])
            self.assertEqual(report["assets"][0]["author"],"test")
            with self.assertRaises(ValueError):convert(root,"a",a["version"],"a.txt","converted")

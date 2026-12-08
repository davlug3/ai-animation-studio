import tempfile
import unittest
from pathlib import Path
from studio.asset_library import AssetLibrary
from studio.asset_library_api import publish_inbox,sources,source_files

class AssetLibraryTests(unittest.TestCase):
    def test_versions_dependencies_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"source";source.mkdir()
            (source/"model.obj").write_text("v 0 0 0")
            library=AssetLibrary(root)
            rights={"source":"local","author":"test","license":"CC0-1.0"}
            a=library.publish(source,"model","model","Test model",["model.obj"],rights,tags=["hero"])
            b=library.publish(source,"model","model","Test model",["model.obj"],rights,tags=["hero"])
            self.assertEqual(a["version"],b["version"])
            (source/"model.obj").write_text("v 1 0 0")
            c=library.publish(source,"model","model","Test model",["model.obj"],rights)
            self.assertNotEqual(a["version"],c["version"])
            d=library.publish(source,"scene","environment","Scene",["model.obj"],rights,[{"asset":"model","version":a["version"]}])
            self.assertEqual([x["asset"] for x in library.closure("scene",d["version"])],["model","scene"])
            self.assertEqual(len(library.list("hero","model")),1)
            bundle,_=library.resolve("model",a["version"])
            (bundle/"model.obj").write_text("tampered")
            with self.assertRaises(ValueError):library.closure("scene",d["version"])
            with self.assertRaises(ValueError):library.publish(source,"bad","model","Bad",["../outside"],rights)

    def test_inbox(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"asset-inbox"/"test";source.mkdir(parents=True)
            (source/"image.png").write_bytes(b"fixture")
            self.assertEqual(sources(root),["test"])
            self.assertEqual(source_files(root,"test"),["image.png"])
            data={"source":"test","asset":"image","kind":"image","title":"Image","paths":["image.png"],"provenance":{"source":"local","author":"test","license":"CC0"}}
            self.assertEqual(publish_inbox(root,data)["asset"],"image")
            with self.assertRaises(ValueError):publish_inbox(root,dict(data,source="../test"))

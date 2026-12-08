import tempfile
import unittest
from pathlib import Path
from studio.production_runtime import Runtime
from studio.workspace_api import import_project,document
from studio.asset_library_api import publish_native
from studio.asset_reuse import reuse,require_license
from studio.asset_media import preview,import_assisted
from studio.asset_library import AssetLibrary

class AssetReuseTests(unittest.TestCase):
    def test_native_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            runtime=Runtime(Path(tmp))
            repo=Path(__file__).resolve().parents[1]
            rev=import_project(runtime,repo,"source","d1-two-shot")
            row=publish_native(runtime,"source",rev,"catalog-a","Catalog")
            dest=import_project(runtime,repo,"target","d1-two-shot")
            spec=document(runtime,"target",dest)["spec"]
            scene=spec["scenes"][0]["id"]
            new=reuse(runtime,"target",dest,row["asset"],row["version"],"bottle",scene,"extra")
            updated=document(runtime,"target",new)["spec"]
            self.assertEqual(updated["scenes"][0]["instances"][-1]["id"],"extra")
            self.assertNotEqual(updated["scenes"][0]["instances"][-1]["asset"],"bottle")
            self.assertEqual(document(runtime,"target",dest)["spec"],spec)
            with self.assertRaises(ValueError):reuse(runtime,"target",dest,row["asset"],row["version"],"bottle",scene,"stale")
            final=reuse(runtime,"target",new,row["asset"],row["version"],"silver",scene,"extra","shell")
            self.assertNotEqual(final,new)
            runtime.resolve_native({"project":"target","revision":final})
    def test_policy_and_preview(self):
        require_license("CC0-1.0")
        with self.assertRaises(ValueError):require_license("unknown")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);src=root/"input";src.mkdir()
            (src/"preview.png").write_bytes(b"fixture")
            row=AssetLibrary(root).publish(src,"img","image","Image",["preview.png"],{"source":"local","author":"test","license":"CC0-1.0"})
            path,record=preview(root,"img",row["version"],"preview.png")
            self.assertEqual(record["bytes"],7)
            path.write_bytes(b"changed")
            with self.assertRaises(ValueError):preview(root,"img",row["version"],"preview.png")
    def test_assisted_import_requires_approval(self):
        from studio.assisted import new_session,add_output,approve_output
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);session=root/"assisted"/"demo"/"session.json";session.parent.mkdir(parents=True)
            new_session("Demo",session,session_id="demo")
            local=session.parent/"image.png";local.write_bytes(b"fixture")
            output=add_output(session,"production",kind="image",path=str(local),rights="original",consent="not-required",source="test")
            data={"session":"demo","output":output["id"],"asset":"external","title":"External","author":"test","license":"CC0-1.0"}
            with self.assertRaises(ValueError):import_assisted(root,data)
            approve_output(session,output["id"],approved=True,note="Reviewed")
            row=import_assisted(root,data)
            self.assertEqual(row["kind"],"image")

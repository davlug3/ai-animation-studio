import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts.download_realism_assets import download
from studio.spec import schema_check,SpecError
from studio.capabilities import require_capabilities

class RealismTests(unittest.TestCase):
    def test_download_idempotence_and_repair(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=root/"sources/model";target.parent.mkdir()
            data=b"fixture";entry=dict(path="sources/model",source="https://example.invalid/asset",bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
            target.write_bytes(data)
            with patch("scripts.download_realism_assets.subprocess.run") as run:
                self.assertFalse(download(root,entry));run.assert_not_called()
                target.write_bytes(b"corrupt")
                with self.assertRaises(ValueError):download(root,entry,True)
                run.side_effect=lambda args,**kw:Path(args[-1]).write_bytes(data)
                self.assertTrue(download(root,entry))
                self.assertEqual(target.read_bytes(),data)
    def test_bad_download_preserves_existing(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=root/"sources/model";target.parent.mkdir();target.write_bytes(b"old")
            entry=dict(path="sources/model",source="https://example.invalid/asset",bytes=3,sha256=hashlib.sha256(b"new").hexdigest())
            with patch("scripts.download_realism_assets.subprocess.run",side_effect=lambda args,**kw:Path(args[-1]).write_bytes(b"bad")):
                with self.assertRaises(ValueError):download(root,entry)
            self.assertEqual(target.read_bytes(),b"old")
            self.assertEqual(list(target.parent.iterdir()),[target])
    def test_hdri_schema(self):
        d=json.loads(Path("benchmarks/outdoor-realism/production.json").read_text())
        schema_check(d,"production");require_capabilities(["environment.hdri"])
        d["scenes"][0]["hdri"]["strength"]=-1
        with self.assertRaises(SpecError):schema_check(d,"production")

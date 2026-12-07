import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio.assisted import new_session
from studio.editor_server import assisted_document, assisted_path, assisted_projects


class AssistedWebTests(unittest.TestCase):
    def test_safe_session_paths_documents_and_project_listing(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp);name="assisted-web";root=output/"assisted";root.mkdir()
            session_path=root/name/"session.json";session_path.parent.mkdir();new_session("Invent an original reel",session_path,app="google-flow",session_id=name)
            with patch("studio.editor_server.OUTPUT",output):
                self.assertEqual(assisted_path(name),session_path.resolve())
                self.assertEqual(assisted_projects(),[name]);doc=assisted_document(name)
                self.assertEqual(doc["id"],name);self.assertEqual(doc["session"]["mode"],"assisted-ai");self.assertFalse(doc["session"]["blender_used"]);self.assertFalse(doc["evaluation"]["ready_to_publish"])
                for invalid in ("../x","x/y","","x.y","x y"):
                    with self.assertRaises(ValueError):assisted_path(invalid)


if __name__=="__main__":unittest.main()

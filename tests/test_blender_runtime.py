import unittest
from pathlib import Path
from unittest.mock import patch
from studio.blender_runtime import command

class BlenderRuntimeTests(unittest.TestCase):
    def test_native(self):
        with patch("studio.blender_runtime.shutil.which",return_value="/usr/bin/blender"):
            self.assertEqual(command("blender",["-b",Path("/project/a.blend")]),["blender","-b","/project/a.blend"])
    def test_custom_executable(self):
        self.assertEqual(command("/opt/blender",["--version"]),["/opt/blender","--version"])
    @patch.dict("os.environ",{"PREFIX":"/data/data/com.termux/files/usr"})
    @patch("studio.blender_runtime.shutil.which",side_effect=lambda name: "/bin/proot-distro" if name=="proot-distro" else None)
    def test_nested_mounts(self,_):
        result=command("blender",["-b","/repo/output/scene.blend","--python","/repo/studio/worker.py"],["/repo","/repo/output","/repo"])
        self.assertEqual(result,["proot-distro","login","ubuntu","--bind","/repo:/studio-mount-0","--bind","/repo/output:/studio-mount-1","--","/usr/bin/blender","-b","/studio-mount-1/scene.blend","--python","/studio-mount-0/studio/worker.py"])
        with self.assertRaisesRegex(ValueError,"Unmapped"):command("blender",["/other/file"],["/repo"])
    @patch.dict("os.environ",{"PREFIX":"/usr"})
    @patch("studio.blender_runtime.shutil.which",return_value=None)
    def test_missing_runtime(self,_):
        with self.assertRaisesRegex(RuntimeError,"Blender not found"):command("blender",["--version"])

import unittest
from studio.shot_edit import retime_camera_shot
class ShotEditTests(unittest.TestCase):
    def test_camera(self):
        s={"frames":48,"camera":{"keys":[{"frame":1},{"frame":48}]},"animation":[]}
        r=retime_camera_shot(s,24)
        self.assertEqual([k["frame"] for k in r["camera"]["keys"]],[1,24])
        self.assertEqual(s["frames"],48)
        with self.assertRaises(ValueError): retime_camera_shot(s,1)
        with self.assertRaises(ValueError): retime_camera_shot(dict(s,animation=[{}]),24)

    def test_keyed_shot(self):
        from studio.shot_edit import retime_keyed_shot
        shot={"frames":48,"camera":{"keys":[{"frame":1},{"frame":48}]},"animation":[{"target":"hero","keys":[{"frame":1},{"frame":48}]}]}
        revised=retime_keyed_shot(shot,24)
        self.assertEqual(revised["animation"][0]["keys"][1]["frame"],24)
        self.assertEqual(shot["animation"][0]["keys"][1]["frame"],48)
        with self.assertRaises(ValueError):retime_keyed_shot(dict(shot,audio=[{}]),24)

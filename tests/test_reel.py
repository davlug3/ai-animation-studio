import unittest, json, tempfile
from pathlib import Path
from studio.reel import plan_script, compile_reel, normalize_script, PROFILES
from studio.director import inspect_plan

class ReelTests(unittest.TestCase):
    def test_plan_script_shapes_beats(self):
        s = plan_script("Stop wasting time. Use a clear hook. Show one point. End with a CTA. Follow now.", max_seconds=15)
        self.assertEqual(len(s["beats"]), 5)
        self.assertEqual([b["role"] for b in s["beats"]], ["hook","point","point","point","cta"])
        self.assertLessEqual(s["total_seconds"], 15.01)
        self.assertTrue(s["title"])

    def test_compile_reel_validates(self):
        s = plan_script("Hook. Point one. Point two. Point three. Follow me.", max_seconds=10)
        brief, assets, prod = compile_reel(s, "draft")
        self.assertEqual(prod["resolution"], [360,640])
        self.assertEqual(prod["fps"], 24)
        d = Path(tempfile.mkdtemp())
        (d/"brief.json").write_text(json.dumps(brief))
        (d/"assets.json").write_text(json.dumps(assets))
        (d/"production.json").write_text(json.dumps(prod))
        result = inspect_plan(d)
        self.assertEqual(len(result["shots"]), 5)

    def test_normalize_script_caps_duration(self):
        data = {"title":"t","beats":[
            {"id":"hook","role":"hook","on_screen":"A","vo":"A","seconds":10},
            {"id":"p1","role":"point","on_screen":"B","vo":"B","seconds":10},
            {"id":"p2","role":"point","on_screen":"C","vo":"C","seconds":10},
            {"id":"p3","role":"point","on_screen":"D","vo":"D","seconds":10},
            {"id":"cta","role":"cta","on_screen":"E","vo":"E","seconds":10},
        ]}
        s = normalize_script(data, prompt="p", max_seconds=10)
        self.assertLessEqual(s["total_seconds"], 10.01)
        self.assertEqual(len(s["beats"]), 5)

    def test_profiles_have_reels_target(self):
        self.assertEqual(PROFILES["final"]["resolution"], [1080,1920])
        self.assertEqual(PROFILES["final"]["fps"], 30)

if __name__ == "__main__":
    unittest.main()

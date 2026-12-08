import tempfile
import unittest
from pathlib import Path
from studio.director_planning import request,validate,save,approve,store,generate
from studio.planner import ExternalAgentProvider

class PlanningTests(unittest.TestCase):
    def test_revision_approval_and_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            b={"prompt":"A quiet story","audience":"general","tone":"cinematic","language":"English","seconds":2,"fps":24,"aspect":"9:16","mode":"native","factual_status":"fiction"}
            shot={"id":"s1","frames":48,"scene":"room","action":"Enter","narration":"","camera":{"size":"wide","angle":"eye level","movement":"static","lens_mm":35},"characters":[],"assets":[],"continuity_in":"start","continuity_out":"end","executor":"native"}
            plan={"story":"A person enters","characters":[],"shots":[shot],"claims":[],"limitations":[]}
            self.assertEqual(request(root,b)["contract"],"reeler.director.plan.v1")
            self.assertEqual(generate(root,b,ExternalAgentProvider(plan)),plan)
            self.assertEqual(validate(root,b,plan)["frames"],48)
            rev=save(root,"demo",b,plan)
            approved=approve(root,"demo",rev,"Reviewed")
            self.assertEqual(store(root).get("demo",approved)["revision"]["document"]["approval"],"approved")
            self.assertEqual(store(root).get("demo",rev)["revision"]["document"]["approval"],"pending")
            with self.assertRaises(ValueError):approve(root,"demo",rev,"Stale")
            with self.assertRaises(ValueError):validate(root,b,{**plan,"shots":[{**shot,"frames":47}]})
            with self.assertRaises(ValueError):validate(root,b,{**plan,"shots":[{**shot,"assets":[{"asset":"missing","version":"missing"}]}]})

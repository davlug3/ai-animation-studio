import json
import tempfile
import unittest
from pathlib import Path
from studio import director_planning as planning
from studio.director_handoff import generate,compile_native,assisted_handoff
from studio.production_runtime import Runtime
from studio.assisted import load_session

def fixture():
    brief={"prompt":"A bottle in a studio","audience":"general","tone":"cinematic","language":"English","seconds":4,"fps":24,"aspect":"16:9","mode":"native","factual_status":"fiction"}
    source=Path(__file__).resolve().parents[1]/"benchmarks"/"d1-two-shot"
    spec=json.loads((source/"production.json").read_text())
    shots=[]
    for i,s in enumerate(spec["shots"]):
        shots.append({"id":s["id"],"frames":s["frames"],"scene":s["scene"],"action":"Show bottle","narration":"","camera":{"size":"wide" if i==0 else "close","angle":"eye level","movement":"push","lens_mm":s["camera"]["lens_mm"]},"characters":[],"assets":[],"continuity_in":str(i),"continuity_out":str(i+1),"executor":"native"})
    plan={"story":"Product demonstration","characters":[],"shots":shots,"claims":[],"limitations":[]}
    native={"brief":{"prompt":brief["prompt"],"required_capabilities":[],"limitations":[]},"production":spec,"assets":json.loads((source/"assets.json").read_text())}
    return brief,plan,native

class HandoffTests(unittest.TestCase):
    def test_repair_compile_and_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            runtime=Runtime(tmp)
            b,p,native=fixture()
            class Provider:
                calls=0
                def generate(self,req):
                    self.calls+=1
                    if self.calls==1:return {}
                    assert "repair" in req
                    return p
            provider=Provider()
            with self.assertRaises(ValueError):generate(tmp,{"brief":b},provider)
            self.assertEqual(provider.calls,0)
            self.assertEqual(generate(tmp,{"brief":b,"authorize":True},provider)["attempts"],2)
            rev=planning.save(tmp,"director",b,p)
            with self.assertRaises(ValueError):compile_native(runtime,"director",rev,"demo",native)
            rev=planning.approve(tmp,"director",rev,"Reviewed")
            from studio.job_api import dispatch_post
            contract,status=dispatch_post("/api/production/director/native-request",{"name":"director","revision":rev},runtime.root)
            self.assertEqual(status,200)
            self.assertEqual(contract["approved_director_plan"]["revision"],rev)
            result=compile_native(runtime,"director",rev,"demo",native)
            source=runtime.resolve_native({"project":"demo","revision":result})
            self.assertEqual(json.loads((source/"director-plan.json").read_text())["revision"],rev)
            with self.assertRaises(ValueError):compile_native(runtime,"director",rev,"bad",{**native,"production":{**native["production"],"fps":30}})
    def test_assisted_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            runtime=Runtime(tmp)
            b,p,_=fixture();b["mode"]="assisted"
            for shot in p["shots"]:shot["executor"]="assisted"
            rev=planning.save(tmp,"director",b,p)
            rev=planning.approve(tmp,"director",rev,"Reviewed")
            result=assisted_handoff(runtime,"director",rev,"linked","session")
            session=Path(tmp)/"assisted"/"session"
            self.assertEqual(load_session(session/"session.json")["duration_seconds"],4)
            self.assertEqual(json.loads((session/"director-handoff.json").read_text())["revision"],rev)
            self.assertEqual(runtime.projects.get("linked",result["revision"])["project"]["mode"],"assisted")

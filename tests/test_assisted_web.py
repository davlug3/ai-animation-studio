import json
import re
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen

from studio.assisted import new_session
from studio.editor_server import Handler, assisted_document, assisted_path, assisted_projects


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

    def test_ui_rights_controls_are_wired(self):
        root=Path(__file__).resolve().parents[1]
        html=(root/"review/assisted.html").read_text()
        js=(root/"review/assisted.js").read_text()
        id_list=re.findall(r'\bid="([^"]+)"',html)
        ids=set(id_list)
        refs=set(re.findall(r'\$\("([^"]+)"\)',js))
        self.assertEqual(len(id_list),len(ids))
        self.assertEqual(sorted(refs-ids),[])
        for field in ("rightsDisclosure","rightsDisclosureText","rightsVoiceConsent","rightsMusicLicense","rightsImageRights","rightsAttribution","rightsThirdParty","rightsSummary","saveRights"):
            self.assertIn(field,ids)
        for anchor in ("step-project","step-workflow","step-prompt","step-chat","step-output","step-shots","step-package","step-rights","step-approvals","step-outputs"):
            self.assertIn(anchor,ids)
        for marker in ("data-example","data-style-choice","data-duration-choice","styleSuggestions"):
            self.assertIn(marker,html)
        self.assertIn("/api/assisted/rights",js)
        self.assertIn("saveRights",js)
        self.assertIn("applyExample",js)

    def test_http_interview_stage_output_and_package_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp);root=output/"assisted";root.mkdir();name="http-assisted"
            session_path=root/name/"session.json";session_path.parent.mkdir();new_session("HTTP assisted reel",session_path,app="chatgpt",session_id=name)
            with patch("studio.editor_server.OUTPUT",output):
                server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                base=f"http://127.0.0.1:{server.server_port}"
                def call(path,data=None):
                    if data is None:
                        request=Request(base+path)
                    else:
                        request=Request(base+path,data=json.dumps(data).encode(),headers={"Content-Type":"application/json","Origin":base},method="POST")
                    with urlopen(request,timeout=10) as response:
                        return response.status,json.loads(response.read())
                try:
                    status,doc=call("/api/assisted/document?id="+name)
                    self.assertEqual(status,200);self.assertEqual(doc["id"],name)
                    self.assertFalse(doc["questions"]["complete"])
                    status,result=call("/api/assisted/answer",{"id":name,"question_id":"platform","value":"YouTube Shorts"})
                    self.assertEqual(status,200);self.assertEqual(result["brief"]["platform"],"YouTube Shorts")
                    status,questions_payload=call("/api/assisted/questions?id="+name+"&stage=intent")
                    self.assertEqual(status,200);self.assertEqual(questions_payload["stage"],"intent")
                    status,next_payload=call("/api/assisted/next?id="+name)
                    self.assertEqual(status,200);self.assertEqual(next_payload["action"],"answer_questions")
                    status,rights_payload=call("/api/assisted/rights",{"id":name,"ai_disclosure":True,"disclosure_text":"Contains AI-generated media.","voice_consent":"approved","music_license":"not-required","image_video_rights":"original","attribution":["Fixture creator"],"third_party":[{"name":"Fixture track","license":"licensed","source":"fixture license"}]})
                    self.assertEqual(status,200);self.assertEqual(rights_payload["rights"]["ai_disclosure"],True)
                    status,doc=call("/api/assisted/document?id="+name)
                    self.assertEqual(doc["session"]["rights"]["voice_consent"],"approved")
                    self.assertEqual(doc["session"]["rights"]["third_party"][0]["name"],"Fixture track")
                    status,result=call("/api/assisted/stage-output",{"id":name,"stage":"shotlist","payload":{"shots":[{"id":"shot_01","title":"Hook","prompt":"blue card"}]},"source":"fixture","rights":"original","consent":"not-required"})
                    self.assertEqual(status,200);self.assertEqual(result["shots"][0]["id"],"shot_01")
                    status,shots=call("/api/assisted/shots?id="+name)
                    self.assertEqual(status,200);self.assertEqual(shots[0]["shot"],"shot_01")
                    status,result=call("/api/assisted/package",{"id":name,"require_release":False})
                    self.assertEqual(status,200);self.assertTrue(result["url"].startswith("/assisted-packages/"))
                finally:
                    server.shutdown();server.server_close();thread.join(timeout=5)


if __name__=="__main__":unittest.main()

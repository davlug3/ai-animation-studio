import json
import re
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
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

    def test_frontend_source_and_built_assets_keep_workflow_contracts(self):
        root=Path(__file__).resolve().parents[1]
        source=root/"frontend/src"
        self.assertTrue((source/"App.tsx").is_file())
        self.assertTrue((source/"main.tsx").is_file())
        self.assertTrue((source/"styles.css").is_file())
        html=(root/"review/assisted.html").read_text()
        css=(root/"review/assisted.css").read_text()
        js=(root/"review/assisted.js").read_text()
        self.assertIn('id="root"',html)
        self.assertIn("/tools/assisted.js",html)
        self.assertIn("/tools/assisted.css",html)
        self.assertGreater(len(css),1000)
        app=(source/"App.tsx").read_text()
        api=(source/"lib/api.ts").read_text()
        data=(source/"lib/data.ts").read_text()
        rights=(source/"components/RightsPanel.tsx").read_text()
        approvals=(source/"components/ApprovalsPanel.tsx").read_text()
        package=(source/"components/PackagePanel.tsx").read_text()
        project=(source/"components/ProjectPanel.tsx").read_text()
        suggestion_modal=(source/"components/SuggestionModal.tsx").read_text()
        for anchor in ("step-project","step-workflow","step-prompt","step-chat","step-output","step-shots","step-package","step-rights","step-approvals","step-outputs"):
            self.assertIn(f'id="{anchor}"',app+"".join(p.read_text() for p in source.glob("components/*.tsx")))
        for endpoint in ("/api/assisted/projects","/api/assisted/document","/api/assisted/questions","/api/assisted/prompt","/api/assisted/shots","/api/assisted/new","/api/assisted/answer","/api/assisted/chat","/api/assisted/revise","/api/assisted/output","/api/assisted/stage-output","/api/assisted/suggestions","/api/assisted/approve-output","/api/assisted/rights","/api/assisted/advance","/api/assisted/approve","/api/assisted/assemble","/api/assisted/package"):
            self.assertIn(endpoint,api)
        for marker in ("EXAMPLE_BRIEFS","STYLE_SUGGESTIONS","DURATION_PRESETS","APP_OPTIONS"):
            self.assertIn(marker,data)
        for marker in ("Suggestion library","AI drafts","Optional AI drafts","not visual, factual, rights, audio"):
            self.assertIn(marker,suggestion_modal)
        self.assertIn("Browse suggestions",project)
        self.assertIn("SuggestionModal",project)
        self.assertIn("showModal",(source/"components/ui.tsx").read_text())
        for field in ("aiDisclosure","disclosureText","voiceConsent","musicLicense","imageVideoRights","attribution","thirdParty"):
            self.assertIn(field,rights)
        self.assertIn("Human approvals",approvals)
        self.assertIn("release gate",approvals.lower())
        self.assertIn("Block packaging unless the release gate passes",package)
        for marker in ("/api/assisted/rights","/api/assisted/questions","/api/assisted/output","Make a finished piece"):
            self.assertIn(marker,js)
        self.assertIn("function syncOutputStage",app)
        self.assertIn('id="step-outputs"',app+"".join(p.read_text() for p in source.glob("components/*.tsx")))
        self.assertIn('"step-outputs"',(source/"components/Rail.tsx").read_text())
        self.assertIn("aria-required",(source/"components/ProjectPanel.tsx").read_text())
        self.assertIn("frontend/node_modules/",Path(".gitignore").read_text())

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
                    with patch("studio.assisted_suggestions._choice", return_value=None):
                        status,suggestion_status=call("/api/assisted/suggestions")
                        self.assertEqual(status,200);self.assertFalse(suggestion_status["configured"])
                        status,suggestion_result=call("/api/assisted/suggestions",{"brief":"A short fixture reel","focus":"briefs"})
                        self.assertEqual(status,200);self.assertFalse(suggestion_result["ok"]);self.assertEqual(suggestion_result["code"],"no_provider")
                    with self.assertRaises(HTTPError) as caught:
                        call("/api/assisted/suggestions",["not","an","object"])
                    self.assertEqual(caught.exception.code,400)
                    caught.exception.close()
                    status,ollama_test=call("/api/settings/keys/ollama/test",{"model":""})
                    self.assertEqual(status,200);self.assertTrue(ollama_test["ok"]);self.assertEqual(ollama_test["provider"],"ollama")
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
                    envelope={"contract":"reeler.assisted.stage-output","contract_version":1,"stage":"shotlist","status":"complete","summary":"HTTP fixture shotlist","data":{"shots":[{"id":"shot_01","title":"Hook","prompt":"blue card"}]}}
                    status,check=call("/api/assisted/stage-output/validate",{"id":name,"stage":"shotlist","payload":envelope})
                    self.assertEqual(status,200);self.assertEqual(check["shot_count"],1)
                    with self.assertRaises(HTTPError) as caught:
                        call("/api/assisted/stage-output",{"id":name,"stage":"shotlist","payload":{"shots":[{"id":"shot_01","prompt":"blue card"}]}})
                    self.assertEqual(caught.exception.code,400)
                    error_body=json.loads(caught.exception.read())
                    caught.exception.close()
                    self.assertTrue(error_body["errors"])
                    self.assertFalse(assisted_document(name)["session"]["outputs"])
                    status,result=call("/api/assisted/stage-output",{"id":name,"stage":"shotlist","payload":envelope,"source":"fixture","rights":"original","consent":"not-required"})
                    self.assertEqual(status,200);self.assertEqual(result["shots"][0]["id"],"shot_01")
                    self.assertEqual(result["output"]["contract_status"],"valid")
                    status,shots=call("/api/assisted/shots?id="+name)
                    self.assertEqual(status,200);self.assertEqual(shots[0]["shot"],"shot_01")
                    status,result=call("/api/assisted/package",{"id":name,"require_release":False})
                    self.assertEqual(status,200);self.assertTrue(result["url"].startswith("/assisted-packages/"))
                    with urlopen(base+"/assisted",timeout=10) as response:
                        page=response.read().decode()
                    self.assertIn('id="root"',page);self.assertIn("/tools/assisted.css",page)
                    with urlopen(base+"/tools/assisted.css",timeout=10) as response:
                        self.assertEqual(response.status,200)
                        self.assertTrue(response.headers.get_content_type()=="text/css")
                        self.assertGreater(len(response.read()),1000)
                    with urlopen(base+"/tools/assisted.html",timeout=10) as response:
                        self.assertEqual(response.status,200)
                        html_page=response.read().decode()
                    self.assertIn('id="root"',html_page)
                finally:
                    server.shutdown();server.server_close();thread.join(timeout=5)


if __name__=="__main__":unittest.main()

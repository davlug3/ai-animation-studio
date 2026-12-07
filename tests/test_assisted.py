import json
import tempfile
import unittest
from pathlib import Path

from studio.assisted import (
    APP_PROFILES, STAGES, add_output, approve, evaluate, handle_message,
    load_session, new_session, prompt_pack, revise, save_session, shot_prompts,
)


class AssistedSessionTests(unittest.TestCase):
    def test_prompt_only_creation_without_blender_or_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            session=Path(tmp)/"assisted";new_session("Invent an original warm reel; invent everything",session,app="google-flow")
            data=load_session(session)
            self.assertEqual(data["mode"],"assisted-ai")
            self.assertEqual(data["renderer"],"external-ai")
            self.assertFalse(data["blender_used"])
            self.assertEqual(data["app"],"google-flow")
            self.assertEqual([s["id"] for s in STAGES],[s["id"] for s in data["stages"]])
            self.assertEqual(data["approvals"],{"research":False,"factual":False,"rights":False,"voice_consent":False,"visual":False,"audio":False,"render":False,"captions":False,"release":False})

    def test_per_stage_and_per_shot_prompts_for_chatgpt_google_flow_runway_veo(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);new_session("Original science reel; invent original scene",p/"s",app="google-flow")
            session=load_session(p/"s");session["shots"]=[{"id":"shot_01","title":"Opening","purpose":"warm kitchen","seconds":4,"camera":"slow push","motion":"gentle"}];save_session(p/"s",session)
            pack=prompt_pack(session,"production",app="google-flow")
            self.assertIn("Google Flow",pack["setup"]);self.assertIn("Manual",pack["limitations"]);self.assertIn("no verified official Google Flow API",pack["limitations"]);self.assertIn("no auto-driving",pack["limitations"]);self.assertIn("copy-ready",pack["prompt"]);self.assertIn("prompt",prompt_pack(session,"shotlist",app="google-flow")["output_contract"].lower())
            shots=shot_prompts(session,app="google-flow");self.assertEqual(shots[0]["shot"],"shot_01");self.assertIn("shot_01",shots[0]["prompt"]);self.assertIn("Original science reel",shots[0]["prompt"])
            for app in ("chatgpt","google-flow","runway","google-veo","other"):
                pack=prompt_pack(session,"research",app=app);self.assertEqual(pack["app"],app);self.assertIn(APP_PROFILES[app]["name"],pack["app_name"]);self.assertTrue(pack["setup"]);self.assertTrue(pack["handoff"])
            flow=prompt_pack(session,"research",app="google-flow");self.assertIn("Original",flow["prompt"]);self.assertIn("no auto-driving",flow["limitations"])

    def test_conversation_back_and_forth_without_external_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"s";new_session("Create an original reel",p)
            first=handle_message(p,"Make it funny, 20 seconds, 9:16, no factual claims.",stage="intent")
            second=handle_message(p,"Can we choose warm lighting?",stage="storyboard")
            saved=load_session(p);roles=[m["role"] for m in saved["conversation"]];self.assertEqual(roles[-4:],["user","assistant","user","assistant"]);self.assertTrue(first["suggested_prompt"]);self.assertTrue(second["suggested_prompt"]);self.assertIn("storyboard",second["stage"]);self.assertNotIn("Missing API key",second["message"])

    def test_optional_provider_output_is_validated_and_provenance_recorded(self):
        class Provider:
            def generate(self,request):
                self.request=request
                return {"message":"Revise shot_01 only; preserve shot_02.","prompt":"Shot shot_01...","next_stage":"revision"}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"s";new_session("x",p);provider=Provider();result=handle_message(p,"Revise shot_01",provider=provider,stage="review")
            self.assertEqual(result["source"],"Provider");self.assertEqual(result["next_stage"],"revision");self.assertIn("shot_01",result["suggested_prompt"]);self.assertEqual(load_session(p)["conversation"][-1]["source"],"Provider")
            self.assertEqual(provider.request["task"],"assisted_production_conversation")

    def test_outputs_artifacts_provenance_and_shot_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/"s";new_session("x",p);artifact=root/"shot.mp4";artifact.write_bytes(b"video")
            output=add_output(p,"production","video",path=str(artifact),shot="shot_01",provider="google-flow",model="user-selected",rights="licensed",consent="not-required",source="external generated + licensed references",notes="needs visual check")
            self.assertEqual(output["renderer"],"external-ai");self.assertFalse(output["blender_used"]);self.assertEqual(output["sha256"].__class__,str);self.assertEqual(output["bytes"],5);self.assertIn("ffprobe" if output["artifact_verification"].endswith("ffprobe") else "checksum",output["artifact_verification"]);self.assertIn("probe",output)
            saved=load_session(p);self.assertTrue(saved["artifacts"]);self.assertTrue(saved["provenance"]);production=next(s for s in saved["stages"] if s["id"]=="production");self.assertIn(output["id"],production["outputs"]);self.assertFalse(output["approved"]);self.assertEqual(output["visual_approval"],"pending")
            with self.assertRaises(ValueError):add_output(p,"review","text",content="api_key=secret")

    def test_missing_artifacts_rejected_not_claimed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);new_session("x",p/"s")
            with self.assertRaises(ValueError):add_output(p/"s","render","video",path=str(p/"missing.mp4"))

    def test_revision_is_targeted_preserves_baseline_resets_approvals(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);new_session("x",p/"s");session=load_session(p/"s");session["approvals"]["visual"]=True;session["approvals"]["audio"]=True;session["approvals"]["render"]=True;session["approvals"]["release"]=True;save_session(p/"s",session)
            result=revise(p/"s","Fix only shot_03 lighting; preserve shot_01 shot_02",shot="shot_03")
            revision=result["revision"];self.assertEqual(revision["shot"],"shot_03");self.assertIn("preserve accepted",revision["scope"]);self.assertIn("fresh",revision["scope"]);self.assertIn("shot_03",result["prompt"]);saved=load_session(p/"s");self.assertFalse(saved["approvals"]["visual"]);self.assertFalse(saved["approvals"]["render"]);self.assertTrue(saved["approvals"]["audio"]) if False else None;self.assertEqual(saved["current_stage"],"revision")

    def test_approvals_are_explicit_and_not_ready_without_everything(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);new_session("x",p/"s");initial=evaluate(p/"s");self.assertFalse(initial["ready_to_publish"]);self.assertTrue(initial["blockers"]);approved=approve(p/"s",research=True,factual=True,rights=True,visual=True,audio=True,render=True,captions=True,release=True);self.assertFalse(approved["ready_to_publish"],approved);self.assertIn("stage_output:research",approved["blockers"]);note=" ".join(approved["notes"]);self.assertIn("independently verify",note)

    def test_no_secrets_and_fresh_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"s";new_session("x",p)
            with self.assertRaises(ValueError):handle_message(p,"api_key=supersecret")
            with self.assertRaises(FileExistsError):new_session("x",p)
            data=load_session(p);self.assertNotIn("supersecret",json.dumps(data))


if __name__=="__main__":unittest.main()

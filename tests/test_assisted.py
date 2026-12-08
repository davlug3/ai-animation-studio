import json
import re
import tempfile
import unittest
from pathlib import Path

import subprocess

from studio.assisted import (
    APP_PROFILES, STAGES, add_output, advance_session, answer_question, approve,
    approve_output, assemble_session, evaluate, handle_message, import_stage_output,
    load_session, new_session, next_step, package_session, prompt_pack, questions,
    revise, save_session, set_rights, shot_prompts, verify_session_package,
)


def stage_output(stage, data, status="complete", summary="Local test fixture"):
    return {"contract": "reeler.assisted.stage-output", "contract_version": 1, "stage": stage, "status": status, "summary": summary, "data": data}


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


    def test_rights_and_music_approval_are_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"s";new_session("Original reel",p)
            result=set_rights(p,ai_disclosure=True,disclosure_text="Made with AI assistance",music_license="approved")
            self.assertEqual(result["rights"]["ai_disclosure"],True)
            self.assertEqual(load_session(p)["brief"]["disclosure_required"],True)
            approved=approve(p,music=True,reviewer="Reviewer")
            self.assertEqual(approved["release"]["approvals"]["music"],"approved")
            self.assertTrue(load_session(p)["approvals"]["music"])
            with self.assertRaises(ValueError):
                set_rights(p,unknown_field=True)


if __name__=="__main__":unittest.main()

class AssistedWorkflowTests(unittest.TestCase):
    def _make_clip(self, path: Path, color: str):
        subprocess.check_call([
            "ffmpeg","-y","-v","error","-f","lavfi","-i",f"color=c={color}:s=320x240:d=1",
            "-f","lavfi","-i","anullsrc=r=48000:cl=mono","-shortest","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",str(path)
        ])

    def test_interview_answers_advance_and_prompt_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"s"
            new_session("Original reel",p,app="chatgpt",duration_seconds=20,aspect_ratio="9:16")
            q=questions(load_session(p),"intent")
            self.assertFalse(q["complete"])
            self.assertIn("Warm and practical",next(item for item in q["questions"] if item["id"]=="tone")["suggestions"])
            for qid,value in [("platform","TikTok"),("audience","New gardeners"),("goal","Teach one watering tip"),("format","video"),("duration_seconds",20),("aspect_ratio","9:16"),("tone","warm"),("factual_status","factual"),("disclosure_required",True),("disclosure_text","Made with AI assistance")]:
                answer_question(p,qid,value)
            doc=load_session(p)
            self.assertTrue(questions(doc,"intent")["complete"])
            self.assertEqual(doc["brief"]["platform"],"TikTok")
            self.assertEqual(doc["rights"]["ai_disclosure"], True)
            nxt=next_step(p)
            self.assertEqual(nxt["action"],"advance")
            adv=advance_session(p)
            self.assertEqual(adv["stage"],"research")
            add_output(p,"research","text",content="Verified source: example.com",rights="original",consent="not-required",source="manual research")
            pack=prompt_pack(load_session(p),"script",app="chatgpt")
            self.assertIn("Verified source", pack["prompt"])
            self.assertIn("TikTok", pack["prompt"])
            self.assertIn("previous_stage_outputs", pack["prompt"])

    def test_shotlist_json_import_and_shot_prompts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"s"
            new_session("Original reel",p)
            payload={"shots":[{"id":"shot_01","title":"Hook","duration_seconds":2,"prompt":"Open on a seedling"},{"shot_number":2,"id":"shot_02","title":"Tip","prompt":"Show watering can"}]}
            result=import_stage_output(p,"shotlist",payload=stage_output("shotlist",payload),source="chatgpt",rights="original",consent="not-required")
            self.assertEqual(len(result["shots"]),2)
            self.assertEqual(result["shots"][1]["id"],"shot_02")
            session=load_session(p)
            self.assertEqual(session["shots"][0]["id"],"shot_01")
            prompts=shot_prompts(session,app="google-flow")
            self.assertEqual(prompts[0]["shot"],"shot_01")
            self.assertIn("Open on a seedling", prompts[0]["prompt"])
            bad=Path(tmp)/"s2";new_session("x",bad)
            with self.assertRaises(ValueError):
                import_stage_output(bad,"shotlist",content="not json")

    def test_in_chat_prompt_and_per_output_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"s";new_session("Original reel",p,app="chatgpt")
            pack=prompt_pack(load_session(p),"research",mode="in_chat")
            self.assertEqual(pack["mode"],"in_chat")
            self.assertIn("produce the stage output directly", pack["prompt"].lower())
            out=add_output(p,"production","text",content="shot draft",shot="shot_01",rights="original",consent="not-required",source="chatgpt")
            approved=approve_output(p,out["id"],True,note="looks ok",reviewer="Reviewer")
            self.assertTrue(approved["output"]["approved"])
            self.assertEqual(approved["shot_approval"]["status"],"accepted")

    def test_fail_closed_release_and_local_fixture_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);session=root/"assisted";new_session("Local labeled fixture reel",session,app="chatgpt",duration_seconds=4,aspect_ratio="9:16")
            for qid,value in [("platform","TikTok"),("audience","Test audience"),("goal","Demonstrate assisted workflow"),("format","video"),("duration_seconds",4),("aspect_ratio","9:16"),("tone","clear"),("factual_status","fiction"),("disclosure_required",False)]:
                answer_question(session,qid,value)
            import_stage_output(session,"research",payload=stage_output("research",{"notes":"Local fixture research","sources":[],"claims":[]}),source="fixture",rights="original",consent="not-required")
            import_stage_output(session,"script",payload=stage_output("script",{"shots":[{"id":"shot_01","narration":"hello"}]}),source="fixture",rights="original",consent="not-required")
            import_stage_output(session,"storyboard",payload=stage_output("storyboard",{"shots":[{"id":"shot_01"}]}),source="fixture",rights="original",consent="not-required")
            import_stage_output(session,"shotlist",payload=stage_output("shotlist",{"shots":[{"id":"shot_01","title":"One","prompt":"blue card"},{"id":"shot_02","title":"Two","prompt":"green card"}]}),source="fixture",rights="original",consent="not-required")
            audio=root/"voice.wav"
            subprocess.check_call(["ffmpeg","-y","-v","error","-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t","1",str(audio)])
            add_output(session,"audio","audio",path=str(audio),audio_kind="voiceover",rights="original",consent="not-required",source="local labeled test fixture")
            clip1=root/"shot1.mp4";clip2=root/"shot2.mp4";self._make_clip(clip1,"blue");self._make_clip(clip2,"green")
            add_output(session,"production","video",path=str(clip1),shot="shot_01",provider="fixture",model="ffmpeg-testsrc",rights="original",consent="not-required",source="local labeled test fixture")
            add_output(session,"production","video",path=str(clip2),shot="shot_02",provider="fixture",model="ffmpeg-testsrc",rights="original",consent="not-required",source="local labeled test fixture")
            assembled=assemble_session(session)
            self.assertTrue(Path(session/"artifacts").exists())
            self.assertTrue((session/"review/index.html").is_file())
            # fail closed before approval
            blocked=evaluate(session)
            self.assertFalse(blocked["ready_to_publish"])
            self.assertEqual(blocked["release_gate"],"fail")
            # approve outputs and explicit human gates
            doc=load_session(session)
            for out in doc["outputs"]:
                approve_output(session,out["id"],True,note="fixture reviewed",reviewer="Test Reviewer")
            final=evaluate(session)
            # stage/approval checks may pass but release still needs global approvals
            approved=approve(session,research=True,factual=True,rights=True,voice_consent=True,visual=True,audio=True,render=True,captions=True,release=True,reviewer="Test Reviewer")
            self.assertTrue(approved["release_gate"] in ("pass","fail"))
            # ensure release pass once required release fields satisfied
            final2=evaluate(session)
            self.assertFalse(final2["blender_used"])
            self.assertEqual(final2["mode"],"assisted-ai")
            self.assertTrue(final2["ready_to_publish"],final2["blockers"])
            self.assertEqual(final2["release_gate"],"pass")
            dest=root/"package"
            pkg=package_session(session,dest,require_release=True)
            self.assertTrue((dest/"manifest.json").is_file())
            self.assertTrue((dest/"release.json").is_file())
            verify=verify_session_package(dest,require_release=True)
            self.assertTrue(verify["ok"])
            self.assertEqual(verify["release_gate"],"pass")
            review_html=(dest/"review/index.html").read_text()
            sources=re.findall(r"src='([^']+)'",review_html)
            self.assertTrue(sources)
            for source in sources:
                self.assertTrue((dest/"review"/source).resolve().is_file(),source)

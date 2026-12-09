import json
import shutil
import tempfile
import unittest
from pathlib import Path
from studio.director import inspect_plan, execute


class DirectorTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.project=self.root/"project"
        shutil.copytree("benchmarks/product-studio",self.project)

    def test_plan(self):
        p=inspect_plan(self.project)
        self.assertEqual(p["authoring_mode"],"external_agent")
        self.assertEqual(len(p["shots"]),2)
        self.assertIn("assets.json",p["inputs"])

    def test_unsupported_capability(self):
        path=self.project/"brief.json"
        data=json.loads(path.read_text())
        data["required_capabilities"].append("not-supported")
        path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            inspect_plan(self.project)

    def test_existing_output_preserved(self):
        output=self.root/"run"
        output.mkdir()
        (output/"approved.txt").write_text("keep")
        with self.assertRaises(FileExistsError):
            execute(self.project,output)
        self.assertEqual((output/"approved.txt").read_text(),"keep")

    def test_auto_numbering(self):
        from studio.director import allocate_run
        a=allocate_run(self.project,self.root/"runs")
        b=allocate_run(self.project,self.root/"runs")
        self.assertEqual(a.name,"director-project-run-01")
        self.assertEqual(b.name,"director-project-run-02")

    def test_review_artifact_validation(self):
        from studio.production_review import publish_review
        out=self.root/"review-run"
        (out/"hero").mkdir(parents=True)
        artifacts=[]
        for name in ("hero/scene.blend","hero/000001.png"):
            (out/name).write_bytes(b"fixture")
            artifacts.append({"path":name,"bytes":7})
        plan={"status":"ready_for_review","brief":{"prompt":"<script>","limitations":[]},"shots":[{"id":"hero","frames":1}],"artifacts":artifacts}
        page=publish_review(out,plan)
        html=(out/page).read_text()
        self.assertIn("&lt;script&gt;",html)
        self.assertIn("../hero/000001.png",html)
        (out/"hero/000001.png").unlink()
        with self.assertRaises(ValueError):
            publish_review(out,plan)

    def test_comparison_baseline(self):
        from studio.production_review import load_comparison, attach_comparison
        plan=inspect_plan(self.project)
        old=self.root/"old"
        old.mkdir()
        artifacts=[]
        for shot in plan["shots"]:
            rel=shot["id"]+"/000001.png"
            (old/rel).parent.mkdir()
            (old/rel).write_bytes(b"frame")
            artifacts.append({"path":rel,"bytes":5})
        (old/"run.json").write_text(json.dumps({**plan,"status":"ready_for_review","artifacts":artifacts}))
        comparison=load_comparison(old,plan)
        new=self.root/"new"
        attach_comparison(new,comparison)
        self.assertEqual((new/"comparison/hero/000001.png").read_bytes(),b"frame")
        (old/"hero/000001.png").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            load_comparison(old,plan)

    def test_resume_preserves_rendered_artifacts(self):
        from unittest.mock import patch
        from studio.director import digest
        out=self.root/"failed-run";out.mkdir()
        plan=inspect_plan(self.project)
        from test_frame_integrity import png
        checkpoint=[]
        for shot in plan["shots"]:
            for name in ["scene.blend",*[f"{f:06d}.png" for f in range(1,shot["frames"]+1)]]:
                path=out/shot["id"]/name;path.parent.mkdir(exist_ok=True);path.write_bytes(png() if path.suffix==".png" else b"fixture")
                checkpoint.append(dict(path=str(path.relative_to(out)),bytes=path.stat().st_size,sha256=digest(path)))
        manifest=out/"run.json"
        saved=dict(plan,status="failed",device="CPU",visual_approval="pending",resume_stage="post_render",render_checkpoint=checkpoint)
        manifest.write_text(json.dumps(saved))
        def inspect(args,**kwargs):
            if "export_workspace_mesh.py" in " ".join(args):
                Path(args[-1]).write_text(json.dumps({"frame":1,"parts":[]}))
                return
            self.assertIn("scene_inspector.py", " ".join(args))
            Path(args[-1]).write_text(json.dumps(dict(structural_pass=True,issues=[])))
        with patch("studio.visual_quality.decode",return_value=bytes(64*64*3)),patch("studio.director.subprocess.run",side_effect=inspect) as run,patch("studio.director.command",side_effect=lambda b,a,m:[b,*a]):
            result=execute(self.project,resume=out)
            self.assertEqual(result["status"],"ready_for_review")
            self.assertEqual(run.call_count,2*len(plan["shots"]))

    def test_resume_interrupted_render_stage(self):
        from unittest.mock import patch
        from studio.director import digest
        out=self.root/"failed-render";out.mkdir()
        plan=inspect_plan(self.project)
        from test_frame_integrity import png
        # simulate build completed, render interrupted (no frames)
        build_checkpoint={}
        for shot in plan["shots"]:
            rel=shot["id"]+"/scene.blend";path=out/rel;path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"fixture")
            build_checkpoint[rel]=digest(path)
        manifest=out/"run.json"
        saved=dict(plan,status="failed",device="CPU",visual_approval="pending",resume_stage="render",build_checkpoint=build_checkpoint,render_checkpoint=[])
        manifest.write_text(json.dumps(saved))
        def fake_run(args,**kwargs):
            cmd=" ".join(map(str,args))
            if args[:3]==[__import__('sys').executable,"-m","studio"] and args[3]=="render":
                for shot in plan["shots"]:
                    for f in range(1,shot["frames"]+1):
                        (out/shot["id"]/f"{f:06d}.png").write_bytes(png())
                return type("R",(),{"returncode":0})()
            if "export_workspace_mesh.py" in cmd:
                Path(args[-1]).write_text(json.dumps({"frame":1,"parts":[]}))
                return type("R",(),{"returncode":0})()
            if "scene_inspector.py" in cmd:
                Path(args[-1]).write_text(json.dumps(dict(structural_pass=True,issues=[])))
                return type("R",(),{"returncode":0})()
            raise AssertionError(args)
        with patch("studio.visual_quality.decode",return_value=bytes(64*64*3)),patch("studio.director.subprocess.run",side_effect=fake_run) as run,patch("studio.director.command",side_effect=lambda b,a,m:[b,*a]):
            result=execute(self.project,resume=out)
            self.assertEqual(result["status"],"ready_for_review")
            self.assertEqual(run.call_count,1+2*len(plan["shots"]))

    def test_resume_rejects_input_drift(self):
        from unittest.mock import patch
        from studio.director import digest
        out=self.root/"drift-run";out.mkdir()
        plan=inspect_plan(self.project)
        manifest=out/"run.json"
        saved=dict(plan,status="failed",device="CPU",visual_approval="pending",resume_stage="post_render",render_checkpoint=[])
        manifest.write_text(json.dumps(saved))
        p=self.project/"brief.json";d=json.loads(p.read_text());d["prompt"]="changed";p.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError,"Resume inputs or device changed"):
            execute(self.project,resume=out)
            with self.assertRaisesRegex(ValueError,"Only failed"):execute(self.project,resume=out)
            manifest.write_text(json.dumps(saved))
            (out/checkpoint[0]["path"]).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"artifacts changed"):execute(self.project,resume=out)
            self.assertEqual(run.call_count,2*len(plan["shots"]))

    def test_resume_interrupted_render_stage(self):
        from unittest.mock import patch
        from studio.director import digest
        out=self.root/"failed-render";out.mkdir()
        plan=inspect_plan(self.project)
        from test_frame_integrity import png
        # simulate build completed, render interrupted (no frames)
        build_checkpoint={}
        for shot in plan["shots"]:
            rel=shot["id"]+"/scene.blend";path=out/rel;path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"fixture")
            build_checkpoint[rel]=digest(path)
        manifest=out/"run.json"
        saved=dict(plan,status="failed",device="CPU",visual_approval="pending",resume_stage="render",build_checkpoint=build_checkpoint,render_checkpoint=[])
        manifest.write_text(json.dumps(saved))
        def fake_run(args,**kwargs):
            cmd=" ".join(map(str,args))
            if args[:3]==[__import__('sys').executable,"-m","studio"] and args[3]=="render":
                for shot in plan["shots"]:
                    for f in range(1,shot["frames"]+1):
                        (out/shot["id"]/f"{f:06d}.png").write_bytes(png())
                return type("R",(),{"returncode":0})()
            if "export_workspace_mesh.py" in cmd:
                Path(args[-1]).write_text(json.dumps({"frame":1,"parts":[]}))
                return type("R",(),{"returncode":0})()
            if "scene_inspector.py" in cmd:
                Path(args[-1]).write_text(json.dumps(dict(structural_pass=True,issues=[])))
                return type("R",(),{"returncode":0})()
            raise AssertionError(args)
        with patch("studio.visual_quality.decode",return_value=bytes(64*64*3)),patch("studio.director.subprocess.run",side_effect=fake_run) as run,patch("studio.director.command",side_effect=lambda b,a,m:[b,*a]):
            result=execute(self.project,resume=out)
            self.assertEqual(result["status"],"ready_for_review")
            self.assertEqual(run.call_count,1+2*len(plan["shots"]))

    def test_resume_rejects_input_drift(self):
        from unittest.mock import patch
        from studio.director import digest
        out=self.root/"drift-run";out.mkdir()
        plan=inspect_plan(self.project)
        manifest=out/"run.json"
        saved=dict(plan,status="failed",device="CPU",visual_approval="pending",resume_stage="post_render",render_checkpoint=[])
        manifest.write_text(json.dumps(saved))
        p=self.project/"brief.json";d=json.loads(p.read_text());d["prompt"]="changed";p.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError,"Resume inputs or device changed"):
            execute(self.project,resume=out)

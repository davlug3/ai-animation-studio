import tempfile
import unittest
from pathlib import Path
from studio.production_runtime import Runtime
from studio.workspace_api import create_linked,import_project
from studio.hybrid_assembly import create_assembly,resolve_clip,submit
from studio.artifact_integrity import artifact

class HybridAssemblyTests(unittest.TestCase):
    def test_pinned_clip_and_queue(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            runtime=Runtime(root)
            session=root/"assisted"/"session-a"/"session.json"
            session.parent.mkdir(parents=True)
            session.write_text("{}")
            native=import_project(runtime,Path(__file__).resolve().parents[1],"native-a","d1-two-shot")
            revision=create_linked(runtime,"hybrid-a","hybrid","session-a","native-a")
            job=runtime.submit_native("native-a",native)["render"]
            attempt=runtime.jobs.claim("blender")["attempt"]
            output=root/"production-attempts"/job/attempt
            output.mkdir(parents=True)
            (output/"clip.mp4").write_bytes(b"fixture")
            runtime.jobs.finish(job,attempt,True,result={"output":f"{job}/{attempt}","manifest":[artifact(output,"clip.mp4")]})
            clip={"job":job,"path":"clip.mp4"}
            self.assertEqual(resolve_clip(runtime,"hybrid-a",revision,clip)[0],output/"clip.mp4")
            new=create_assembly(runtime,"hybrid-a",revision,[clip])
            self.assertEqual(runtime.jobs.get(submit(runtime,"hybrid-a",new)["assemble"])["revision"],new)
            (output/"clip.mp4").write_bytes(b"tampered")
            with self.assertRaises(ValueError):resolve_clip(runtime,"hybrid-a",revision,clip)

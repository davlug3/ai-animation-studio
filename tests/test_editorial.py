import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from studio.production_runtime import Runtime
from studio.asset_library import AssetLibrary
from studio.editorial import save,submit,validate
from studio.artifact_integrity import verify

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class EditorialTests(unittest.TestCase):
    def test_multitrack_export_and_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);runtime=Runtime(root)
            source=root/"fixture";source.mkdir()
            for name,color in (("red","red"),("blue","blue")):
                subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i",f"color=c={color}:s=64x64:r=24:d=1","-c:v","libx264","-pix_fmt","yuv420p",str(source/(name+".mp4"))],check=True,timeout=30)
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=2","-c:a","pcm_s16le",str(source/"tone.wav")],check=True,timeout=30)
            lib=AssetLibrary(root);rights={"source":"Test fixture","author":"CI","license":"CC0-1.0"}
            def publish(name,kind,path):
                row=lib.publish(source,name,kind,name,[path],rights)
                return {"kind":"asset","asset":name,"version":row["version"],"path":path}
            red=publish("red","video","red.mp4");blue=publish("blue","video","blue.mp4");tone=publish("tone","audio","tone.wav")
            def clip(id,source,start,frames,fade=0,offset=0,gain=1):
                return {"id":id,"source":source,"start":start,"in":offset,"frames":frames,"fade":fade,"gain":gain}
            doc={"fps":24,"resolution":[64,64],"tracks":[{"id":"v1","kind":"video","clips":[clip("a",red,0,18),clip("b",blue,12,18,6)]},{"id":"v2","kind":"video","clips":[clip("overlay",red,24,6,offset=4)]},{"id":"a1","kind":"audio","clips":[clip("tone",tone,0,30,gain=.4)]}]}
            from studio.editorial_extras import waveform,srt,validate_extras
            peaks=waveform(runtime,tone,0,24,24)["peaks"]
            self.assertEqual(len(peaks),160)
            self.assertTrue(all(0.08<p<0.15 for p in peaks),peaks)
            doc["captions"]=[{"start":0,"end":12,"text":"First caption"},{"start":12,"end":30,"text":"Second caption"}]
            doc["preset"]="custom"
            doc["tracks"][0]["clips"][1]["transition"]="wipeleft"
            self.assertIn("00:00:00,500 --> 00:00:01,250",srt(doc))
            for preset,res in (("vertical-1080",[1080,1920]),("landscape-1080",[1920,1080]),("square-1080",[1080,1080])):
                validate_extras({**doc,"preset":preset,"resolution":res},30)
            with self.assertRaises(ValueError):validate_extras({**doc,"preset":"vertical-1080"},30)
            with self.assertRaises(ValueError):validate_extras({**doc,"captions":[{"start":0,"end":31,"text":"Invalid"}]},30)
            self.assertEqual(validate(runtime,doc)["frames"],30)
            rev=save(runtime,"edit",doc)
            rev2=save(runtime,"edit",doc,rev)
            with self.assertRaises(ValueError):save(runtime,"edit",doc,rev)
            ids=submit(runtime,"edit",rev2)
            result=runtime.run_shared_once()
            self.assertEqual(result["id"],ids["editorial"])
            self.assertEqual(result["state"],"complete",result)
            base=root/"production-attempts"/result["result"]["output"]
            self.assertTrue(verify(base,result["result"]["manifest"]))
            self.assertEqual((base/"captions.srt").read_text(),srt(doc))
            self.assertIn("captions.srt",[a["path"] for a in result["result"]["manifest"]])
            streams=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(base/"production.mp4")]))["streams"]
            self.assertEqual({s["codec_type"] for s in streams},{"video","audio"})
            doc["tracks"][0]["clips"][1]["fade"]=0
            with self.assertRaises(ValueError):validate(runtime,doc)

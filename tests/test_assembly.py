import json, shutil, subprocess, tempfile, unittest
from pathlib import Path
from studio.assembly import assemble, validate

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'Requires FFmpeg')
class AssemblyTests(unittest.TestCase):
    def test_native_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);run=root/'director-test-run-01';run.mkdir()
            (run/'run.json').write_text(json.dumps({'status':'ready_for_review','shots':[{'id':'a','frames':8},{'id':'b','frames':8}]}))
            for name,color in [('a','red'),('b','blue')]:
                folder=run/name;folder.mkdir()
                subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'color={color}:s=64x64:r=24','-frames:v','8','-threads','1',str(folder/'%06d.png')],check=True)
            (root/'audio').mkdir()
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=1',str(root/'audio'/'tone.wav')],check=True)
            c={'run':run.name,'fps':24,'clips':[{'shot':'a','start':2,'end':7},{'shot':'b','start':1,'end':6,'transition':2}], 'audio':[{'file':'tone.wav','start':0.02,'gain':0.5},{'file':'tone.wav','start':0.1,'gain':0.3}]}
            target=assemble(root,c,root/'export');self.assertTrue(target.is_file())
            report=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(target)],text=True));self.assertEqual({s['codec_name'] for s in report['streams']},{'h264','aac'})
            self.assertEqual(json.loads((target.parent/'assembly.json').read_text())['frames'],10)
            c['clips'][0]['start']=0
            with self.assertRaises(ValueError):validate(root,c)

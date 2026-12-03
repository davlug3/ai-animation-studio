"""Build an isolated corrective-shape experiment from a candidate Blender file."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio.deformation.correctives import add_correctives
from studio.parameter_spec import load_parameters
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]);out.mkdir(parents=True,exist_ok=True)
params=load_parameters(Path(__file__).resolve().parents[1]/'studio/parameters/correctives.json',args[1] if len(args)>1 else None)
mesh=bpy.data.objects['hero.continuous_garment'];control=bpy.data.objects['hero.rig']
report=add_correctives(mesh,control,params)
s=bpy.context.scene;values={}
for f in range(s.frame_start,s.frame_end+1):
    s.frame_set(f);bpy.context.view_layer.update()
    values[str(f)]={k.name:k.value for k in mesh.data.shape_keys.key_blocks if k.name.startswith('PSD.')}
(out/'corrective-audit.json').write_text(json.dumps({'configuration':params,'keys':report,'activation':values},indent=2))
print(report)
s.frame_set(s.frame_start)
bpy.ops.wm.save_as_mainfile(filepath=str((out/'body.blend').resolve()))

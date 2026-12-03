"""Build a deformation-rig candidate without altering the control scene."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio.deformation.rig import build_deform_rig,rebind
from studio.parameter_spec import load_parameters
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]);out.mkdir(parents=True,exist_ok=True)
p=load_parameters(Path(__file__).resolve().parents[1]/'studio/parameters/deformation.json',args[1] if len(args)>1 else None)
s=bpy.context.scene;control=bpy.data.objects['hero.rig'];mesh=bpy.data.objects['hero.continuous_garment']
deform=build_deform_rig(control,int(p['twist_segments']))
rebind(mesh,control,deform,int(p['twist_segments']),p['shoulder_fraction'],p['twist_fraction'],'dqs' if p['preserve_volume'] else 'lbs',p['corrective_smoothing'],int(p['influence_limit']))
error=0
for f in range(s.frame_start,s.frame_end+1):
    s.frame_set(f);bpy.context.view_layer.update()
    for b in control.pose.bones:
        a=deform.matrix_world@deform.pose.bones[b.name].matrix
        c=control.matrix_world@b.matrix
        error=max(error,max(abs(a[i][j]-c[i][j]) for i in range(4) for j in range(4)))
report={'control_bones':len(control.data.bones),'deform_bones':len(deform.data.bones),'max_control_transform_error':error,'max_influences':max(len(v.groups) for v in mesh.data.vertices),'configuration':p,'max_weight_error':max(abs(sum(g.weight for g in v.groups)-1) for v in mesh.data.vertices)}
print(report);(out/'rig-audit.json').write_text(json.dumps(report,indent=2))
if error>1e-4 or report['max_weight_error']>1e-5:raise RuntimeError('Rig regression gate failed')
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str((out/'body.blend').resolve()))

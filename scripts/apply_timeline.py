"""Apply a validated timeline to named Blender objects without replacing their rigs."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio.timeline import validate_timeline,sample_track
args=sys.argv[sys.argv.index('--')+1:]
doc=validate_timeline(json.loads(Path(args[0]).read_text()))
scene=bpy.context.scene
targets={}
for t in doc['tracks']:
    name=t['target']
    if name not in bpy.data.objects:raise ValueError('Missing object: '+name)
    targets[name]=bpy.data.objects[name]
scene.frame_start=1;scene.frame_end=doc['frames']
scene.render.fps=round(doc['fps']);scene.render.fps_base=scene.render.fps/doc['fps']
for t in doc['tracks']:
    o=targets[t['target']];prop=t['property']
    for f in range(1,doc['frames']+1):
        value=sample_track(t,f)
        if prop=='visibility':
            o.hide_render=not bool(value[0]);o.keyframe_insert(data_path='hide_render',frame=f)
        else:
            attr='rotation_euler' if prop=='rotation_deg' else prop
            if prop=='rotation_deg':o.rotation_mode='XYZ';value=tuple(math.radians(x) for x in value)
            setattr(o,attr,value);o.keyframe_insert(data_path=attr,frame=f)
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[1]).resolve()))

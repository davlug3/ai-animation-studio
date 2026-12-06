import bpy, sys, json
from pathlib import Path
from mathutils import Vector

action,spec,shot_id,out,device=sys.argv[sys.argv.index('--')+1:]
d=json.loads(Path(spec).read_text()); shot=next(s for s in d['shots'] if s['id']==shot_id)
root=Path(out)/shot_id; root.mkdir(parents=True,exist_ok=True); blend=root/'scene.blend'

def material(name,color,metal=0,rough=.4):
    m=bpy.data.materials.new(name); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough; return m

def cube(name,loc,scale,mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); ob=bpy.context.object; ob.name=name; ob.scale=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); ob.data.materials.append(mat); b=ob.modifiers.new('Rounded edges','BEVEL'); b.width=.06; b.segments=4
    if hasattr(ob.data, 'use_auto_smooth'): ob.data.use_auto_smooth = True
    ob.modifiers.new('Normals','WEIGHTED_NORMAL'); return ob

def aim(ob,p): ob.rotation_euler=(Vector(p)-ob.location).to_track_quat('-Z','Y').to_euler()
def light(name,loc,power,size,color):
    bpy.ops.object.light_add(type='AREA',location=loc); ob=bpy.context.object; ob.name=name; ob.data.energy=power; ob.data.shape='DISK'; ob.data.size=size; ob.data.color=color; aim(ob,(0,0,1.2))

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
    blue=material('Robot enamel',(.06,.22,.32),.65); dark=material('Joint rubber',(.035,.04,.05)); floor=material('Stage',(.09,.10,.12),.15)
    cube('Floor',(0,0,-.15),(200,200,.3),floor)
    cube('Body',(0,0,1.05),(.7,.45,.8),blue)
    head=cube('Head',(0,0,1.75),(.62,.48,.48),blue)
    for x in (-.17,.17):
        eye=cube('Eye',(x,-.255,1.78),(.12,.07,.10),dark); eye.parent=head; eye.matrix_parent_inverse=head.matrix_world.inverted()
    for x in (-.48,.48): cube('Arm',(x,0,1.05),(.18,.25,.65),blue)
    for x in (-.2,.2): cube('Leg',(x,0,.35),(.24,.28,.65),dark)
    head.rotation_euler.z=-.15; head.keyframe_insert(data_path='rotation_euler',frame=1); head.rotation_euler.z=.2; head.keyframe_insert(data_path='rotation_euler',frame=shot['frames'])
    light('Key',(3,-4,5),850,4,(1,.82,.65)); light('Fill',(-4,-2,3),450,3,(.55,.75,1)); light('Rim',(1,3,4),1000,3,(.7,.85,1))
    bpy.ops.object.camera_add(); cam=bpy.context.object; cam.data.lens=50; sc.camera=cam
    for f,k in [(1,'camera_start'),(shot['frames'],'camera_end')]:
        cam.location=shot[k]; aim(cam,(0,0,1.1)); cam.keyframe_insert(data_path='location',frame=f); cam.keyframe_insert(data_path='rotation_euler',frame=f)
    sc.render.engine='CYCLES'; sc.cycles.samples=32; sc.cycles.use_denoising=getattr(bpy.app.build_options, "cycles", False) and getattr(bpy.app.build_options, "cycles_oidn", False); sc.render.resolution_x,sc.render.resolution_y=d['resolution']; sc.render.resolution_percentage=100; sc.render.fps=d['fps']; sc.frame_start=1; sc.frame_end=shot['frames']; sc.render.image_settings.file_format='PNG'; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(blend))
if action=='build':
    if d.get('schema_version')==2:
        sys.path.insert(0,str(Path(__file__).parent))
        from spec import load_v2
        from scene_v2 import build as build_v2
        d,cat=load_v2(Path(spec))
        build_v2(d,cat,shot,blend)
    else: build()
else:
    bpy.ops.wm.open_mainfile(filepath=str(blend)); sc=bpy.context.scene
    if device!='CPU':
        prefs=bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type=device; prefs.refresh_devices(); available=[x for x in prefs.devices if x.type==device]; assert available,'Requested GPU unavailable';
        for x in prefs.devices: x.use=x in available
        sc.cycles.device='GPU'
    else: sc.cycles.device='CPU'
    if any(m.type=='FLUID' and m.fluid_type=='DOMAIN' for o in sc.objects for m in o.modifiers):
        sys.path.insert(0,str(Path(__file__).parent))
        from fluid import bake
        bake(sc)
    sys.path.insert(0,str(Path(__file__).parent))
    from frame_integrity import complete_png
    for f in range(sc.frame_start,sc.frame_end+1):
        target=root/f'{f:06d}.png'
        sc.frame_set(f)
        if complete_png(target): continue
        partial=target.with_name(target.stem+'.partial.png')
        partial.unlink(missing_ok=True)
        sc.render.filepath=str(partial); bpy.ops.render.render(write_still=True)
        if not complete_png(partial):raise RuntimeError('Incomplete rendered frame: '+str(partial))
        partial.replace(target)

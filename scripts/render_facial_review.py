"""Render matched orthographic portrait views of the facial rig."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve();out.mkdir(parents=True,exist_ok=True)
frames=[int(x) for x in args[1].split(',')] if len(args)>1 and args[1]!='all' else None
angles=args[2].split(',') if len(args)>2 else ['side','front','quarter']
s=bpy.context.scene;head=bpy.data.objects['hero.head'];cam=s.camera
palette={'shirt':(.09,.32,.55),'pants':(.20,.29,.40),'skin':(.65,.38,.23),'shoe':(.055,.08,.12)}
for m in bpy.data.materials:
    bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m.use_nodes else None
    color=palette.get(m.name,tuple(bs.inputs['Base Color'].default_value[:3]) if bs else tuple(m.diffuse_color[:3]))
    if m.name in ('floor','stage','ground'):color=(.12,.16,.21)
    m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
    g=n.new('ShaderNodeNewGeometry');v=n.new('ShaderNodeVectorMath');v.operation='DOT_PRODUCT';v.inputs[1].default_value=(.35,-.65,.67)
    l.new(g.outputs['Normal'],v.inputs[0]);r=n.new('ShaderNodeMapRange')
    r.inputs['From Min'].default_value=-1;r.inputs['From Max'].default_value=1;r.inputs['To Min'].default_value=.35;r.inputs['To Max'].default_value=1.05
    l.new(v.outputs['Value'],r.inputs['Value'])
    e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(*color,1);l.new(r.outputs[0],e.inputs['Strength'])
    o=n.new('ShaderNodeOutputMaterial');l.new(e.outputs[0],o.inputs['Surface'])
s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=False;s.cycles.max_bounces=0
s.view_settings.view_transform='Standard';s.view_settings.exposure=0
s.render.resolution_x=600;s.render.resolution_y=600;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';cam.data.type='ORTHO';cam.data.ortho_scale=.75
cam.animation_data_clear()
offsets={'side':Vector((1.2,0,.02)),'front':Vector((0,-1.2,.02)),'quarter':Vector((.8,-1.,.12))}
frames=frames or list(range(s.frame_start,s.frame_end+1))
for angle in angles:
    folder=out/angle;folder.mkdir(parents=True,exist_ok=True)
    off=offsets[angle]
    for f in frames:
        s.frame_set(f);bpy.context.view_layer.update()
        c=head.matrix_world.translation.copy()
        cam.location=c+off;cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
        s.render.filepath=str(folder/('frame-%04d.png'%f));bpy.ops.render.render(write_still=True)
    s.frame_set(frames[len(frames)//2]);s.render.filepath=str(folder/'poster.png');bpy.ops.render.render(write_still=True)
print('rendered',angles,len(frames),'frames')

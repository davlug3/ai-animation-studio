"""Render high-contrast, matched orthographic motion-review views."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene;out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(parents=True,exist_ok=True)
hero=bpy.data.objects['hero'];cam=s.camera
# Use actual authored shader colors, not viewport diffuse (often white).
palette={'shirt':(.09,.32,.55),'pants':(.20,.29,.40),'skin':(.65,.38,.23),'shoe':(.055,.08,.12)}
for m in bpy.data.materials:
    bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m.use_nodes else None
    color=tuple(bs.inputs['Base Color'].default_value[:3]) if bs else tuple(m.diffuse_color[:3])
    color=palette.get(m.name,color)
    if m.name in ('floor','stage','ground'):color=(.12,.16,.21)
    print('MATERIAL',m.name,color)
    m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
    g=n.new('ShaderNodeNewGeometry');v=n.new('ShaderNodeVectorMath');v.operation='DOT_PRODUCT';v.inputs[1].default_value=(.35,-.65,.67)
    l.new(g.outputs['Normal'],v.inputs[0]);r=n.new('ShaderNodeMapRange')
    r.inputs['From Min'].default_value=-1;r.inputs['From Max'].default_value=1;r.inputs['To Min'].default_value=.35;r.inputs['To Max'].default_value=1.05
    l.new(v.outputs['Value'],r.inputs['Value'])
    e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(*color,1);l.new(r.outputs[0],e.inputs['Strength'])
    o=n.new('ShaderNodeOutputMaterial');l.new(e.outputs[0],o.inputs['Surface'])
# Dark slate stage, independent of source material name.
floor=bpy.data.objects.get('stage.surface.mesh')
if floor:
    for m in floor.data.materials:
        e=next(n for n in m.node_tree.nodes if n.type=='EMISSION');e.inputs['Color'].default_value=(.075,.105,.15,1)
s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=False;s.cycles.max_bounces=0
s.view_settings.view_transform='Standard';s.view_settings.exposure=0
s.render.resolution_x=800;s.render.resolution_y=800;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';cam.data.type='ORTHO';cam.data.ortho_scale=2.15
cam.animation_data_clear()
for name,offset in [('side',(5,0,.15)),('front',(0,-5,.15)),('quarter',(3,-5,.65))]:
    for f in range(s.frame_start,s.frame_end+1):
        s.frame_set(f);bpy.context.view_layer.update()
        c=hero.matrix_world.translation.copy();c.z=.92
        cam.location=c+Vector(offset);cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
        for prop in ('location','rotation_euler'):cam.keyframe_insert(data_path=prop,frame=f)
    folder=out/name;folder.mkdir(exist_ok=True)
    s.render.filepath=str(folder/'frame-')
    s.frame_set(13);s.render.filepath=str(folder/'poster.png');bpy.ops.render.render(write_still=True)
    s.render.filepath=str(folder/'frame-');s.frame_set(1)
    bpy.ops.render.render(animation=True)
    cam.animation_data_clear()

import bpy,sys
from pathlib import Path
s=bpy.context.scene
out=Path(sys.argv[sys.argv.index("--")+1]).resolve()
s.cycles.samples=8
s.cycles.use_denoising=False
s.cycles.max_bounces=0
s.view_settings.view_transform='Standard'
s.view_settings.exposure=0
# Unlit normal-based shading: deterministic, no Monte Carlo lighting noise.
for m in bpy.data.materials:
    color=tuple(m.diffuse_color[:3])
    m.use_nodes=True
    n=m.node_tree.nodes;n.clear();l=m.node_tree.links
    g=n.new('ShaderNodeNewGeometry')
    v=n.new('ShaderNodeVectorMath');v.operation='DOT_PRODUCT';v.inputs[1].default_value=(.35,-.7,.62)
    l.new(g.outputs['Normal'],v.inputs[0])
    r=n.new('ShaderNodeMapRange');r.inputs['From Min'].default_value=-1;r.inputs['From Max'].default_value=1;r.inputs['To Min'].default_value=.4;r.inputs['To Max'].default_value=1
    l.new(v.outputs['Value'],r.inputs['Value'])
    e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(*color,1);l.new(r.outputs[0],e.inputs['Strength'])
    o=n.new('ShaderNodeOutputMaterial');l.new(e.outputs[0],o.inputs['Surface'])
s.render.filepath=str(out/'frame-')
s.render.resolution_x=480;s.render.resolution_y=270
s.frame_set(12);s.render.filepath=str(out/'test.png');bpy.ops.render.render(write_still=True)
s.render.filepath=str(out/'frame-')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
bpy.ops.render.render(animation=True)

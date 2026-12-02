"""Export evaluated mesh animation for a dependency-free browser viewport."""
import bpy,sys,json,array
from pathlib import Path
s=bpy.context.scene
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
objects=[o for o in s.objects if o.type=='MESH' and o.name.startswith('hero.') and not o.hide_render]
frames=list(range(s.frame_start,s.frame_end+1))
def evaluated(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return e,e.to_mesh()
s.frame_set(frames[0]);bpy.context.view_layer.update()
parts=[];triangles=array.array('I');offset=0
for o in objects:
    e,m=evaluated(o)
    try:
        m.calc_loop_triangles();start=len(triangles)
        for t in m.loop_triangles:triangles.extend(offset+i for i in t.vertices)
        mat=o.active_material
        bs=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if mat and mat.use_nodes else None
        color=list(bs.inputs['Base Color'].default_value[:3]) if bs else [.4,.5,.6]
        parts.append(dict(name=o.name,count=len(m.vertices),first=start,length=len(triangles)-start,color=color))
        offset+=len(m.vertices)
    finally:e.to_mesh_clear()
with (out/'positions.bin').open('wb') as f:
    for frame in frames:
        s.frame_set(frame);bpy.context.view_layer.update();positions=array.array('f')
        for o,part in zip(objects,parts):
            e,m=evaluated(o)
            try:
                if len(m.vertices)!=part['count']:raise RuntimeError('Changing topology not supported')
                for v in m.vertices:positions.extend(e.matrix_world@v.co)
            finally:e.to_mesh_clear()
        positions.tofile(f)
with (out/'indices.bin').open('wb') as f:triangles.tofile(f)
(out/'mesh.json').write_text(json.dumps(dict(parts=parts,vertices=offset,frames=frames,fps=s.render.fps/s.render.fps_base)))
print('Viewport exported',offset,'vertices',len(frames),'frames')

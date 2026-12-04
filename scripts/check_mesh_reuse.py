"""Compare saved baseline and reuse scene renders and object geometry."""
import bpy
import sys
from pathlib import Path
import json
import hashlib
root=Path(__file__).resolve().parents[1]/"output/geometry-performance"
def snapshot(label):
    bpy.ops.wm.open_mainfile(filepath=str(root/(label+".blend")))
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    objects={}
    for obj in scene.objects:
        if obj.type!="MESH": continue
        ev=obj.evaluated_get(deps)
        mesh=ev.to_mesh()
        objects[obj.name]=[
            [round(x,6) for row in obj.matrix_world for x in row],
            [m.name for m in mesh.materials],
            hashlib.sha256(repr([(tuple(round(x,6) for x in v.co)) for v in mesh.vertices]).encode()).hexdigest(),
            hashlib.sha256(repr(sorted(min(f[i:]+f[:i] for i in range(len(f))) for f in (tuple(p.vertices) for p in mesh.polygons))).encode()).hexdigest()
        ]
        ev.to_mesh_clear()
    scene.cycles.device="CPU"
    scene.cycles.samples=16
    scene.render.resolution_percentage=50
    scene.render.filepath=str(root/(label+".png"))
    bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(scene.render.filepath,check_existing=False)
    pixels=list(image.pixels)
    bpy.data.images.remove(image)
    return objects,pixels
a,ap=snapshot("baseline")
b,bp=snapshot("reuse")
assert a==b, sorted(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k))[:20]
assert len(ap)==len(bp)
delta=[abs(x-y) for x,y in zip(ap,bp)]
result={"channels_above_0_1":sum(x>.1 for x in delta),"fraction_above_0_1":sum(x>.1 for x in delta)/len(delta),"objects":len(a),"geometry_equal":a==b,"max_pixel_delta":max(delta),"mean_pixel_delta":sum(delta)/len(delta),"identical_pixels":all(x==0 for x in delta)}
(root/"equivalence.json").write_text(json.dumps(result,indent=2))
print(result,flush=True)
assert result["mean_pixel_delta"]<0.002 and result["fraction_above_0_1"]<0.001

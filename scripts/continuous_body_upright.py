"""Prototype continuous garment surface, preserving the existing rig and shoe geometry."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene;arm=bpy.data.objects['hero.rig'];root=bpy.data.objects['hero']
out=Path(sys.argv[sys.argv.index('--')+1]).resolve();out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio.parameter_spec import load_parameters
args=sys.argv[sys.argv.index('--')+1:]
params=load_parameters(Path(__file__).resolve().parents[1]/'studio/parameters/walking.json',args[1] if len(args)>1 else None)
(out/'parameters.json').write_text(json.dumps(params,indent=2))

names=['hero.torso','hero.arm_l','hero.arm_r','hero.leg_l','hero.leg_r']
original=[bpy.data.objects[n] for n in names]
# Rest-space copies only: do not bake animated mesh positions.
bpy.ops.object.select_all(action='DESELECT')
copies=[]
for o in original:
    c=bpy.data.objects.new(o.name+'.rest_copy',o.data.copy());s.collection.objects.link(c);c.select_set(True);copies.append(c)
bpy.context.view_layer.objects.active=copies[0];bpy.ops.object.join()
body=bpy.context.object;body.name='hero.continuous_garment'
# Bridge the hip and shoulder seams with overlapping rest-space volumes.
def bridge(center,scale):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=center)
    o=bpy.context.object;o.scale=scale;bpy.ops.object.transform_apply(location=True,rotation=False,scale=True)
    return o
bridges=[bridge((0,0,.94),(.215,.13,.14))]
for sign in (-1,1):
    bridges.append(bridge((sign*.235,0,1.345),tuple(params[k]/1000 for k in ("shoulder_width","shoulder_depth","shoulder_height"))))
bpy.ops.object.select_all(action='DESELECT')
for o in [body]+bridges:o.select_set(True)
bpy.context.view_layer.objects.active=body;bpy.ops.object.join()
body.data.remesh_voxel_size=.012
bpy.ops.object.voxel_remesh()
# Apply localized rest-surface shaping after union: unlike an interior
# bridge, this modifies the actual exposed shoulder surface.
for v in body.data.vertices:
    x,y,z=v.co
    sign=-1 if x<0 else 1
    center=Vector((sign*.235,0,1.345))
    d=v.co-center
    influence=math.exp(-((d.x/.14)**2+(d.y/.18)**2+(d.z/.14)**2)*1.5)
    ratios=[params[k]/ref for k,ref in (("shoulder_width",75),("shoulder_depth",68),("shoulder_height",75))]
    for i in range(3):
        v.co[i]+=d[i]*(ratios[i]-1)*influence
body.data.update()
# Round the shoulder cap locally: the joined arm tops otherwise form a ridge
# above the torso seam. The region is a vertex group so the rest is untouched.
if int(params["shoulder_smoothing"]):
    region=body.vertex_groups.new(name='shoulder_region')
    centers=(Vector((-.235,0,1.345)),Vector((.235,0,1.345)))
    for v in body.data.vertices:
        if any(((v.co-c).x/.16)**2+((v.co-c).y/.20)**2+((v.co-c).z/.16)**2<1.5 for c in centers):
            region.add([v.index],1.,'REPLACE')
    mod=body.modifiers.new('Shoulder cap smoothing','SMOOTH')
    mod.vertex_group=region.name;mod.factor=1.;mod.iterations=int(params["shoulder_smoothing"])
    bpy.ops.object.modifier_apply(modifier=mod.name)
# Smooth voxel discretization before transferring original weights.
mod=body.modifiers.new('Rest surface smoothing','SMOOTH');mod.factor=.65;mod.iterations=4
bpy.ops.object.modifier_apply(modifier=mod.name)
# Transfer normalized weights by distance to the nearest original surface vertices.
from mathutils.kdtree import KDTree
points=[]
for o in original:
    for v in o.data.vertices:
        weights={o.vertex_groups[g.group].name:g.weight for g in v.groups}
        points.append((v.co.copy(),weights))
tree=KDTree(len(points))
for i,(p,w) in enumerate(points):tree.insert(p,i)
tree.balance()
body.vertex_groups.clear()
groups={b.name:body.vertex_groups.new(name=b.name) for b in arm.data.bones}
body.data.materials.clear()
for name in ('cloth','pants'):body.data.materials.append(bpy.data.materials[name])
weight_rows=[]
for v in body.data.vertices:
    weights={}
    for _,i,d in tree.find_n(v.co,6):
        factor=1/max(.008,d)**2
        for bone,w in points[i][1].items():weights[bone]=weights.get(bone,0)+factor*w
    total=sum(weights.values())
    weight_rows.append({bone:w/total for bone,w in weights.items()})
# Diffuse weights over the actual connected surface, not across spatially
# adjacent but topologically separate limbs.
neighbors=[[] for v in body.data.vertices]
for e in body.data.edges:
    a,b=e.vertices;neighbors[a].append(b);neighbors[b].append(a)
for iteration in range(int(params["weight_smoothing"])):
    next_rows=[]
    for i,row in enumerate(weight_rows):
        w={k:v*.4 for k,v in row.items()}
        for j in neighbors[i]:
            for k,v in weight_rows[j].items():w[k]=w.get(k,0)+.6*v/len(neighbors[i])
        next_rows.append(w)
    weight_rows=next_rows
for i,row in enumerate(weight_rows):
    kept=sorted(row.items(),key=lambda kv:kv[1],reverse=True)[:4]
    total=sum(v for _,v in kept)
    for bone,w in kept:groups[bone].add([i],w/total,'REPLACE')
for p in body.data.polygons:
    p.use_smooth=True;p.material_index=int(p.center.z<.98)
body.parent=root
mod=body.modifiers.new('Skeleton deformation','ARMATURE');mod.object=arm;mod.use_deform_preserve_volume=True
# Keep original garments in scene for reversibility, but hide from render.
for o in original:o.hide_render=True;o.hide_set(True)
# Topological audit and weight normalization.
edges={}
for p in body.data.polygons:
    for e in p.edge_keys:edges[e]=edges.get(e,0)+1
adj=[[] for _ in body.data.vertices]
for a,b in edges:adj[a].append(b);adj[b].append(a)
seen=set();components=[]
for i in range(len(adj)):
    if i in seen:continue
    stack=[i];seen.add(i);n=0
    while stack:
        j=stack.pop();n+=1
        for k in adj[j]:
            if k not in seen:seen.add(k);stack.append(k)
    components.append(n)
report=dict(weight_smoothing_iterations=int(params["weight_smoothing"]),vertices=len(body.data.vertices),faces=len(body.data.polygons),components=components,nonmanifold_edges=sum(n!=2 for n in edges.values()),max_weight_error=max(abs(sum(g.weight for g in v.groups)-1) for v in body.data.vertices))
print(report);(out/'mesh-audit.json').write_text(json.dumps(report,indent=2))
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out/'body.blend'))

if len(components)!=1 or report['nonmanifold_edges'] or report['max_weight_error']>1e-5:
    raise RuntimeError('Mesh topology or weight acceptance gate failed')

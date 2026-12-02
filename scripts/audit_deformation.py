"""Compare rest mesh edge lengths and evaluated animation; audit unchanged contacts."""
import bpy,sys,json,math
from pathlib import Path
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;body=bpy.data.objects['hero.continuous_garment'];arm=bpy.data.objects['hero.rig']
out=Path(sys.argv[sys.argv.index('--')+1])
rest=[v.co.copy() for v in body.data.vertices]
edges=[tuple(e.vertices) for e in body.data.edges]
length=[(rest[a]-rest[b]).length for a,b in edges]
faces=[tuple(p.vertices) for p in body.data.polygons]
face_sets=[set(f) for f in faces]
rows=[];peak=0.;minratio=1.;penetration=0.;contact_error=0.
# Self-overlap broad phase: BVH triangle intersections, excluding shared vertices.
for f in range(s.frame_start,s.frame_end+1):
    s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    e=body.evaluated_get(dg);m=e.to_mesh()
    try:v=[x.co.copy() for x in m.vertices]
    finally:e.to_mesh_clear()
    ratios=sorted((v[a]-v[b]).length/l for (a,b),l in zip(edges,length) if l>1e-7)
    peak=max(peak,ratios[-1]);minratio=min(minratio,ratios[0])
    tree=BVHTree.FromPolygons(v,faces,all_triangles=False,epsilon=0)
    overlaps=sum(1 for a,b in tree.overlap(tree) if a<b and not face_sets[a].intersection(face_sets[b]))
    shoes=[]
    for side in ('l','r'):
        for name in ('shoe_','toe_mesh_'):
            o=bpy.data.objects['hero.'+name+side].evaluated_get(dg);me=o.to_mesh()
            try:shoes.extend((o.matrix_world@vv.co).z for vv in me.vertices)
            finally:o.to_mesh_clear()
    penetration=max(penetration,-min(shoes))
    rows.append(dict(frame=f,p01=ratios[int(len(ratios)*.01)],p99=ratios[int(len(ratios)*.99)],max_edge_ratio=ratios[-1],min_edge_ratio=ratios[0],nonadjacent_overlap_pairs=overlaps))
report=dict(frames=len(rows),max_edge_ratio=peak,min_edge_ratio=minratio,worst_p99=max(r['p99'] for r in rows),worst_p01=min(r['p01'] for r in rows),max_overlap_pairs=max(r['nonadjacent_overlap_pairs'] for r in rows),max_shoe_penetration_mm=penetration*1000,records=rows)
out.write_text(json.dumps(report,indent=2)+'\n');print({k:v for k,v in report.items() if k!='records'})

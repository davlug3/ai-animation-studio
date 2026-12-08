"""Trusted Blender entry point for converting local static models and previewing geometry."""
import bpy
import json
import math
import sys
from pathlib import Path
from mathutils import Vector

mode,source,dest=sys.argv[sys.argv.index("--")+1:]
source=Path(source);dest=Path(dest)
if mode=="convert":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ext=source.suffix.lower()
    if ext==".obj":
        if hasattr(bpy.ops.wm,"obj_import"):bpy.ops.wm.obj_import(filepath=str(source))
        else:bpy.ops.import_scene.obj(filepath=str(source))
    elif ext in (".glb",".gltf"):bpy.ops.import_scene.gltf(filepath=str(source))
    elif ext==".fbx":bpy.ops.import_scene.fbx(filepath=str(source))
    elif ext==".stl":
        if hasattr(bpy.ops.wm,"stl_import"):bpy.ops.wm.stl_import(filepath=str(source))
        else:bpy.ops.import_mesh.stl(filepath=str(source))
    else:raise ValueError("Unsupported model format")
    bpy.context.view_layer.update()
    meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    print("Imported meshes:",[(o.name,len(o.data.vertices),len(o.data.polygons)) for o in meshes],flush=True)
    if not any(o.data.polygons for o in meshes):raise ValueError("Imported source has no polygon geometry")
    if not meshes:raise ValueError("No mesh geometry")
    # Static geometry only: bake evaluated transforms/modifiers, no rig preservation.
    deps=bpy.context.evaluated_depsgraph_get()
    collection=bpy.data.collections.new("ImportedAsset")
    bpy.context.scene.collection.children.link(collection)
    for obj in meshes:
        evaluated=obj.evaluated_get(deps)
        matrix=evaluated.matrix_world.copy()
        mesh=bpy.data.meshes.new_from_object(evaluated,depsgraph=deps)
        if not mesh.polygons:continue
        clone=bpy.data.objects.new(obj.name+"_static",mesh)
        collection.objects.link(clone)
        clone.matrix_world=matrix
    # Verify the actual output collection, not just the importer return.
    if not any(o.type=="MESH" and len(o.data.polygons)>0 for o in collection.objects):
        raise ValueError("Converted collection has no polygon geometry")
    keep={o.name for o in collection.objects}
    for obj in list(bpy.context.scene.objects):
        if obj.name not in keep:bpy.data.objects.remove(obj,do_unlink=True)
    bpy.context.view_layer.update()
    print("Converted collection:",[(o.name,len(o.data.polygons)) for o in collection.objects if o.type=="MESH"],flush=True)
    bpy.ops.file.pack_all()
    # Fail closed on missing or unpacked external image resources.
    for image in bpy.data.images:
        if image.source=="FILE" and not image.packed_file:
            raise ValueError("External texture could not be packed")
    bpy.ops.wm.save_as_mainfile(filepath=str(dest))
elif mode=="preview":
    # Called with a trusted native-built scene or converted blend already loaded.
    scene=bpy.context.scene
    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()
    # Realize isolated preview collection instances into ordinary scene meshes.
    # This avoids relying on viewport depsgraph visibility of unlinked collections.
    # The source scene is never saved after this operation.
    from mathutils import Matrix
    for root in list(scene.objects):
        if root.instance_type!="COLLECTION" or not root.instance_collection:continue
        coll=root.instance_collection
        print("Preview collection:",coll.name,[(o.name,o.type) for o in coll.all_objects],flush=True)
        offset=Matrix.Translation(-coll.instance_offset)
        for ob in coll.all_objects:
            if ob.type!="MESH" or ob.hide_render:continue
            clone=ob.copy()
            clone.data=ob.data.copy()
            clone.parent=None
            scene.collection.objects.link(clone)
            clone.matrix_world=root.matrix_world @ offset @ ob.matrix_world
            clone.hide_viewport=False;clone.hide_render=False
            clone.hide_set(False)
        root.instance_type="NONE"
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    print("Preview scene:",[(o.name,o.type,len(o.data.polygons) if o.type=="MESH" else 0) for o in scene.objects],flush=True)
    parts=[];budget=12000;omitted=0;points=[]
    # Collection instances are evaluated geometry too; scene.objects only
    # contains the instancing Empty, not its underlying meshes.
    for item in deps.object_instances:
        evaluated=item.object
        if evaluated.type!="MESH" or evaluated.hide_render:continue
        matrix=item.matrix_world.copy()
        mesh=evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            total=len(mesh.loop_triangles)
            if not total:continue
            if total>budget:omitted+=total;continue
            triangles=[[list(matrix@mesh.vertices[i].co) for i in tri.vertices] for tri in mesh.loop_triangles]
            parts.append({"name":evaluated.name,"triangles":triangles})
            budget-=total
            points.extend(Vector(v) for tri in triangles for v in tri)
        finally:evaluated.to_mesh_clear()
    if not points:raise ValueError("No geometry within preview budget")
    (dest/"workspace-mesh.json").write_text(json.dumps({"frame":scene.frame_start,"parts":parts,"omitted_triangles":omitted},allow_nan=False,separators=(",",":")))
    # Thumbnail from actual geometry, neutral lighting and fitted orthographic camera.
    lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center=(lo+hi)/2;span=max((hi-lo).length,.001)
    for obj in list(scene.objects):
        if obj.type in ("CAMERA","LIGHT"):bpy.data.objects.remove(obj,do_unlink=True)
    camera=bpy.data.objects.new("PreviewCamera",bpy.data.cameras.new("PreviewCamera"))
    scene.collection.objects.link(camera);scene.camera=camera
    camera.location=center+Vector((1,-1,.8)).normalized()*span*3
    camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type="ORTHO";camera.data.ortho_scale=span*1.2;camera.data.clip_end=max(1000,span*10)
    for position,power,size in [((1,-1,2),1000,2),((-1,1,1),500,3)]:
        light=bpy.data.lights.new("PreviewLight","AREA");light.energy=power*span*span;light.shape="DISK";light.size=size*span
        ob=bpy.data.objects.new("PreviewLight",light);scene.collection.objects.link(ob)
        ob.location=center+Vector(position)*span
        ob.rotation_euler=(center-ob.location).to_track_quat("-Z","Y").to_euler()
    scene.world=bpy.data.worlds.new("PreviewWorld");scene.world.use_nodes=True
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value=.4
    scene.render.engine="CYCLES";scene.cycles.samples=8;scene.cycles.device="CPU"
    scene.render.resolution_x=scene.render.resolution_y=256;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.filepath=str(dest/"thumbnail.png")
    bpy.ops.render.render(write_still=True)
else:raise ValueError("Unsupported mode")

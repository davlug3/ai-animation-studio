"""Build editable Blender scenes from validated asset and shot specifications."""
import math
import json
import os
import bpy
import rigging
from mathutils import Vector

def transform(obj, spec):
    if "location" in spec:
        obj.location=spec["location"]
    if "rotation_deg" in spec:
        obj.rotation_euler=[math.radians(v) for v in spec["rotation_deg"]]
    if "scale" in spec:
        obj.scale=spec["scale"]

def aim(obj, target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def build(d, catalog, shot, path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system="METRIC"
    scene.world=bpy.data.worlds.new("World")
    scene.world.use_nodes=True
    spec=next(s for s in d["scenes"] if s["id"]==shot["scene"])
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value=spec.get("world_strength",.3)
    from environment import configure_environment, add_annotations
    configure_environment(scene,spec)
    from materials import create_material
    materials={item["id"]:create_material(item) for item in catalog["materials"]}
    assets={a["id"]:a for a in catalog["assets"]}
    objects={}
    rigs={}
    mesh_cache={}
    reuse=os.environ.get("STUDIO_MESH_REUSE","1")!="0"
    for inst in spec["instances"]:
        aid=inst["id"]; a=assets[inst["asset"]]
        root=bpy.data.objects.new(aid,None); scene.collection.objects.link(root)
        root["asset_id"]=a["id"]; root["asset_license"]=a["license"]
        transform(root,inst["transform"]); objects[(aid,None)]=root
        if a["kind"]=="blend_collection":
            with bpy.data.libraries.load(a["_source_path"],link=False) as (src,dst):
                if a["collection"] not in src.collections:
                    raise ValueError("Missing collection "+a["collection"])
                dst.collections=[a["collection"]]
            root.instance_type="COLLECTION"; root.instance_collection=dst.collections[0]
            continue
        if "rig" in a:
            rigs[aid]=rigging.create(root,a["rig"],scene)
            for skin in a.get("skins",[]):
                rigging.create_skin(root,rigs[aid][0],skin,materials[skin["material"]],scene)
        meshes={}
        # Part origins are independent of mesh dimensions; parenting does not inherit mesh size.
        for p in a["parts"]:
            pivot=bpy.data.objects.new(aid+"."+p["id"],None); scene.collection.objects.link(pivot)
            objects[(aid,p["id"])]=pivot
            # Only immutable base geometry is shared. Rigged assets stay independent.
            key=json.dumps([p["primitive"],p.get(p["primitive"]),p["transform"].get("scale",[1,1,1]),p["material"]],sort_keys=True)
            eligible=reuse and "rig" not in a and not p.get("bevel",0) and not p.get("modifiers")
            if eligible and key in mesh_cache:
                mesh=bpy.data.objects.new(pivot.name+".mesh",mesh_cache[key])
                scene.collection.objects.link(mesh)
            else:
                if p["primitive"] in ("lathe","torus","curve","mesh"):
                    from geometry import create_geometry
                    mesh=create_geometry(p["primitive"],p[p["primitive"]],pivot.name+".mesh",scene.collection)
                    bpy.ops.object.select_all(action="DESELECT")
                    bpy.context.view_layer.objects.active=mesh
                    mesh.select_set(True)
                else:
                    primitive={"cube":bpy.ops.mesh.primitive_cube_add,"sphere":bpy.ops.mesh.primitive_uv_sphere_add,"cylinder":bpy.ops.mesh.primitive_cylinder_add}[p["primitive"]]
                    if p["primitive"]=="cube": primitive(size=1)
                    elif p["primitive"]=="sphere": primitive(radius=.5)
                    else: primitive(radius=.5,depth=1)
                    mesh=bpy.context.object; mesh.name=pivot.name+".mesh"
                # Scale is mesh dimensions in local units; parent pivots remain unit scale.
                mesh.scale=p["transform"].get("scale",[1,1,1])
                bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
                mesh.data.materials.append(materials[p["material"]])
                if eligible: mesh_cache[key]=mesh.data
            meshes[p["id"]]=mesh
            mesh.hide_render=not p.get("visible",True)
            if not p.get("visible",True): mesh.display_type="WIRE"
            mesh.parent=pivot
            if p.get("bevel",0):
                b=mesh.modifiers.new("Bevel","BEVEL"); b.width=p["bevel"]; b.segments=3
                if hasattr(mesh.data,"use_auto_smooth"): mesh.data.use_auto_smooth=True
                mesh.modifiers.new("Normals","WEIGHTED_NORMAL")
            if p["primitive"]!="cube":
                for poly in mesh.data.polygons: poly.use_smooth=True
        for p in a["parts"]:
            pivot=objects[(aid,p["id"])]
            pivot.parent=objects[(aid,p.get("parent"))]
            transform(pivot,{k:v for k,v in p["transform"].items() if k!="scale"})
            if "bone" in p:
                bpy.context.view_layer.update()
                rigging.bind(pivot,rigs[aid][0],p["bone"])
        from modifiers import configure_modifiers
        for p in a["parts"]:
            configure_modifiers(meshes[p["id"]],p.get("modifiers",[]),meshes)
    for aid,(arm,controls) in rigs.items():
        motions=[m for m in shot.get("motions",[]) if m["instance"]==aid]
        if not motions: continue
        inst=next(i for i in spec["instances"] if i["id"]==aid)
        clips={c["id"]:c for c in assets[inst["asset"]]["rig"]["clips"]}
        if len(motions)==1:
            m=motions[0]; rigging.apply_clip(arm,controls,clips[m["clip"]],m["start_frame"])
        else:
            rigging.apply_sequence(arm,controls,motions,clips,shot["frames"])
    for track in shot["animation"]:
        ob=objects[(track["instance"],track.get("part"))]
        for key in track["keys"]:
            transform(ob,key)
            for field,prop in (("location","location"),("rotation_deg","rotation_euler"),("scale","scale")):
                if field in key: ob.keyframe_insert(data_path=prop,frame=key["frame"])
    for light in spec["lights"]:
        data=bpy.data.lights.new(light["id"],"AREA")
        data.energy=light["power_w"]; data.shape="DISK"; data.size=light["size_m"]; data.color=light["color"]
        ob=bpy.data.objects.new(light["id"],data); scene.collection.objects.link(ob)
        ob.location=light["location"]; aim(ob,light["target"])
    cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera")); scene.collection.objects.link(cam); scene.camera=cam
    cam.data.lens=shot["camera"]["lens_mm"]
    for key in shot["camera"]["keys"]:
        cam.location=key["location"]; aim(cam,key["target"])
        for prop in ("location","rotation_euler"): cam.keyframe_insert(data_path=prop,frame=key["frame"])
    add_annotations(scene,shot,cam)
    scene.render.engine="CYCLES"
    profile=d.get("render",{})
    scene.cycles.samples=profile.get("samples",32)
    scene.cycles.use_denoising=profile.get("denoise",True) and getattr(bpy.app.build_options,"cycles_oidn",False)
    scene.render.resolution_x,scene.render.resolution_y=d["resolution"]
    scene.render.resolution_percentage=100
    scene.render.fps=d["fps"]; scene.frame_start=1; scene.frame_end=shot["frames"]
    scene.render.image_settings.file_format="PNG"; scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(path))

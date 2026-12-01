"""Build editable Blender scenes from validated asset and shot specifications."""
import math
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
    materials={}
    for item in catalog["materials"]:
        m=bpy.data.materials.new(item["id"]); m.use_nodes=True
        bs=m.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value=(*item["base_color"],1)
        bs.inputs["Metallic"].default_value=item["metallic"]
        bs.inputs["Roughness"].default_value=item["roughness"]
        materials[item["id"]]=m
    assets={a["id"]:a for a in catalog["assets"]}
    objects={}
    rigs={}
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
        # Part origins are independent of mesh dimensions; parenting does not inherit mesh size.
        for p in a["parts"]:
            pivot=bpy.data.objects.new(aid+"."+p["id"],None); scene.collection.objects.link(pivot)
            objects[(aid,p["id"])]=pivot
            primitive={"cube":bpy.ops.mesh.primitive_cube_add,"sphere":bpy.ops.mesh.primitive_uv_sphere_add,"cylinder":bpy.ops.mesh.primitive_cylinder_add}[p["primitive"]]
            if p["primitive"]=="cube": primitive(size=1)
            elif p["primitive"]=="sphere": primitive(radius=.5)
            else: primitive(radius=.5,depth=1)
            mesh=bpy.context.object; mesh.name=pivot.name+".mesh"
            mesh.parent=pivot
            # Scale is mesh dimensions in local units; parent pivots remain unit scale.
            mesh.scale=p["transform"].get("scale",[1,1,1])
            bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
            mesh.data.materials.append(materials[p["material"]])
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
    scene.render.engine="CYCLES"
    profile=d.get("render",{})
    scene.cycles.samples=profile.get("samples",32)
    scene.cycles.use_denoising=profile.get("denoise",True) and getattr(bpy.app.build_options,"cycles_oidn",False)
    scene.render.resolution_x,scene.render.resolution_y=d["resolution"]
    scene.render.resolution_percentage=100
    scene.render.fps=d["fps"]; scene.frame_start=1; scene.frame_end=shot["frames"]
    scene.render.image_settings.file_format="PNG"; scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(path))

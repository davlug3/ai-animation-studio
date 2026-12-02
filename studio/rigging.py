"""Blender armatures with rigid mesh binding, FK limits and position IK."""
import math
import bpy
from mathutils import Matrix

def radians(values):
    return [math.radians(v) for v in values]

def create(root, spec, scene):
    data=bpy.data.armatures.new(root.name+".skeleton")
    arm=bpy.data.objects.new(root.name+".rig",data)
    scene.collection.objects.link(arm); arm.parent=root
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for b in spec["bones"]:
        bone=data.edit_bones.new(b["id"]); bone.head=b["head"]; bone.tail=b["tail"]
        bone.use_inherit_rotation=b.get("inherit_rotation",True)
        if "roll_deg" in b: bone.roll=math.radians(b["roll_deg"])
    for b in spec["bones"]:
        if "parent" in b:
            bone=data.edit_bones[b["id"]]; bone.parent=data.edit_bones[b["parent"]]
            bone.use_connect=(bone.head-bone.parent.tail).length<1e-6
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in spec["bones"]:
        pb=arm.pose.bones[b["id"]]; pb.rotation_mode="XYZ"
        pb.ik_stretch=0
        if "limit_min_deg" in b:
            lo=radians(b["limit_min_deg"]); hi=radians(b["limit_max_deg"])
            c=pb.constraints.new("LIMIT_ROTATION"); c.owner_space="LOCAL"; c.use_transform_limit=True
            for axis,mn,mx in zip("xyz",lo,hi):
                setattr(c,"use_limit_"+axis,True); setattr(c,"min_"+axis,mn); setattr(c,"max_"+axis,mx)
                setattr(pb,"use_ik_limit_"+axis,True); setattr(pb,"ik_min_"+axis,mn); setattr(pb,"ik_max_"+axis,mx)
    controls={}
    for i in spec.get("ik",[]):
        target=bpy.data.objects.new(root.name+".ik."+i["id"],None)
        scene.collection.objects.link(target); target.parent=root; target.location=i["target"]
        target.empty_display_type="SPHERE"; target.empty_display_size=.08
        c=arm.pose.bones[i["bone"]].constraints.new("IK")
        c.target=target; c.chain_count=i["chain_length"]; c.use_stretch=False; c.iterations=100
        if "pole" in i:
            pole=bpy.data.objects.new(target.name+".pole",None); scene.collection.objects.link(pole)
            pole.parent=root; pole.location=i["pole"]; c.pole_target=pole
            c.pole_angle=math.radians(i.get("pole_angle_deg",0))
        controls[i["id"]]=target
    return arm,controls

def bind(pivot,arm,bone):
    # Keep the authored asset-space rest transform under the bone's rest matrix.
    rest=pivot.matrix_basis.copy()
    pivot.parent=arm; pivot.parent_type="BONE"; pivot.parent_bone=bone
    b=arm.data.bones[bone]
    pivot.matrix_parent_inverse=(b.matrix_local @ Matrix.Translation((0,b.length,0))).inverted()
    pivot.matrix_basis=rest

def apply_clip(arm,controls,clip,start):
    for track in clip["tracks"]:
        ob=arm.pose.bones[track["bone"]] if "bone" in track else controls[track["control"]]
        prop="rotation_euler" if "bone" in track else "location"
        for key in track["keys"]:
            val=radians(key["rotation_deg"]) if "bone" in track else key["location"]
            setattr(ob,prop,val); ob.keyframe_insert(data_path=prop,frame=start+key["frame"]-1)
    # Keys outside the clip hold endpoint poses by Blender's constant extrapolation.

def create_skin(root, arm, spec, material, scene):
    """Create a mesh in armature rest space with explicitly normalized weights."""
    data=bpy.data.meshes.new(root.name+"."+spec["id"]+".mesh")
    data.from_pydata(spec["vertices"],[],spec["faces"]); data.update()
    ob=bpy.data.objects.new(root.name+"."+spec["id"],data)
    scene.collection.objects.link(ob); ob.parent=root
    data.materials.append(material)
    groups={b.name:ob.vertex_groups.new(name=b.name) for b in arm.data.bones}
    for i,weights in enumerate(spec["weights"]):
        for w in weights:
            if w["weight"]>0: groups[w["bone"]].add([i],w["weight"],"REPLACE")
    modifier=ob.modifiers.new("Skeleton deformation","ARMATURE")
    modifier.object=arm; modifier.use_vertex_groups=True
    modifier.use_deform_preserve_volume=True
    for poly in data.polygons: poly.use_smooth=True
    return ob

def apply_sequence(arm,controls,motions,clips,frames):
    from motion import sequence,target
    used={target(t) for m in motions for t in clips[m["clip"]]["tracks"]}
    defaults={k:tuple(controls[k[1]].location) if k[0]=="control" else (0.,0.,0.) for k in used}
    for f,pose in sequence(motions,clips,defaults,frames):
        for (kind,name),value in pose.items():
            ob=arm.pose.bones[name] if kind=="bone" else controls[name]
            prop="rotation_euler" if kind=="bone" else "location"
            setattr(ob,prop,radians(value) if kind=="bone" else value)
            ob.keyframe_insert(data_path=prop,frame=f)

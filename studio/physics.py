"""Native Bullet rigid-body adapter; geometry and solver remain editable."""
import bpy
import math

def configure_rigid_bodies(scene,cfg,objects):
    scene.gravity=cfg.get("gravity",(0,0,-9.81))
    scene.use_gravity=True
    bpy.context.view_layer.update()
    bodies={}
    for body in cfg["bodies"]:
        pivot=objects[(body["instance"],body["part"])]
        mesh=next(o for o in pivot.children if o.type=="MESH")
        world=mesh.matrix_world.copy()
        mesh.parent=None
        mesh.matrix_world=world
        mesh.name=body["instance"]+".rigid"
        # Apply inherited world scale to a private mesh; leave orientation intact.
        mesh.data=mesh.data.copy()
        bpy.ops.object.select_all(action="DESELECT")
        mesh.select_set(True);bpy.context.view_layer.objects.active=mesh
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        bpy.ops.rigidbody.object_add(type=body["type"])
        rb=mesh.rigid_body
        rb.collision_shape=body.get("shape","BOX")
        rb.mass=body.get("mass_kg",1)
        rb.friction=body.get("friction",.5)
        rb.restitution=body.get("restitution",0)
        rb.use_margin=True;rb.collision_margin=body.get("margin_m",.001)
        rb.linear_damping=body.get("linear_damping",.04)
        rb.angular_damping=body.get("angular_damping",.1)
        rb.use_deactivation=False
        bodies[body["instance"]]=mesh
        mesh["physics_instance"]=body["instance"]
        mesh["asset_id"]=objects[(body["instance"],None)]["asset_id"]
    for joint in cfg.get("constraints",[]):
        configure_constraint(scene,joint,bodies)
    world=scene.rigidbody_world
    world.substeps_per_frame=cfg.get("substeps",10)
    world.solver_iterations=cfg.get("solver_iterations",20)
    world.point_cache.frame_start=scene.frame_start
    world.point_cache.frame_end=scene.frame_end
    scene.frame_set(scene.frame_start)

def configure_constraint(scene,cfg,bodies):
    obj=bpy.data.objects.new(cfg["id"]+".constraint",None)
    scene.collection.objects.link(obj)
    obj.location=cfg["location"]
    obj.rotation_euler=[math.radians(x) for x in cfg.get("rotation_deg",[0,0,0])]
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.rigidbody.constraint_add(type=cfg["type"])
    c=obj.rigid_body_constraint
    c.object1=bodies[cfg["body_a"]];c.object2=bodies[cfg["body_b"]]
    c.disable_collisions=cfg.get("disable_collisions",True)
    def limits(axis,values):
        setattr(c,"use_limit_"+axis,True)
        setattr(c,"limit_"+axis+"_lower",values[0]);setattr(c,"limit_"+axis+"_upper",values[1])
    if "hinge_limits_deg" in cfg:limits("ang_z",[math.radians(v) for v in cfg["hinge_limits_deg"]])
    if "slider_limits_m" in cfg:limits("lin_x",cfg["slider_limits_m"])
    if cfg["type"]=="GENERIC_SPRING":
        c.spring_type="SPRING2"
        for axis in "xyz":
            limits("ang_"+axis,[0,0])
            if axis not in cfg["spring_axes"]:limits("lin_"+axis,[0,0]);continue
            settings=cfg["spring_axes"][axis]
            setattr(c,"use_spring_"+axis,True)
            setattr(c,"spring_stiffness_"+axis,settings["stiffness"])
            setattr(c,"spring_damping_"+axis,settings["damping"])
            if "limits_m" in settings:limits("lin_"+axis,settings["limits_m"])

def configure_physics(scene,cfg,objects):
    scene.gravity=cfg.get("gravity",(0,0,-9.81))
    scene.use_gravity=True
    if cfg.get("bodies"):
        configure_rigid_bodies(scene,cfg,objects)
    for field in cfg.get("fields",[]):
        configure_field(field)
    for item in cfg.get("colliders",[]):
        mesh=next(o for o in objects[(item["instance"],item["part"])].children if o.type=="MESH")
        mesh.modifiers.new("Cloth collision","COLLISION")
        if "thickness_outer_m" in item:mesh.collision.thickness_outer=item["thickness_outer_m"]
        if "cloth_friction" in item:mesh.collision.cloth_friction=item["cloth_friction"]
        if "thickness_inner_m" in item:mesh.collision.thickness_inner=item["thickness_inner_m"]
        if "soft_body_damping" in item:mesh.collision.damping=item["soft_body_damping"]
    for item in cfg.get("cloth",[]):
        mesh=next(o for o in objects[(item["instance"],item["part"])].children if o.type=="MESH")
        mesh.data=mesh.data.copy()
        mod=mesh.modifiers.new("Native cloth","CLOTH")
        settings=mod.settings
        settings.mass=item.get("vertex_mass_kg",.02)
        settings.quality=item.get("quality",8)
        for key in ("tension_stiffness","compression_stiffness","shear_stiffness","bending_stiffness","air_damping","tension_damping","compression_damping","shear_damping","bending_damping"):
            if key in item:setattr(settings,key,item[key])
        pins=item.get("pin_vertices",[])
        if pins:
            group=mesh.vertex_groups.new(name="Physics pins")
            group.add(pins,1.0,"REPLACE")
            settings.vertex_group_mass=group.name
        collision=mod.collision_settings
        collision.use_collision=True
        collision.use_self_collision=item.get("self_collision",False)
        collision.distance_min=item.get("collision_distance_m",.008)
        collision.self_distance_min=item.get("collision_distance_m",.008)
        for key in ("friction","self_friction","collision_quality"):
            if key in item:setattr(collision,key,item[key])
        mod.point_cache.frame_start=scene.frame_start
        mod.point_cache.frame_end=scene.frame_end
        if item.get("surface_subdivision",0):
            sub=mesh.modifiers.new("Post-simulation fabric smoothing","SUBSURF")
            sub.levels=sub.render_levels=item["surface_subdivision"]
        if item.get("thickness_m",0):
            solid=mesh.modifiers.new("Fabric thickness","SOLIDIFY")
            solid.thickness=item["thickness_m"]
    if cfg.get("fluid"):
        from fluid import configure_fluid
        configure_fluid(scene,cfg["fluid"],objects)
    for item in cfg.get("soft_bodies",[]):
        configure_soft_body(scene,item,objects)
    scene.frame_set(scene.frame_start)

def configure_field(cfg):
    bpy.ops.object.effector_add(type=cfg["type"],location=cfg["location"],rotation=[math.radians(v) for v in cfg.get("rotation_deg",[0,0,0])])
    obj=bpy.context.object
    obj.name=cfg["id"]+".field"
    f=obj.field
    f.strength=cfg["strength"]
    for key in ("noise","seed","flow","falloff_power"):
        if key in cfg:setattr(f,key,cfg[key])
    if "max_distance_m" in cfg:
        f.use_max_distance=True
        f.distance_max=cfg["max_distance_m"]

def configure_soft_body(scene,cfg,objects):
    mesh=next(o for o in objects[(cfg["instance"],cfg["part"])].children if o.type=="MESH")
    mesh.data=mesh.data.copy()
    mod=mesh.modifiers.new("Native soft body","SOFT_BODY")
    settings=mod.settings
    settings.use_goal=False
    settings.use_edges=True
    settings.mass=cfg.get("vertex_mass_kg",.05)
    for key,prop in (("pull","pull"),("push","push"),("bend","bend"),("damping","damping"),("plasticity","plastic"),("friction","friction"),("stiff_quads","use_stiff_quads"),("shear","shear"),("edge_collision","use_edge_collision"),("face_collision","use_face_collision"),("self_collision","use_self_collision"),("error_threshold","error_threshold"),("step_min","step_min"),("step_max","step_max")):
        if key in cfg:setattr(settings,prop,cfg[key])
    mod.point_cache.frame_start=scene.frame_start
    mod.point_cache.frame_end=scene.frame_end
    if cfg.get("surface_subdivision",0):
        sub=mesh.modifiers.new("Soft body surface smoothing","SUBSURF")
        sub.levels=sub.render_levels=cfg["surface_subdivision"]

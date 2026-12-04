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

"""Native Bullet rigid-body adapter; geometry and solver remain editable."""
import bpy

def configure_rigid_bodies(scene,cfg,objects):
    scene.gravity=cfg.get("gravity",(0,0,-9.81))
    scene.use_gravity=True
    bpy.context.view_layer.update()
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
        mesh["physics_instance"]=body["instance"]
        mesh["asset_id"]=objects[(body["instance"],None)]["asset_id"]
    world=scene.rigidbody_world
    world.substeps_per_frame=cfg.get("substeps",10)
    world.solver_iterations=cfg.get("solver_iterations",20)
    world.point_cache.frame_start=scene.frame_start
    world.point_cache.frame_end=scene.frame_end
    scene.frame_set(scene.frame_start)

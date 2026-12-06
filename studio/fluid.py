"""Native Mantaflow adapter; isolated relative cache per saved shot."""
import bpy

def configure_fluid(scene,cfg,objects):
    if not bpy.app.build_options.fluid:
        raise RuntimeError("Blender build lacks Mantaflow")
    domain=cfg["domain"]
    def mesh(item):
        return next(o for o in objects[(item["instance"],item["part"])].children if o.type=="MESH")
    ob=mesh(domain)
    mod=ob.modifiers.new("Fluid domain","FLUID");mod.fluid_type="DOMAIN"
    d=mod.domain_settings;d.domain_type=domain["type"];d.resolution_max=domain.get("resolution",24)
    d.time_scale=domain.get("time_scale",1);d.cache_type="MODULAR"
    d.cache_directory="//fluid-cache";d.cache_frame_start=scene.frame_start;d.cache_frame_end=scene.frame_end
    d.cache_data_format="UNI"
    if domain["type"]=="LIQUID":d.use_mesh=True
    else:
        if not bpy.app.build_options.openvdb:raise RuntimeError("Gas rendering requires an OpenVDB-enabled Blender build")
        mat=bpy.data.materials.new("Native gas volume");mat.use_nodes=True
        nodes=mat.node_tree.nodes;nodes.clear()
        v=nodes.new("ShaderNodeVolumePrincipled");out=nodes.new("ShaderNodeOutputMaterial")
        v.inputs["Density"].default_value=2
        v.inputs["Density Attribute"].default_value="density"
        v.inputs["Blackbody Intensity"].default_value=1
        mat.node_tree.links.new(v.outputs["Volume"],out.inputs["Volume"])
        ob.data.materials.clear();ob.data.materials.append(mat)
    for flow in cfg["flows"]:
        o=mesh(flow);m=o.modifiers.new("Fluid source","FLUID");m.fluid_type="FLOW"
        f=m.flow_settings;f.flow_type=flow["type"];f.flow_behavior=flow["behavior"]
        if "density" in flow:f.density=flow["density"]
        if "fuel" in flow:f.fuel_amount=flow["fuel"]
        o.hide_render=True
    for item in cfg.get("effectors",[]):
        m=mesh(item).modifiers.new("Fluid obstacle","FLUID");m.fluid_type="EFFECTOR"

def bake(scene):
    for o in scene.objects:
        for m in o.modifiers:
            if m.type=="FLUID" and m.fluid_type=="DOMAIN":
                bpy.ops.object.select_all(action="DESELECT");o.select_set(True);bpy.context.view_layer.objects.active=o
                scene.frame_set(scene.frame_start)
                result=bpy.ops.fluid.bake_data()
                if "FINISHED" not in result:raise RuntimeError("Fluid data bake failed")
                if m.domain_settings.domain_type=="LIQUID":
                    result=bpy.ops.fluid.bake_mesh()
                    if "FINISHED" not in result:raise RuntimeError("Fluid mesh bake failed")
                scene.frame_set(scene.frame_start)

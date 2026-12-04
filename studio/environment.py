"""Native Blender environment and technical annotation adapters."""
import math
import bpy


def configure_environment(scene, spec):
    scene.view_settings.exposure=spec.get("exposure_ev",0)
    if "hdri" in spec:
        cfg=spec["hdri"];scene.render.film_transparent=not cfg.get("camera_visible",True);tree=scene.world.node_tree;nodes=tree.nodes
        tex=nodes.new("ShaderNodeTexEnvironment")
        tex.image=bpy.data.images.load(spec["_hdri_path"],check_existing=True);tex.image.pack()
        coord=nodes.new("ShaderNodeTexCoord");mapping=nodes.new("ShaderNodeMapping")
        mapping.inputs["Rotation"].default_value[2]=math.radians(cfg.get("rotation_deg",0))
        tree.links.new(coord.outputs["Normal"],mapping.inputs["Vector"])
        tree.links.new(mapping.outputs["Vector"],tex.inputs["Vector"])
        bg=nodes.get("Background");bg.inputs["Strength"].default_value=cfg.get("strength",1)
        tree.links.new(tex.outputs["Color"],bg.inputs["Color"])
    if "sky" in spec:
        cfg=spec["sky"]
        nodes=scene.world.node_tree.nodes
        sky=nodes.new("ShaderNodeTexSky")
        # Blender 5 renamed the Nishita model; use the native available equivalent.
        types={x.identifier for x in sky.bl_rna.properties["sky_type"].enum_items}
        sky.sky_type="NISHITA" if "NISHITA" in types else "SINGLE_SCATTERING" if "SINGLE_SCATTERING" in types else "MULTIPLE_SCATTERING"
        sky.sun_elevation=math.radians(cfg["elevation_deg"])
        sky.sun_rotation=math.radians(cfg["rotation_deg"])
        sky.sun_disc=True
        bg=nodes.get("Background")
        bg.inputs["Strength"].default_value=cfg.get("strength",.3)
        scene.world.node_tree.links.new(sky.outputs["Color"],bg.inputs["Color"])
    if "mist" in spec:
        cfg=spec["mist"]
        bpy.ops.mesh.primitive_cube_add(size=1,location=cfg["location"])
        obj=bpy.context.object;obj.name="Atmosphere";obj.scale=cfg["size"]
        mat=bpy.data.materials.new("Atmospheric scattering");mat.use_nodes=True
        nodes=mat.node_tree.nodes;nodes.clear()
        output=nodes.new("ShaderNodeOutputMaterial")
        volume=nodes.new("ShaderNodeVolumeScatter")
        volume.inputs["Density"].default_value=cfg["density"]
        volume.inputs["Anisotropy"].default_value=.25
        mat.node_tree.links.new(volume.outputs[0],output.inputs["Volume"])
        obj.data.materials.append(mat)


def add_annotations(scene, shot, camera):
    if not shot.get("annotations"):return
    mat=bpy.data.materials.new("Annotation ink");mat.use_nodes=True
    nodes=mat.node_tree.nodes;nodes.clear()
    out=nodes.new("ShaderNodeOutputMaterial")
    ink=nodes.new("ShaderNodeEmission");ink.inputs["Color"].default_value=(.035,.055,.075,1)
    mat.node_tree.links.new(ink.outputs[0],out.inputs["Surface"])
    for index,cfg in enumerate(shot["annotations"]):
        font=bpy.data.curves.new("Annotation",type="FONT")
        font.body=cfg["text"];font.size=cfg["size_m"];font.align_x="CENTER";font.align_y="CENTER"
        obj=bpy.data.objects.new("Annotation."+str(index),font);scene.collection.objects.link(obj)
        obj.location=cfg["location"];font.materials.append(mat)
        constraint=obj.constraints.new("COPY_ROTATION");constraint.target=camera

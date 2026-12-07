"""Machine-readable authoring contract for the supported v2 execution path."""
import json
from pathlib import Path

CAPABILITIES = {
    "physics.fluid":{"status":"supported","support_level":"experimental","native_verification":"unverified","limitations":["Native Mantaflow; independent shot caches; gas requires OpenVDB-enabled Blender; native bake+render verification pending on the current runtime; do not present as production-verified"]},
    "physics.soft_body":{"status":"supported","limitations":["Explicit surface mesh spring model; no volumetric FEM or guaranteed volume conservation"]},
    "physics.force_fields":{"status":"supported","limitations":["Native wind and turbulence; constant field settings; cloth interaction; not CFD"]},
    "physics.cloth":{"status":"supported","limitations":["Explicit mesh topology; static colliders; vertex-index pinning; independent shot simulation"]},
    "physics.constraints":{"status":"supported","values":["FIXED","POINT","HINGE","SLIDER","GENERIC_SPRING"],"limitations":["Local Z hinge, local X slider; linear springs only"]},
    "physics.rigid_body":{"status":"supported","limitations":["Single-part procedural meshes; independent shot simulations; no animated rigid bodies; passive mesh collision only"]},
    "geometry.primitives": {"status":"supported","values":["cube","sphere","cylinder","text"]},
    "geometry.text": {"status":"supported","limitations":["Blender text converted to mesh; font path must be available on render runtime; no rich text layout engine"]},
    "geometry.lathe": {"status":"supported","limitations":["Closed axis-to-axis profiles; parametric UVs"]},
    "geometry.torus": {"status":"supported","limitations":["Parametric UVs"]},
    "geometry.curve": {"status":"supported","limitations":["Capped circular polyline sweep with UVs; no collision checks"]},
    "geometry.mesh": {"status":"supported","limitations":["Triangle/quad surfaces; optional explicit corner UVs; no global self-intersection checks"]},
    "geometry.modifiers": {"status":"supported","values":["solidify","subdivision","boolean"],"limitations":["Boolean targets must be parts of the same asset; geometry validity of evaluated results not guaranteed"]},
    "geometry.hierarchy": {"status":"supported"},
    "assets.blend_collection": {"status":"supported","limitations":["Collection-level instancing; internal rig targets unavailable"]},
    "materials.principled": {"status":"supported","fields":["base_color","metallic","roughness"]},
    "lighting.area": {"status":"supported"},
    "lighting.world_strength": {"status":"supported"},
    "camera.perspective": {"status":"supported"},
    "animation.transforms": {"status":"supported"},
    "animation.rig_clips": {"status":"supported"},
    "render.cycles": {"status":"supported","devices":["CPU"],"limitations":["GPU devices (CUDA/OPTIX/HIP/METAL/ONEAPI) only after studio.probe enumerates them on the host; no silent fallback"]},
    "materials.procedural_surfaces": {"status":"supported","values":['wood', 'fabric', 'plaster', 'glass', 'stone', 'marble', 'concrete', 'brick', 'tile', 'leather', 'rubber', 'brushed_metal', 'paint', 'ceramic', 'water', 'skin', 'wax', 'plastic', 'emissive']},
    "materials.pbr_textures": {"status":"supported","maps":["base_color","roughness","metallic","normal","height"],"limitations":["UV maps required","Height uses bump, not geometric displacement"]},
    "environment.hdri":{"status":"supported","limitations":["Packed equirectangular environment image"]},
    "environment.sky": {"status":"supported","limitations":["Native procedural sky with sun disc"]},
    "environment.mist": {"status":"supported","limitations":["Bounded homogeneous scattering volume"]},
    "visualization.annotations": {"status":"supported","limitations":["Camera-facing world-space text; static position"]},
    "environment.terrain": {"status":"supported","limitations":["Explicit terrain mesh raycasting; static distance-based LOD"]},
    "environment.scatter": {"status":"supported","limitations":["Seeded placement, slope and rectangular exclusion filters; static LOD"]},
    "quality.frame_sampling": {"status":"supported","limitations":["Every integer frame; explicit object selection and AABB candidates"]},
    "physics.simulation": {"status":"planned"},
    "director.prompt_compiler": {"status":"planned"},
}
def describe():
    root=Path(__file__).with_name("schemas")
    return {"schema_version":2,"units":{"length":"metre","rotation":"degree","up_axis":"Z"},"capabilities":CAPABILITIES,"schemas":{n:json.loads((root/(n+".schema.json")).read_text()) for n in ("production","assets")}}

def require_capabilities(names):
    for name in names:
        if CAPABILITIES.get(name,{}).get("status")!="supported":
            raise ValueError("Unsupported capability: "+name)

if __name__=="__main__":
    print(json.dumps(describe(),indent=2))

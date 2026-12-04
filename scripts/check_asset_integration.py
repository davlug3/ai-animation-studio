"""Native assertions on the built integration fixture, not mocked Blender APIs."""
import bpy
from collections import Counter
scene=bpy.context.scene
rocks=[o for o in scene.objects if o.name.startswith("rocks_") and "asset_id" in o]
assert len(rocks)==25,len(rocks)
counts=Counter(o["asset_id"] for o in rocks)
assert counts["rock"] and counts["rock_lod"],counts
assert all(not(-2<=o.location.x<=2 and -2<=o.location.y<=2) and abs(o.location.z)<1e-5 for o in rocks)
assert scene.objects["imported"].instance_collection.name.startswith("FixtureRock")
mat=bpy.data.materials["mapped"]
maps={n.label:n.image for n in mat.node_tree.nodes if n.type=="TEX_IMAGE"}
assert set(maps)=={"base_color","roughness","metallic","normal","height"}
assert all(im.packed_file for im in maps.values())
assert all(im.colorspace_settings.name==("sRGB" if role=="base_color" else "Non-Color") for role,im in maps.items())
bs=mat.node_tree.nodes.get("Principled BSDF")
assert all(bs.inputs[n].is_linked for n in ("Base Color","Roughness","Metallic","Normal"))
print("Native integration passed:",dict(counts),"five packed maps with correct color spaces")

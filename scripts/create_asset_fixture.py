"""Generate an original redistributable native collection and five packed-map fixtures."""
import bpy
import sys
from pathlib import Path
root=Path(sys.argv[sys.argv.index("--")+1]).resolve()
root.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
collection=bpy.data.collections.new("FixtureRock")
bpy.context.scene.collection.children.link(collection)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.4)
rock=bpy.context.object;rock.name="Fixture rock";rock.scale=(1,.7,.45)
for c in list(rock.users_collection):c.objects.unlink(rock)
collection.objects.link(rock)
mat=bpy.data.materials.new("Fixture stone");mat.diffuse_color=(.18,.22,.27,1)
rock.data.materials.append(mat)
bpy.ops.wm.save_as_mainfile(filepath=str(root/"rock.blend"))
for role,c in {"base_color":(.32,.18,.08,1),"roughness":(.6,.6,.6,1),"metallic":(.1,.1,.1,1),"normal":(.5,.5,1,1),"height":(.5,.5,.5,1)}.items():
    img=bpy.data.images.new(role,8,8)
    img.pixels[:]=list(c)*64
    img.filepath_raw=str(root/(role+".png"));img.file_format="PNG";img.save()

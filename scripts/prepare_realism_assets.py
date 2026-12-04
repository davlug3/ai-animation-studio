"""Prepare compact origin-normalized collections from the downloaded CC0 models."""
import bpy,sys,random,math
from pathlib import Path
root=Path(sys.argv[sys.argv.index("--")+1]).resolve()
(root/"prepared").mkdir(exist_ok=True)
def save(name):
    for im in bpy.data.images:
        if im.source=="FILE" and not im.packed_file:
            source=Path(bpy.path.abspath(im.filepath))
            if not source.is_file():raise ValueError("Missing texture "+str(source))
            im.filepath=str(source);im.reload()
            if not im.size[0]:raise ValueError("Unreadable texture "+str(source))
            im.pack()
    bpy.ops.wm.save_as_mainfile(filepath=str(root/"prepared"/(name+".blend")))
for asset in ("rock_07","fern_02","grass_bermuda_01"):
    bpy.ops.wm.open_mainfile(filepath=str(root/"sources"/asset/(asset+".blend")))
    if asset=="rock_07":
        for o in bpy.data.objects:
            if o.type=="MESH":o.hide_render=False;o.hide_viewport=False
    elif asset=="fern_02":
        for o in list(bpy.data.objects):
            if o.type!="MESH":continue
            c=bpy.data.collections.new(o.name+"_single");bpy.context.scene.collection.children.link(c)
            c.objects.link(o);o.location=(0,0,0);o.hide_render=False;o.hide_viewport=False
    else:
        source=[o for o in bpy.data.objects if o.type=="MESH" and o.name.startswith("grass_bermuda_01_geometry_medium_")]
        rng=random.Random(123)
        c=bpy.data.collections.new("GrassPatch");bpy.context.scene.collection.children.link(c)
        for i in range(120):
            o=rng.choice(source).copy();o.data=o.data;c.objects.link(o);o.location=(rng.uniform(-.35,.35),rng.uniform(-.35,.35),0)
            o.rotation_euler[2]=rng.uniform(0,math.tau);o.hide_render=False;o.hide_viewport=False
    save(asset)

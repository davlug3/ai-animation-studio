"""Render synchronized front, side, and three-quarter gait diagnostics."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
out=Path(sys.argv[sys.argv.index("--")+1]);out.mkdir(parents=True,exist_ok=True)
cam=s.camera
s.render.resolution_x=320;s.render.resolution_y=320
s.render.resolution_percentage=100;s.cycles.samples=8
if cam.animation_data:cam.animation_data_clear()
cam.data.type="ORTHO";cam.data.ortho_scale=2.15
root=bpy.data.objects["hero"]
for f in (1,7,13,19,25):
    s.frame_set(f);bpy.context.view_layer.update()
    center=root.matrix_world.translation+Vector((0,0,.95))
    for name,offset in (("front",(0,-5,0)),("side",(5,0,0)),("quarter",(3,-5,.5))):
        cam.location=center+Vector(offset)
        cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
        s.render.filepath=str(out/f"{name}-{f:03}.png")
        bpy.ops.render.render(write_still=True)

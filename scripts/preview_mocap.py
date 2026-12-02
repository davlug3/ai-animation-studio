"""Render real CMU motion as a joint-driven mannequin, not a retargeted hero."""
import bpy,math,sys
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index("--")+1]).resolve()
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.fps=24
bpy.ops.import_anim.bvh(filepath=str(Path("assets/mocap/raw/07_01.bvh").resolve()),global_scale=.055,frame_start=0,use_fps_scale=True,axis_forward='-Z',axis_up='Y')
arm=bpy.context.object
print("SOURCE",arm.name,[(b.name,tuple(round(x,2) for x in b.head_local)) for b in arm.data.bones])
print("ACTION",arm.animation_data.action.frame_range[:])
s.frame_start=1;s.frame_end=63
def mat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;bs=m.node_tree.nodes["Principled BSDF"];bs.inputs["Base Color"].default_value=(*color,1);bs.inputs["Roughness"].default_value=.65;return m
body=mat("Blue",(.18,.42,.65));joint=mat("Joint",(.68,.74,.80));floor=mat("Floor",(.24,.27,.31))
links=[("Hips","Spine"),("Spine","Spine1"),("Spine1","Neck"),("Neck","Head")]
for side in ("Left","Right"):
    links += [("Hips",side+"UpLeg"),(side+"UpLeg",side+"Leg"),(side+"Leg",side+"Foot"),(side+"Foot",side+"ToeBase"),("Spine1",side+"Arm"),(side+"Arm",side+"ForeArm"),(side+"ForeArm",side+"Hand")]
def sphere(name,r,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=r)
    o=bpy.context.object;o.name=name;o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=True
    return o
nodes={n:sphere(n+"_marker",.105 if n=="Head" else .045,joint) for n in set(sum(([a,b] for a,b in links),[]))}
segments=[]
for a,b in links:
    bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=.06,depth=1)
    o=bpy.context.object;o.name=a+"_"+b;o.data.materials.append(body);segments.append((a,b,o))
def pos(n):return arm.matrix_world@arm.pose.bones[n].head
# Compute floor from source foot/toe heights over captured frames.
heights=[]
for f in range(1,64):
    s.frame_set(f);heights.extend(pos(n).z for n in ("LeftFoot","RightFoot","LeftToeBase","RightToeBase"))
ground=min(heights)-.045
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,ground));bpy.context.object.data.materials.append(floor)
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=3.1
for f in range(1,64):
    s.frame_set(f)
    for n,o in nodes.items():
        o.location=pos(n);o.keyframe_insert(data_path="location",frame=f)
    for a,b,o in segments:
        p,q=pos(a),pos(b);d=q-p;o.location=(p+q)/2;o.rotation_euler=d.to_track_quat("Z","Y").to_euler();o.scale.z=d.length
        for prop in ("location","rotation_euler","scale"):o.keyframe_insert(data_path=prop,frame=f)
    c=pos("Hips");c.z=ground+.95
    cam.location=c+Vector((3,-5,1.1));cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler()
    for prop in ("location","rotation_euler"):cam.keyframe_insert(data_path=prop,frame=f)
s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=False;s.world=bpy.data.worlds.new('Ambient');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[1].default_value=.25;s.display.shading.light='STUDIO';s.display.shading.color_type='MATERIAL';s.display.shading.show_shadows=True;s.display.shading.show_cavity=True
# Bright, camera-relative studio lights that follow the moving actor.
for name,offset,power,size in (("Key",(3,-4,5),400,4),("Fill",(-4,-2,3),250,4),("Rim",(0,3,4),300,3)):
    data=bpy.data.lights.new(name,"AREA");data.energy=power;data.shape="DISK";data.size=size
    light=bpy.data.objects.new(name,data);s.collection.objects.link(light)
    for f in range(1,64):
        s.frame_set(f);c=pos("Hips");light.location=c+Vector(offset);light.rotation_euler=(c-light.location).to_track_quat("-Z","Y").to_euler()
        for prop in ("location","rotation_euler"):light.keyframe_insert(data_path=prop,frame=f)
s.view_settings.view_transform="AgX"
s.render.resolution_x=320;s.render.resolution_y=180;s.render.resolution_percentage=100;s.render.image_settings.file_format="PNG"
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out/"scene.blend"))
s.render.filepath=str(out/"frame-");bpy.ops.render.render(animation=True)

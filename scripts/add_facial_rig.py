"""Add editable facial shape keys, blink and gaze without changing the body rig."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from studio.parameter_spec import load_parameters
from studio.facial import pulse,blink,gaze,falloff

args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve();out.mkdir(parents=True,exist_ok=True)
params=load_parameters(ROOT/'studio/parameters/facial.json',args[1] if len(args)>1 else None)
(out/'parameters.json').write_text(json.dumps(params,indent=2))
s=bpy.context.scene;frames=list(range(s.frame_start,s.frame_end+1))
head=bpy.data.objects['hero.head.mesh']
if head.data.shape_keys:raise RuntimeError('Facial rig already present')

def delta(name,x,y,z):
    front=falloff(y,-.10,.07)
    if name=='smile':
        w=front*falloff(x,0,.09)*falloff(z,-.07,.05)
        return (math.copysign(.010*w,x),0,.025*w)
    if name=='frown':
        w=front*falloff(x,0,.09)*falloff(z,-.07,.05)
        return (0,0,-.022*w)
    if name=='jaw':
        w=front*falloff(z,-.11,.06)*falloff(x,0,.10)
        return (0,.004*w,-.045*w)
    w=front*falloff(abs(x),.06,.045)*falloff(z,.08,.045)
    return (0,0,.028*w)

def surface_y(x,z):
    """Front surface of the ellipsoid head in head-mesh local coordinates."""
    r=max(0.,1-(x/.125)**2-(z/.155)**2)
    return -.115*math.sqrt(r)-.002

def ribbon(name,xs,zfunc,thickness,material):
    verts=[];faces=[]
    for x in xs:
        z=zfunc(x);y=surface_y(x,z)
        verts.extend(((x,y,z),(x,y,z+thickness)))
    for i in range(len(xs)-1):faces.append((2*i,2*i+2,2*i+3,2*i+1))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    o=bpy.data.objects.new(name,mesh);s.collection.objects.link(o)
    o.parent=head;o.location=(0,0,0);mesh.materials.append(bpy.data.materials[material])
    for p in mesh.polygons:p.use_smooth=False
    return o

def mouth_z(name,x):
    base=-.06-.004*math.cos(x/.045*math.pi/2)
    if name=='smile':return base+.014*(abs(x)/.045)**2
    if name=='frown':return base-.014*(abs(x)/.045)**2
    if name=='jaw':return base-.020*(1-(abs(x)/.045)**2)
    return base

xs=[-.045+.009*i for i in range(11)]
mouth=ribbon('hero.mouth',xs,lambda x:mouth_z('base',x),.004,'shoe')
mouth.shape_key_add(name='Basis')
for key in ('smile','frown','jaw'):
    kb=mouth.shape_key_add(name=key,from_mix=False)
    for v in mouth.data.vertices:
        kb.data[v.index].co.z=mouth_z(key,v.co.x)
brows={side:ribbon('hero.brow_'+side,[side_sign*(.028+.011*i) for i in range(7)],
                   lambda x:.055+.004*abs(x),.003,'shoe')
       for side,side_sign in (('l',-1),('r',1))}

head.shape_key_add(name='Basis')
names=('smile','frown','brow','jaw')
for name in names:
    kb=head.shape_key_add(name=name,from_mix=False)
    for v in head.data.vertices:
        kb.data[v.index].co=v.co+Vector(delta(name,*v.co))

sequence=(('smile','smile',.25,.18),('frown','frown',.82,.15),
          ('brow','brow',.60,.18),('jaw','jaw',.42,.12))
values={name:[] for name in names};blinks=[];gazes=[]
for f in frames:
    s.frame_set(f)
    for name,param,center,width in sequence:
        value=params[param]*pulse(f,center*len(frames),width*len(frames))
        kb=head.data.shape_keys.key_blocks[name]
        kb.value=value;kb.keyframe_insert(data_path='value',frame=f)
        if name in mouth.data.shape_keys.key_blocks:
            mk=mouth.data.shape_keys.key_blocks[name]
            mk.value=value;mk.keyframe_insert(data_path='value',frame=f)
        values[name].append(value)
    b=blink(f,params['blink_period'],params['blink_duration']);blinks.append(b)
    gx,gy=gaze(f,len(frames),params['gaze_range']);gazes.append((gx,gy))
    brow_value=params['brow']*pulse(f,.60*len(frames),.18*len(frames))
    for side in ('l','r'):
        brow=brows[side];brow.location.z=.022*brow_value
        brow.keyframe_insert(data_path='location',frame=f)
    for side in ('l','r'):
        eye=bpy.data.objects['hero.eye_'+side+'.mesh']
        eye.scale.z=1-.92*b;eye.keyframe_insert(data_path='scale',frame=f)
        empty=bpy.data.objects['hero.eye_'+side]
        empty.rotation_euler=(math.radians(gy),0,math.radians(gx))
        empty.keyframe_insert(data_path='rotation_euler',frame=f)

keys=head.data.shape_keys.key_blocks
deltas=[(keys[n].data[i].co-head.data.vertices[i].co).length for n in names for i in range(len(head.data.vertices))]
report=dict(frames=len(frames),shapes=list(keys.keys()),
            mouth_shapes=list(mouth.data.shape_keys.key_blocks.keys()),
            brow_travel_mm=round(.022*params['brow']*1000,3),
            max_shape_delta_mm=max(deltas)*1000,
            shape_values={n:[round(min(values[n]),4),round(max(values[n]),4)] for n in names},
            blink_min_scale=min(1-.92*b for b in blinks),
            max_gaze_deg=round(max(max(abs(x),abs(y)) for x,y in gazes),4),
            finite=all(math.isfinite(x) for x in deltas))
print(report);(out/'facial-audit.json').write_text(json.dumps(report,indent=2)+'\n')
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str((out/'body.blend').resolve()))
if not report['finite'] or report['blink_min_scale']>.2 or report['max_shape_delta_mm']>100:
    raise RuntimeError('Facial rig acceptance gate failed')

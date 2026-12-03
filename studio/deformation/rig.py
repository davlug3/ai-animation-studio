"""Blender deform-rig construction. Source controls and actions remain untouched."""
import bpy
from mathutils import Matrix,Vector
from .weights import normalize,redistribute,segment_weights,smoothstep

def build_deform_rig(control,segments=3):
    arm=bpy.data.objects.new(control.name+'.deform',control.data.copy())
    bpy.context.scene.collection.objects.link(arm)
    arm.parent=control.parent;arm.matrix_basis=control.matrix_basis.copy()
    bpy.ops.object.select_all(action='DESELECT');arm.select_set(True)
    bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
    bones=arm.data.edit_bones
    source_names=[b.name for b in bones]
    for side in ('l','r'):
        upper=bones['upper_arm_'+side];spine=bones['spine']
        for name,start in [('clavicle',Vector((0,0,upper.head.z+.025))),('scapula',Vector((upper.head.x*.48,.055,upper.head.z-.075)))]:
            b=bones.new(name+'_'+side);b.head=start;b.tail=upper.head;b.parent=spine
        for limb in ('upper_arm','forearm'):
            parent=bones[limb+'_'+side]
            for i in range(segments):
                b=bones.new(f'{limb}_twist_{side}_{i}')
                b.head=parent.head.lerp(parent.tail,i/segments)
                b.tail=parent.head.lerp(parent.tail,(i+1)/segments)
                b.parent=parent;b.roll=parent.roll
    bpy.ops.object.mode_set(mode='OBJECT')
    # Copy evaluated source transforms in armature space, avoiding extra
    # animation baking and preserving the approved control rig action.
    for name in source_names:
        pb=arm.pose.bones[name]
        c=pb.constraints.new('COPY_TRANSFORMS');c.target=control;c.subtarget=name
        c.target_space='POSE';c.owner_space='POSE'
    # Each twist helper inherits the full swing of its source. Counter-rotate
    # its local Y axis by a fraction of the source's isolated axial twist.
    # Blender transform-channel drivers expose swing/twist decomposition.
    for side in ('l','r'):
        for limb in ('upper_arm','forearm'):
            source=f'{limb}_{side}'
            for i in range(segments):
                pb=arm.pose.bones[f'{limb}_twist_{side}_{i}']
                pb.rotation_mode='XYZ'
                drv=pb.driver_add('rotation_euler',1).driver
                drv.type='SCRIPTED'
                var=drv.variables.new();var.name='twist';var.type='TRANSFORMS'
                target=var.targets[0];target.id=control;target.bone_target=source
                target.transform_type='ROT_Y';target.transform_space='LOCAL_SPACE'
                target.rotation_mode='SWING_TWIST_Y'
                fraction=(i+.5)/segments
                drv.expression=f'-twist*{1-fraction:.9f}'
    return arm

def rebind(mesh,control,deform,segments=3,shoulder_fraction=.25,twist_fraction=.5,method='dqs',smoothing=0,influence_limit=8):
    groups={g.name:g for g in mesh.vertex_groups}
    for b in deform.data.bones:
        if b.name not in groups:groups[b.name]=mesh.vertex_groups.new(name=b.name)
    for v in mesh.data.vertices:
        w={mesh.vertex_groups[g.group].name:g.weight for g in v.groups}
        for side in ('l','r'):
            upper='upper_arm_'+side
            b=control.data.bones[upper];d=b.tail_local-b.head_local
            t=(v.co-b.head_local).dot(d)/d.length_squared
            shoulder=shoulder_fraction*(1-smoothstep(max(0,t)/.35))
            w=redistribute(w,upper,{'clavicle_'+side:.6,'scapula_'+side:.4},shoulder)
            for limb in ('upper_arm','forearm'):
                name=limb+'_'+side;b=control.data.bones[name];d=b.tail_local-b.head_local
                t=(v.co-b.head_local).dot(d)/d.length_squared
                envelope=smoothstep(t/.22)*smoothstep((1-t)/.22)
                w=redistribute(w,name,{f'{limb}_twist_{side}_{i}':x for i,x in segment_weights(t,segments).items()},twist_fraction*envelope)
        w=normalize(w,influence_limit)
        for g in list(v.groups):mesh.vertex_groups[g.group].remove([v.index])
        for k,x in w.items():groups[k].add([v.index],x,'REPLACE')
    mod=next(m for m in mesh.modifiers if m.type=='ARMATURE');mod.object=deform
    mod.use_deform_preserve_volume=method=='dqs'
    if smoothing>0:
        m=mesh.modifiers.new('Post-skin corrective smoothing','CORRECTIVE_SMOOTH');m.factor=smoothing;m.iterations=4
    return mesh

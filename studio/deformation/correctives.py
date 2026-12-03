"""Pose-driven local volume correctives; native editable Blender shape keys."""
import math

def activation(angle, onset, full):
    if not 0<=onset<full:raise ValueError('Invalid activation interval')
    t=max(0.,min(1.,(abs(angle)-onset)/(full-onset)))
    return t*t*(3-2*t)

def envelope(distance,radius):
    if radius<=0:raise ValueError('Invalid radius')
    t=max(0.,1-distance/radius)
    return t*t*(3-2*t)

def add_correctives(mesh,control,settings):
    """Rest-space radial correction, driven by evaluated local joint bend.
    This is a parametric PSD prototype, not a sculpted anatomical corrective.
    """
    from mathutils import Vector
    if mesh.data.shape_keys is None:mesh.shape_key_add(name='Basis')
    basis=mesh.data.shape_keys.reference_key
    report=[]
    for side in ('l','r'):
        for joint,bone_name in [('shoulder','upper_arm'),('elbow','forearm')]:
            name=f'{bone_name}_{side}';bone=control.data.bones[name]
            center=bone.head_local
            axis=(bone.tail_local-center).normalized()
            radius=settings[f'{joint}_radius_mm']/1000
            strength=settings[f'{joint}_strength']
            onset=math.radians(settings[f'{joint}_onset_deg'])
            full=math.radians(settings[f'{joint}_full_deg'])
            if onset>=full:raise ValueError('Corrective onset must be below full angle')
            key=mesh.shape_key_add(name=f'PSD.{joint}.{side}',from_mix=False)
            key.relative_key=basis
            affected=0;peak=0.
            for i,v in enumerate(basis.data):
                delta=v.co-center
                w=envelope(delta.length,radius)
                radial=delta-axis*delta.dot(axis)
                displacement=radial*(w*strength)
                key.data[i].co=v.co+displacement
                if displacement.length>1e-7:affected+=1;peak=max(peak,displacement.length)
            driver=key.driver_add('value').driver;driver.type='SCRIPTED'
            variable=driver.variables.new();variable.name='bend';variable.type='TRANSFORMS'
            target=variable.targets[0];target.id=control;target.bone_target=name
            target.transform_type='ROT_X';target.transform_space='LOCAL_SPACE';target.rotation_mode='SWING_TWIST_Y'
            # Swing component around X; Y axial twist excluded. Smoothstep
            # via simple expression, no external driver namespace.
            t=f'min(1,max(0,(abs(bend)-{onset:.12f})/{full-onset:.12f}))'
            driver.expression=f'{t}*{t}*(3-2*{t})'
            report.append({'key':key.name,'vertices':affected,'peak_delta_mm':peak*1000})
    return report

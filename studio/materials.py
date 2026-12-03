"""Reusable metric-space procedural surface materials for Blender."""
import bpy

def create_material(spec):
    m=bpy.data.materials.new(spec['id']);m.use_nodes=True
    nodes=m.node_tree.nodes;links=m.node_tree.links
    bs=nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*spec['base_color'],1)
    bs.inputs['Metallic'].default_value=spec['metallic']
    bs.inputs['Roughness'].default_value=spec['roughness']
    surface=spec.get('surface')
    if surface:apply_surface(m,bs,spec,surface)
    apply_maps(m,bs,spec)
    return m

def apply_surface(m,bs,spec,surface):
    nodes=m.node_tree.nodes;links=m.node_tree.links
    kind=surface['kind']
    for field,socket,default in [('coat','Coat Weight',0),('coat_roughness','Coat Roughness',.15),('anisotropy','Anisotropic',0),('subsurface','Subsurface Weight',0),('subsurface_scale_m','Subsurface Scale',.003)]:
        bs.inputs[socket].default_value=surface.get(field,default)
    if kind=='emissive':
        bs.inputs['Emission Color'].default_value=(*spec['base_color'],1)
        bs.inputs['Emission Strength'].default_value=surface.get('emission_strength',3)
        return
    if kind in ('glass','water'):
        if kind=='water':
            bs.inputs['IOR'].default_value=surface.get('ior',1.333)
        else:bs.inputs['IOR'].default_value=surface.get('ior',1.45)
        bs.inputs['Transmission Weight'].default_value=surface.get('transmission',1)
        if kind=='glass':return
    if kind in ('skin','wax'):
        bs.inputs['Subsurface Weight'].default_value=surface.get('subsurface',.15 if kind=='skin' else .35)
    if kind in ('ceramic','paint','plastic'):
        bs.inputs['Coat Weight'].default_value=surface.get('coat',.35)
    if kind=='brushed_metal':
        bs.inputs['Anisotropic'].default_value=surface.get('anisotropy',.55)
    coord=nodes.new('ShaderNodeTexCoord')
    mapping=nodes.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY'
    mapping.inputs[1].default_value=surface.get('scale',[1,1,1])
    links.new(coord.outputs['Object'],mapping.inputs[0])
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1
    noise.inputs['Detail'].default_value=surface.get('detail',2)
    links.new(mapping.outputs['Vector'],noise.inputs['Vector'])
    source=noise.outputs['Fac']
    if kind in ('marble','wood'):
        wave=nodes.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction='Y'
        wave.inputs['Scale'].default_value=1;wave.inputs['Distortion'].default_value=surface.get('distortion',4 if kind=='marble' else 1.5)
        links.new(mapping.outputs['Vector'],wave.inputs['Vector'])
        source=wave.outputs['Fac']
    elif kind in ('brick','tile'):
        brick=nodes.new('ShaderNodeTexBrick');brick.inputs['Scale'].default_value=1
        brick.inputs['Mortar Size'].default_value=surface.get('mortar',.025)
        if kind=='tile':brick.offset=0;brick.inputs['Brick Width'].default_value=.5
        c=spec['base_color']
        brick.inputs['Color1'].default_value=(*c,1)
        brick.inputs['Color2'].default_value=(*[x*.7 for x in c],1)
        brick.inputs['Mortar'].default_value=(.12,.12,.12,1)
        links.new(mapping.outputs['Vector'],brick.inputs['Vector'])
        source=brick.outputs['Fac']
        links.new(brick.outputs['Color'],bs.inputs['Base Color'])
    elif kind in ('leather','stone'):
        vor=nodes.new('ShaderNodeTexVoronoi');vor.inputs['Scale'].default_value=1;vor.feature='DISTANCE_TO_EDGE'
        links.new(mapping.outputs['Vector'],vor.inputs['Vector']);source=vor.outputs['Distance']
    if kind=='fabric':
        waves=[]
        for axis in ('X','Y'):
            wave=nodes.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction=axis
            wave.inputs['Scale'].default_value=1;wave.inputs['Distortion'].default_value=0
            links.new(mapping.outputs['Vector'],wave.inputs['Vector']);waves.append(wave.outputs['Fac'])
        mul=nodes.new('ShaderNodeMath');mul.operation='MULTIPLY'
        for i,w in enumerate(waves):links.new(w,mul.inputs[i])
        source=mul.outputs[0]
        bs.inputs['Sheen Weight'].default_value=surface.get('sheen',.25)
    ramp=nodes.new('ShaderNodeValToRGB')
    contrast=surface.get('contrast',.15)
    for element,factor in zip(ramp.color_ramp.elements,(1-contrast,1+contrast)):
        element.color=(*[max(0,min(1,c*factor)) for c in spec['base_color']],1)
    links.new(source,ramp.inputs[0])
    if kind not in ('brick','tile','water'):links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
    variation=surface.get('roughness_variation',.12)
    rough=nodes.new('ShaderNodeMapRange');rough.inputs['To Min'].default_value=max(0,spec['roughness']-variation);rough.inputs['To Max'].default_value=min(1,spec['roughness']+variation)
    links.new(source,rough.inputs['Value']);links.new(rough.outputs[0],bs.inputs['Roughness'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=surface.get('bump_strength',.2)
    bump.inputs['Distance'].default_value=surface.get('bump_distance_m',.001)
    links.new(source,bump.inputs['Height']);links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    return m

def apply_maps(m,bs,spec):
    paths=spec.get('_map_paths',{})
    nodes=m.node_tree.nodes;links=m.node_tree.links
    normal=None
    for role,path in paths.items():
        image=bpy.data.images.load(path,check_existing=False)
        image.colorspace_settings.name='sRGB' if role=='base_color' else 'Non-Color'
        image.pack()
        tex=nodes.new('ShaderNodeTexImage');tex.image=image;tex.label=role
        if role in ('base_color','roughness','metallic'):
            links.new(tex.outputs['Color'],bs.inputs[{'base_color':'Base Color','roughness':'Roughness','metallic':'Metallic'}[role]])
        elif role=='normal':
            node=nodes.new('ShaderNodeNormalMap');node.inputs['Strength'].default_value=spec.get('map_normal_strength',1)
            links.new(tex.outputs['Color'],node.inputs['Color']);normal=node.outputs['Normal']
        elif role=='height':
            height=tex.outputs['Color']
    if 'height' in paths:
        bump=nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=spec.get('map_height_m',.001)
        links.new(height,bump.inputs['Height'])
        if normal:links.new(normal,bump.inputs['Normal'])
        normal=bump.outputs['Normal']
    if normal:links.new(normal,bs.inputs['Normal'])

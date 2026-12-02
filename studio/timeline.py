"""Reusable frame-based property tracks for scene objects and rigs."""
import math
from bisect import bisect_right

PROPERTIES={'location':3,'rotation_deg':3,'scale':3,'visibility':1}
INTERPOLATIONS={'step','linear','smooth'}

def validate_timeline(doc):
    if not isinstance(doc,dict):raise ValueError('Expected timeline object')
    frames=doc.get('frames');fps=doc.get('fps')
    if type(frames) is not int or not 1<=frames<=100000:raise ValueError('Invalid frame count')
    if type(fps) not in (int,float) or not math.isfinite(fps) or not 1<=fps<=240:raise ValueError('Invalid fps')
    tracks=doc.get('tracks')
    if not isinstance(tracks,list):raise ValueError('Expected tracks')
    seen=set()
    for t in tracks:
        if not isinstance(t,dict):raise ValueError('Invalid track')
        target=t.get('target');prop=t.get('property')
        if not isinstance(target,str) or not target.strip() or prop not in PROPERTIES:raise ValueError('Invalid track target or property')
        pair=(target,prop)
        if pair in seen:raise ValueError('Duplicate property track')
        seen.add(pair)
        keys=t.get('keys')
        if not isinstance(keys,list) or not keys:raise ValueError('Empty track')
        prev=0
        for k in keys:
            f=k.get('frame');v=k.get('value');mode=k.get('interpolation','linear')
            if type(f) is not int or not prev<f<=frames:raise ValueError('Keys must advance within timeline')
            if not isinstance(v,list) or len(v)!=PROPERTIES[prop] or any(type(x) not in (int,float) or not math.isfinite(x) for x in v):raise ValueError('Invalid key value')
            if mode not in INTERPOLATIONS:raise ValueError('Unknown interpolation')
            if prop=='visibility' and (v[0] not in (0,1) or mode!='step'):raise ValueError('Visibility requires step interpolation and binary values')
            prev=f
    return doc

def sample_track(track,frame):
    keys=track['keys'];i=bisect_right([k['frame'] for k in keys],frame)
    if i==0:return tuple(keys[0]['value'])
    if i==len(keys):return tuple(keys[-1]['value'])
    a,b=keys[i-1:i+1];mode=a.get('interpolation','linear')
    if mode=='step':return tuple(a['value'])
    t=(frame-a['frame'])/(b['frame']-a['frame'])
    if mode=='smooth':t=t*t*(3-2*t)
    return tuple(x+(y-x)*t for x,y in zip(a['value'],b['value']))

def sample_timeline(doc,frame):
    return {(t['target'],t['property']):sample_track(t,frame) for t in doc['tracks']}

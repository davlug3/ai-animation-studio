"""Deterministic normalized skin weights and local redistribution."""
import math

def normalize(weights,limit=4):
    if type(limit) is not int or limit<1:raise ValueError('Invalid influence limit')
    if any(not math.isfinite(w) or w<0 for w in weights.values()):raise ValueError('Invalid weight')
    kept=sorted(((k,w) for k,w in weights.items() if w>0),key=lambda x:(-x[1],x[0]))[:limit]
    total=sum(w for _,w in kept)
    if total<=0:raise ValueError('Unbound vertex')
    return {k:w/total for k,w in kept}

def redistribute(weights,source,targets,fraction):
    if not 0<=fraction<=1:raise ValueError('Invalid fraction')
    out=dict(weights)
    amount=out.get(source,0)*fraction
    if not amount:return out
    out[source]-=amount
    for k,w in normalize(targets,len(targets)).items():out[k]=out.get(k,0)+amount*w
    return out

def segment_weights(t,count):
    if count<1:raise ValueError('Invalid segment count')
    x=max(0,min(count-1,t*count-.5))
    a=int(x);b=min(a+1,count-1)
    return {i:w for i,w in ((a,1-x+a),(b,x-a)) if w>0} if a!=b else {a:1.}

def smoothstep(t):
    t=max(0.,min(1.,t));return t*t*(3-2*t)

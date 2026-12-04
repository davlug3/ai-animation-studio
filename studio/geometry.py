"""Deterministic procedural meshes in metres, independent of Blender."""
import math


def validate_lathe(spec):
    p = spec["profile"]
    if p[0][0] != 0 or p[-1][0] != 0 or p[0] == p[-1]:
        raise ValueError("profile needs distinct axis endpoints")
    if any(r <= 0 for r,z in p[1:-1]):
        raise ValueError("interior radii must be positive")
    edges = list(zip(p,p[1:]+p[:1]))
    def cross(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def on(a,b,c):
        return cross(a,b,c)==0 and all(min(a[k],b[k])<=c[k]<=max(a[k],b[k]) for k in (0,1))
    for i,(a,b) in enumerate(edges):
        if a==b:
            raise ValueError("duplicate profile point")
        for j in range(i+1,len(edges)):
            c,d=edges[j]
            if j==i+1 or (i==0 and j==len(edges)-1):
                continue
            if cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0 or any((on(a,b,c),on(a,b,d),on(c,d,a),on(c,d,b))):
                raise ValueError("self-intersecting profile")
    area=sum(a[0]*b[1]-b[0]*a[1] for a,b in edges)
    if not area:
        raise ValueError("zero profile area")
    return area


def lathe_mesh(spec):
    p=spec["profile"]
    if validate_lathe(spec)<0:
        p=p[::-1]
    n=spec.get("segments",64)
    vertices,rings,faces=[],[],[]
    for r,z in p:
        ring=[]
        for j in range(n if r else 1):
            t=math.tau*j/n
            ring.append(len(vertices))
            vertices.append((r*math.cos(t),r*math.sin(t),z))
        rings.append(ring)
    for a,b in zip(rings,rings[1:]):
        for j in range(n):
            k=(j+1)%n
            if len(a)==1: faces.append((a[0],b[k],b[j]))
            elif len(b)==1: faces.append((a[j],a[k],b[0]))
            else: faces.append((a[j],a[k],b[k],b[j]))
    return vertices,faces


def validate_torus(spec):
    if not 0<spec["minor_radius"]<spec["major_radius"]:
        raise ValueError("minor radius must be positive and smaller than major radius")


def torus_mesh(spec):
    validate_torus(spec)
    n,m=spec.get("segments",64),spec.get("sides",16)
    R,r=spec["major_radius"],spec["minor_radius"]
    vertices=[]
    for i in range(n):
        u=math.tau*i/n
        for j in range(m):
            v=math.tau*j/m
            vertices.append(((R+r*math.cos(v))*math.cos(u),(R+r*math.cos(v))*math.sin(u),r*math.sin(v)))
    return vertices,[(i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+(j+1)%m,i*m+(j+1)%m) for i in range(n) for j in range(m)]


def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a):
    length=math.hypot(*a)
    if length<1e-12: raise ValueError("degenerate curve direction")
    return tuple(x/length for x in a)


def validate_curve(spec):
    if spec["radius"]<=0: raise ValueError("radius must be positive")
    dirs=[unit(sub(b,a)) for a,b in zip(spec["points"],spec["points"][1:])]
    for a,b in zip(dirs,dirs[1:]):
        if dot(a,b)<-0.999999: raise ValueError("curve cannot reverse direction")
    return dirs


def curve_mesh(spec):
    dirs=validate_curve(spec)
    points,r,n=spec["points"],spec["radius"],spec.get("sides",16)
    tangents=[dirs[0]]+[unit(tuple(x+y for x,y in zip(a,b))) for a,b in zip(dirs,dirs[1:])]+[dirs[-1]]
    t=tangents[0]
    axis=min(((1,0,0),(0,1,0),(0,0,1)),key=lambda a:abs(dot(a,t)))
    normal=unit(cross(axis,t))
    vertices,faces=[],[]
    for i,(p,t) in enumerate(zip(points,tangents)):
        if i:
            prev=tangents[i-1]; v=cross(prev,t); c=dot(prev,t)
            if c<=-0.999999: raise ValueError("opposing curve frames")
            w=cross(v,normal); q=cross(v,w)
            normal=unit(tuple(a+b+d/(1+c) for a,b,d in zip(normal,w,q)))
        binormal=cross(t,normal)
        for j in range(n):
            angle=math.tau*j/n
            vertices.append(tuple(x+r*(a*math.cos(angle)+b*math.sin(angle)) for x,a,b in zip(p,normal,binormal)))
    for i in range(len(points)-1):
        for j in range(n):
            k=(j+1)%n
            faces.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
    faces.extend([tuple(reversed(range(n))),tuple(range((len(points)-1)*n,len(points)*n))])
    return vertices,faces


GENERATORS={"lathe":lathe_mesh,"torus":torus_mesh,"curve":curve_mesh}
VALIDATORS={"lathe":validate_lathe,"torus":validate_torus,"curve":validate_curve}


def create_geometry(kind,spec,name,collection):
    import bpy
    vertices,faces=GENERATORS[kind](spec)
    data=bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    if data.validate(): raise ValueError("Blender corrected invalid "+kind+" geometry")
    data.update()
    uvs=geometry_uvs(kind,spec,faces)
    if uvs is not None:
        layer=data.uv_layers.new(name="UVMap")
        for poly,coords in zip(data.polygons,uvs):
            for loop,uv in zip(poly.loop_indices,coords):
                layer.data[loop].uv=uv
    obj=bpy.data.objects.new(name,data)
    collection.objects.link(obj)
    return obj


def validate_mesh(spec):
    """Explicit triangle/quad surface; open boundaries are permitted."""
    from collections import Counter
    vertices, faces = spec["vertices"], spec["faces"]
    if len({tuple(v) for v in vertices}) != len(vertices):
        raise ValueError("duplicate mesh vertices")
    if "uvs" in spec and (len(spec["uvs"])!=len(faces) or any(len(uv)!=len(face) for uv,face in zip(spec["uvs"],faces))):
        raise ValueError("UV corners must match mesh faces")
    edges, directed, seen, used = Counter(), Counter(), set(), set()
    for f in faces:
        if len(set(f)) != len(f) or any(i<0 or i>=len(vertices) for i in f):
            raise ValueError("invalid mesh face indices")
        key=tuple(sorted(f))
        if key in seen:
            raise ValueError("duplicate mesh face")
        seen.add(key); used.update(f)
        a=vertices[f[0]]
        normals=[cross(sub(vertices[f[i]],a),sub(vertices[f[i+1]],a)) for i in range(1,len(f)-1)]
        if any(math.hypot(*n)<=1e-15 for n in normals):
            raise ValueError("degenerate mesh face")
        if len(f)==4:
            n,m=normals
            if dot(n,m)<=0 or abs(dot(unit(n),sub(vertices[f[3]],a)))>1e-8:
                raise ValueError("quad must be planar and consistently oriented")
        for i,j in zip(f,f[1:]+f[:1]):
            edges[tuple(sorted((i,j)))]+=1
            directed[i,j]+=1
    if len(used)!=len(vertices):
        raise ValueError("unused mesh vertices")
    if max(edges.values())>2 or max(directed.values())>1:
        raise ValueError("non-manifold edge or inconsistent winding")


def explicit_mesh(spec):
    validate_mesh(spec)
    return spec["vertices"],spec["faces"]


GENERATORS["mesh"]=explicit_mesh
VALIDATORS["mesh"]=validate_mesh


def _distances(points):
    distances=[0.]
    for a,b in zip(points,points[1:]):
        distances.append(distances[-1]+math.dist(a,b))
    return [v/distances[-1] for v in distances]


def geometry_uvs(kind,spec,faces):
    """Return per-face-corner UVs, preserving seams without splitting vertices."""
    if kind=="mesh":
        return spec.get("uvs")
    if kind=="lathe":
        profile=spec["profile"]
        if validate_lathe(spec)<0: profile=profile[::-1]
        n=spec.get("segments",64)
        v=_distances(profile)
        result=[]
        for i in range(len(profile)-1):
            for j in range(n):
                a,b=j/n,(j+1)/n
                if i==0: result.append([((a+b)/2,v[i]),(b,v[i+1]),(a,v[i+1])])
                elif i==len(profile)-2: result.append([(a,v[i]),(b,v[i]),((a+b)/2,v[i+1])])
                else: result.append([(a,v[i]),(b,v[i]),(b,v[i+1]),(a,v[i+1])])
        return result
    if kind=="torus":
        n,m=spec.get("segments",64),spec.get("sides",16)
        return [[(i/n,j/m),((i+1)/n,j/m),((i+1)/n,(j+1)/m),(i/n,(j+1)/m)] for i in range(n) for j in range(m)]
    if kind=="curve":
        n=spec.get("sides",16)
        v=_distances(spec["points"])
        # Reserve the bottom quarter for two planar end caps.
        result=[[(j/n,.25+.75*v[i]),((j+1)/n,.25+.75*v[i]),((j+1)/n,.25+.75*v[i+1]),(j/n,.25+.75*v[i+1])] for i in range(len(v)-1) for j in range(n)]
        for face,cx in zip(faces[-2:],(.25,.75)):
            result.append([(cx+.12*math.cos(math.tau*(k%n)/n),.125+.12*math.sin(math.tau*(k%n)/n)) for k in face])
        return result
    raise ValueError("unknown UV geometry "+kind)

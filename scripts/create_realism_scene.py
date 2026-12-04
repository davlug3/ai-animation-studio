"""Author a reproducible textured forest-floor benchmark, without downloaded binaries."""
import json,math
from pathlib import Path
p=Path(__file__).resolve().parents[1]/"benchmarks/outdoor-realism"
def write(n,x):(p/n).write_text(json.dumps(x,indent=2)+"\n")
def inst(id,a,loc=(0,0,0),scale=1):return dict(id=id,asset=a,transform=dict(location=loc,scale=[scale]*3))
def h(x,y):return .14*math.sin(x*1.3)*math.cos(y*.7)+.07*math.sin(y*2.1+x)+.025*math.sin(x*8+y*5)
n=65;vertices=[];faces=[]
for j in range(n):
 for i in range(n):
  x=-8+i*.25;y=-6+j*.25;vertices.append([x,y,h(x,y)])
for j in range(n-1):
 for i in range(n-1):
  a=j*n+i;faces.extend([[a,a+1,a+n+1],[a,a+n+1,a+n]])
uvs=[[[vertices[i][0]/1.5,vertices[i][1]/1.5] for i in f] for f in faces]
prefix="sources/forest_floor/textures/forest_floor_"
materials=[dict(id="soil",base_color=[.2,.15,.08],metallic=0,roughness=.8,maps=dict(base_color=prefix+"diff_1k.jpg",normal=prefix+"nor_gl_1k.exr",roughness=prefix+"rough_1k.exr",height=prefix+"disp_1k.png"),map_height_m=.018)]
assets=[dict(id="terrain",kind="procedural",license="Original project geometry; CC0 maps",parts=[dict(id="ground",primitive="mesh",material="soil",transform={},mesh=dict(vertices=vertices,faces=faces,uvs=uvs))])]
for i in [0,2,3]:
 assets.append(dict(id="rock"+str(i),kind="blend_collection",license="CC0-1.0",source="prepared/rock_07.blend",collection="rock_07_LOD"+str(i)))
for i in "abcd":
 assets.append(dict(id="fern"+i,kind="blend_collection",license="CC0-1.0",source="prepared/fern_02.blend",collection="fern_02_"+i+"_single"))
assets.append(dict(id="grass",kind="blend_collection",license="CC0-1.0",source="prepared/grass_bermuda_01.blend",collection="GrassPatch"))
def batch(id,seed,bounds,count,spacing,lod,scale,exclude=()):
 return dict(id=id,seed=seed,terrain="terrain",bounds=bounds,count=count,spacing_m=spacing,max_slope_deg=65,lod_origin=[0,-3,1],lod=[dict(asset=a,max_distance_m=d) for a,d in lod],scale_range=scale,exclude=list(exclude))
sc=dict(id="forest",instances=[inst("terrain","terrain"),inst("hero_rock","rock0",[-.8,.3,h(-.8,.3)],4.5),inst("hero_fern","fernb",[.6,.25,h(.6,.25)],1.4)],hdri=dict(path="sources/forest_slope.hdr",strength=.85,rotation_deg=35),lights=[dict(id="soft_sun",location=[-4,-1,5],target=[0,1,0],power_w=200,size_m=2.5,color=[1,.86,.65])],scatter=[
 batch("stones",42,[-6,-2,6,8],48,.42,[("rock0",4),("rock2",8),("rock3",30)],[.8,3.0],[[-1.5,-.8,1.5,1.2]]),
 batch("ferns",51,[-7,-2,7,8],80,.65,[("fernb",4),("fernc",8),("ferna",30)],[.65,1.8],[[-.5,-2,.5,-.2]]),
 batch("grass",73,[-7,-3,7,9],420,.32,[("grass",30)],[.55,1.4],[[-.35,-3,.35,1.1]])])
def shot(id,lens,loc,target):return dict(id=id,scene="forest",frames=1,camera=dict(lens_mm=lens,keys=[dict(frame=1,location=loc,target=target)]),animation=[])
write("assets.json",dict(schema_version=2,materials=materials,assets=assets))
write("production.json",dict(schema_version=2,fps=24,resolution=[960,540],asset_catalog="assets.json",render=dict(samples=96,denoise=True),scenes=[sc],shots=[shot("ground_level",36,[.1,-3,.65],[0,1,.22]),shot("detail",60,[2,-2,1.15],[-.3,.45,.22])]))
write("brief.json",dict(prompt="Realistic woodland ground study using licensed scanned rock, fern and grass assets, textured uneven forest soil, and natural HDRI lighting. Low ground view and close detail.",required_capabilities=["assets.blend_collection","materials.pbr_textures","environment.scatter","environment.hdri"],limitations=["Woodland ground study, not geographically accurate Philippine forest.","Static rock LOD, no plant wind simulation.","Terrain height is procedural with texture bump, not scanned topography."]))
write("quality.json",dict(version=1,require_provenance=True,shots={}))

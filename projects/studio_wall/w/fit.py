"""the glued sign, checked height by height on the finished pieces: nothing overlaps, how much room and glue area each tab has"""
import json,numpy as np,trimesh
from shapely.ops import unary_union
from shapely.geometry import Polygon
D='projects/studio_wall/w/s/'; I=json.load(open(D+'sign.json'))['pieces']; import os
M={n:[trimesh.Trimesh(z['v']+np.r_[I[n]['centre'],0],z['f'],process=True) for c in ('black','brown','gold','light') if os.path.exists(f'{D}{n}_{c}.npz') for z in [np.load(f'{D}{n}_{c}.npz')]] for n in I}
def sec(n,z):
    g=[]
    for m in M[n]:
        for b in m.split(only_watertight=False):
            if b.bounds[0,2]<z<b.bounds[1,2]:
                s=b.section(plane_origin=(0,0,z),plane_normal=(0,0,1)); p,T=s.to_2D(to_2D=np.eye(4)) if s is not None else (None,None); g+=list(p.polygons_full)
    return unary_union(g)
for pair in (('stem','arm_left'),('stem','arm_right'),('arm_left','arm_right'),('word1','word2'),('word2','word3')):
    r=[]
    for z in (1,2.6,3.2,4.5,6.5,7.5,10,12.5):
        a,b=sec(pair[0],z),sec(pair[1],z)
        if a.is_empty or b.is_empty: continue
        r.append((z,round(a.intersection(b).area,2),round(a.distance(b),2)))
    A3=sec(pair[0],2.9); B4=sec(pair[1],3.6); print(pair,'(height, overlap mm2, gap mm)',r,'| tab glue area mm2',round(A3.intersection(B4).area))

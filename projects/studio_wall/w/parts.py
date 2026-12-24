"""Wall set in wall millimetres: X right, Y up, Z out of the wall -> w/parts.npz (v, f per part) for scene.py."""
import re, sys, json, numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity as A
from svgpathtools import parse_path
sys.path.insert(0,'scripts'); import quick_render as Q
P={}
def add(n,g,z0,t):
    gs=[g] if isinstance(g,Polygon) else list(g.geoms); ms=[trimesh.creation.extrude_polygon(p,t) for p in gs if p.area>.5]; m=trimesh.util.concatenate(ms); m.apply_translation((0,0,z0)); P.setdefault(n,[]).append(m)
s=open('C:/Users/tejas/website/yourideas3d/public/brand/header-logo-gold.svg',encoding='utf8').read()
polys=[(c,Polygon([tuple(map(float,q.split(','))) for q in p.split()])) for c,p in re.findall(r'<polygon fill="([^"]+)" points="([^"]+)"',s)]
word=[]; d=re.search(r'<path[^>]* d="([^"]+)"',s).group(1)
for sub in parse_path(d).continuous_subpaths():
    pts=[]
    for seg in sub: pts+= [seg.point(t) for t in np.linspace(0,1,2 if type(seg).__name__=='Line' else 9)[:-1]]
    word.append(Polygon([(z.real,z.imag) for z in pts]).buffer(0))
word=sorted(word,key=lambda p:-p.area); W=Polygon()
for p in word: W=W.symmetric_difference(p)
CX=420; DY=48
def place(g,k,cx,cy,o): return A.translate(A.scale(A.translate(g,-o[0],-o[1]),k,-k,origin=(0,0)),cx,cy)
k=330/119; o=(64.9,63.5); mk=[(c,place(p,k,CX,72,o)) for c,p in polys]; sil=unary_union([p.buffer(.8) for _,p in mk]).buffer(2).buffer(-2)
add('black',sil.buffer(5,join_style=2,mitre_limit=2),26,8); add('led',sil.buffer(-9),22,1)
for c,p in mk: add({'#C9A96E':'gold','#E6CD98':'light','#7E6638':'dark'}[c],p.buffer(-.4),34,{'#C9A96E':12,'#E6CD98':9,'#7E6638':9}[c])
b=W.bounds; kw=520/(b[2]-b[0]); w=place(W,kw,CX,-172,((b[0]+b[2])/2,(b[1]+b[3])/2)); print('mark',[round(q) for q in sil.bounds],'word',[round(q) for q in w.bounds],'letters',len(w.geoms))
add('black',w.buffer(3.5),16,6); add('gold',w,22,10); add('led',w.buffer(-3),12,1)
def hexa(cx,cy,r): return Polygon([(cx+r*np.cos(a),cy+r*np.sin(a)) for a in np.arange(6)*np.pi/3])
HX=[(0,92),(0,-135),(840,92),(840,-135)]; R=122
for cx,cy in HX:
    a,b_=hexa(cx,cy,R),hexa(cx,cy,R-6); add('black',a.difference(b_),0,108); add('gold',a.difference(hexa(cx,cy,R-4)),108,2.5); add('back',b_,1,2)
    y=cy+(R-6)*np.sin(np.pi/3); add('strip',box(cx-48,y-4,cx+48,y-1),78,12)
FL=[]
def cluster(p,job,h,cell,cx,cy,yaw):
    V,F,L=Q.load([p]); pal=Q.palette(job); q=np.floor(V/cell).astype(np.int64); q-=q.min(0); key=q[:,0]*4000003+q[:,1]*2003+q[:,2]
    _,inv=np.unique(key,return_inverse=True); n=inv.max()+1; C=np.stack([np.bincount(inv,V[:,i],n) for i in range(3)],1)/np.bincount(inv)[:,None]
    f=inv[F]; ok=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2]); f=f[ok]; l=L[ok]; _,u=np.unique(np.sort(f,1),axis=0,return_index=True); f,l=f[u],l[u]
    C=C-[(C[:,0].min()+C[:,0].max())/2,(C[:,1].min()+C[:,1].max())/2,C[:,2].min()]; C*=h/C[:,2].max(); a=np.radians(yaw); x=C[:,0]*np.cos(a)-C[:,1]*np.sin(a); y=C[:,0]*np.sin(a)+C[:,1]*np.cos(a)
    v=np.c_[x+cx, C[:,2]+cy-(R-6)*np.sin(np.pi/3), 56-y]; FL.append(dict(v=v.astype(np.float32),f=f.astype(np.int32),l=l.astype(np.int32),pal=pal)); print(p.split('/')[1],len(f),pal, np.unique(l), 'size',(C.max(0)-C.min(0)).round())
cluster('projects/saint_naga_order52/ready/v3/n1.npz','projects/saint_naga_order52/JOB.yaml',150,.45,*HX[0],0)
cluster('projects/couple_hug_brown_blue/ready/v3/c4.npz','projects/couple_hug_brown_blue/JOB.yaml',160,.45,*HX[2],0)
cluster('projects/krishna_flute_seated/ready4/new.npz','#D4AF37,#DEA485,#00873A,#0E0E10,#FFFFFF',140,.45,*HX[1],0)
cluster('projects/scarf_lady_labrador/split8/dog_p.npz','projects/scarf_lady_labrador/JOB.yaml',135,.45,*HX[3],0)
out={}
for n,ms in P.items(): m=trimesh.util.concatenate(ms); out['p_'+n+'_v']=m.vertices.astype(np.float32); out['p_'+n+'_f']=m.faces.astype(np.int32)
for i,q in enumerate(FL): out[f'g{i}_v'],out[f'g{i}_f'],out[f'g{i}_l']=q['v'],q['f'],q['l']
for k in out:
    if k.endswith('_v'): out[k][:,1]-=DY
np.savez('projects/studio_wall/w/parts.npz',**out); json.dump([q['pal'] for q in FL],open('projects/studio_wall/w/pals.json','w'))
cam=json.load(open('projects/studio_wall/w/cam.json')); Rm=np.array(cam['R']); t=np.array(cam['t'])
for x,y in ((-205,-262),(420,-262),(840,-262),(1037,-262),(-205,200),(0,195),(840,195),(589,-105)):
    q=Rm@np.array([x,-y,0.])+t; print((x,y),'px',(cam['f']*q[0]/q[2]+1106).round(),(cam['f']*q[1]/q[2]+829.5).round())

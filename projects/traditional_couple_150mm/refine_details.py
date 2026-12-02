"""Reference-guided six-color detail pass, derived from the preserved closed-eye version."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from scipy.spatial import cKDTree
ROOT=Path(__file__).resolve().parents[2];JOB=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
import mesh3mf,meshutil,colorspace
sys.path.insert(0,str(Path.home()/'.codex/skills/figurine-colorize/scripts'))
from paint_features import refine
OUT=JOB/'models/final_refined';OUT.mkdir(exist_ok=True)
src=JOB/'models/traditional_couple_150mm_closed_eyes.3mf'
t=mesh3mf.read_3mf(src);v,f,lab=t.mesh.vertices,t.mesh.triangles,t.mesh.face_color_index
original_v,original_f,original_lab=v.copy(),f.copy(),lab.copy()
original_c=v[f].mean(1);original_n=meshutil.face_normals(v,f)
tree=cKDTree(original_c)
# New preview hex values approximate the reference's flat colors, not baked shadows.
palette=['#C82020','#123C9C','#D8A13B','#FFFFFF','#E9AC70','#211913']
brows=[dict(name='bride brow',center=[3.25,7.45,120.92],axis=[.65,.76,0],half=1.38,width=.32),
       dict(name='groom near brow',center=[.88,6.83,131.51],axis=[-.57,.822,0],half=1.63,width=.48),
       dict(name='groom far brow',center=[2.62,1.28,131.58],axis=[.16,.987,0],half=1.86,width=.48)]
def coords(c,e):
    a=np.array(e['axis']);a/=np.linalg.norm(a);d=c-np.array(e['center'])
    return d@a,d@np.array([-a[1],a[0],0]),d[:,2]
adj=meshutil.face_adjacency(f)
edge=np.zeros(len(f),bool);disagree=lab[adj[:,0]]!=lab[adj[:,1]];edge[adj[disagree].ravel()]=True
for level in range(2):
    c=v[f].mean(1)
    # Refine only head color boundaries, brows, bride lip and small jewelry.
    if level==0:mask=edge.copy()
    else:
        a=meshutil.face_adjacency(f);mask=np.zeros(len(f),bool)
        d=lab[a[:,0]]!=lab[a[:,1]];mask[a[d].ravel()]=True;mask&=(c[:,2]>104)
    mask|=(c[:,0]>0)&(c[:,0]<16)&(c[:,2]>109)&(c[:,2]<116)
    for e in brows:
        s,p,z=coords(c,e);mask|=(abs(s)<e['half']+.25)&(abs(p)<1)&(abs(z)<.85)
    v,f,lab=refine(v,f,lab,mask)
c=v[f].mean(1);normal=meshutil.face_normals(v,f)
# Smooth only color contours; surface coordinates remain unchanged. Protect eyelid strokes.
smooth=np.ones(len(f),bool)
for z in [118.99,129.62]:smooth&=(abs(c[:,2]-z)>1.0)
ix=np.flatnonzero(smooth); moved=0
for chunk in np.array_split(ix,max(1,len(ix)//40000)):
    dist,nn=tree.query(c[chunk],k=16)
    compat=np.maximum(0,(original_n[nn]*normal[chunk,None,:]).sum(2))**4
    w=np.exp(-(dist/.16)**2)*compat
    votes=np.stack([(w*(original_lab[nn]==i)).sum(1) for i in range(6)],1)
    best=votes.argmax(1); valid=votes.max(1)>1e-8
    moved+=int(np.count_nonzero(valid&(lab[chunk]!=best)))
    lab[chunk[valid]]=best[valid]

# Sample the original source atlas using its existing aligned welded-vertex cache.
source=np.load(ROOT/'projects/wedding couple/work/mesh.npz')
sv=source['v']*(150/140);sv[:,:2]-=(sv[:,:2].min(0)+sv[:,:2].max(0))/2
st=cKDTree(sv);dist,near=st.query(c,k=3)
w=1/np.maximum(dist,.015)**2
rgb=(source['vcol'][near]*w[:,:,None]).sum(1)/w.sum(1)[:,None]
L=colorspace.srgb_to_lab(rgb)
gold=(rgb[:,1]/np.maximum(rgb[:,0],1)>.72)&(rgb[:,2]/np.maximum(rgb[:,0],1)<.65)&(L[:,2]>37)&(L[:,1]<27)&(L[:,0]>48)
earring=(c[:,0]>10.5)&(c[:,0]<17)&(c[:,2]>109.4)&(c[:,2]<115.2)
necklace=(c[:,0]>1)&(c[:,0]<18)&(c[:,2]>103)&(c[:,2]<110.5)
chain=(c[:,0]>1)&(c[:,0]<19)&(c[:,2]>120)&(c[:,2]<127)
jewelry=gold&(earring|necklace|chain)&np.isin(lab,[2,4,5])
lab[jewelry]=2

# Lip red comes from the reference and source texture, confined to the bride's mouth.
# Trace the lips' actual profile instead of thresholding reddish face shadows.
lip_profile=np.array([[2.78,113.80],[3.00,114.03],[3.25,114.25],[3.48,114.17],[3.68,114.22],[4.48,114.04],[3.94,113.76],[3.52,113.43],[3.22,113.40],[2.93,113.61]])
inside=np.zeros(len(c),bool)
for p,q in zip(lip_profile,np.roll(lip_profile,-1,axis=0)):
    crossing=(p[1]>c[:,2])!=(q[1]>c[:,2])
    if abs(q[1]-p[1])>1e-10:
        inside^=crossing&(c[:,0]<(q[0]-p[0])*(c[:,2]-p[1])/(q[1]-p[1])+p[0])
lip=inside&(c[:,1]>1)&np.isin(lab,[4,0])
lab[lip]=0

# Replace coarse eyebrow islands with tapered, smoothly arched strokes.
brow_report=[]
for e in brows:
    s,p,z=coords(c,e);h=e['half']
    roi=(abs(s)<h+.60)&(abs(p)<1.5)&(abs(z)<.80)
    clear=roi&np.isin(lab,[4,5]);lab[clear]=4
    curve=.20*(1-(s/h)**2)
    thickness=e['width']*np.clip(1-(abs(s)/h)**2,.12,1)**.45
    ink=roi&(abs(s)<h)&(abs(z-curve)<thickness/2)
    lab[ink]=5;brow_report.append({'name':e['name'],'dark_faces':int(ink.sum())})

dest=OUT/'traditional_couple_150mm_refined.3mf'
mesh3mf.write_colorgroup_3mf(dest,v,f,lab,palette,name='Traditional couple - reference detail refinement')
mesh3mf.write_obj_mtl(OUT/'traditional_couple_150mm_refined.obj',v,f,lab,palette)
report={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'palette':palette,
        'vertices':len(v),'triangles':len(f),'dimensions_mm':np.ptp(v,axis=0).tolist(),
        'smoothed_color_faces':moved,'gold_detail_faces':int(jewelry.sum()),'lip_faces':int(lip.sum()),'brows':brow_report,
        'geometry':'Local subdivision only; all new points lie on source triangles. No pose or face-volume reconstruction.'}
(OUT/'refinement_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

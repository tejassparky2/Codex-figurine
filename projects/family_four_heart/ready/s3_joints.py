"""Glue room + undercut removal: every cap vertex moves into its own part by up to ROOM (0.12 mm, nothing at the rim, full 1 mm inside),
then the second part is cut by the first one swept along the slide direction (exact boolean, colours carried by face id).
usage: s3_joints.py IN_DIR OUT_DIR"""
import sys, numpy as np, manifold3d as m3
from scipy.spatial import cKDTree
I,O=sys.argv[1:3]; ROOM=.12; N=("boy","dad","mom","girl")
Z={n:{k:v for k,v in np.load(f"{I}/{n}.npz").items()} for n in N}
floor=min(z["v"][:,2].min() for z in Z.values())
def vn(v,f):
    q=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); o=np.zeros_like(v); [np.add.at(o,f[:,i],q) for i in range(3)]; return o/np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-12)
def vn(v,f):
    q=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); o=np.zeros_like(v); [np.add.at(o,f[:,i],q) for i in range(3)]; return o/np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-12)
def recess(n,near=None):
    z=Z[n]; v=z["v"].astype(float); f=z["f"].astype(np.int64); c=z["cap"].astype(bool)&(v[f][:,:,2].max(1)>floor+.05)
    if near is not None: q=Z[near]; qc=q["v"][q["f"][q["cap"].astype(bool)]].mean(1); d,_=cKDTree(qc).query(v[f].mean(1)); c&=d<.5
    cv=np.unique(f[c]); rim=np.intersect1d(cv,np.unique(f[~c])); ins=np.setdiff1d(cv,rim); d,_=cKDTree(v[rim]).query(v[ins]); s=np.clip((d-.15)/.85,0,1); nn=vn(v,f[c]); w=v.copy(); w[ins]-=nn[ins]*(ROOM*s)[:,None]; z["v"]=w
    print(n,"glue room: faces",c.sum(),"moved",(s>0).sum(),"of",len(ins))
def man(z,sh=(0,0,0),off=0): return m3.Manifold(m3.Mesh(np.asarray(z["v"]+np.array(sh),np.float32,order="C"),np.asarray(z["f"],np.uint32,order="C"),face_id=np.arange(off,off+len(z["f"]),dtype=np.uint32)))
def keep(m):
    b=max(m.decompose(),key=lambda q:q.volume()); g=b.to_mesh(); return np.asarray(g.vert_properties)[:,:3].astype(float),np.asarray(g.tri_verts).astype(np.int64).reshape(-1,3),np.asarray(g.face_id).astype(np.int64),b
SW=dict(boy=("dad",(.8922,.4136,.1815),-1),girl=("mom",(.8575,-.4734,-.2014),1))                          # tool part: (cut part, slide of the moving part, sign for the tool)
import itertools
for t,(p,d,sg) in (SW.items() if "--carve" in sys.argv else ()):
    A=man(Z[p]); na=len(Z[p]["f"]); d=np.array(d)*sg; v0=A.volume(); tool=None
    for k in (0,.4,.8,1.4,2.2,3.2,4.5): A=A-man(Z[t],d*k,na)
    v,f,fid,b=keep(A); own=fid<na; z=Z[p]; c0=z["v"][z["f"]].mean(1); l=np.empty(len(f),np.int16); l[own]=z["l"][fid[own]]
    if (~own).any(): l[~own]=z["l"][cKDTree(c0).query(v[f[~own]].mean(1))[1]]
    cap=np.ones(len(f),bool); cap[own]=z["cap"].astype(bool)[fid[own]]
    ar=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2; a0=np.linalg.norm(np.cross(z["v"][z["f"][:,1]]-z["v"][z["f"][:,0]],z["v"][z["f"][:,2]]-z["v"][z["f"][:,0]]),axis=1)/2
    print(p,"cut by",t,"volume -%.2f mm3"%(v0-b.volume()),"visible skin lost %.2f mm2"%(a0[~z["cap"].astype(bool)].sum()-ar[~cap].sum()),"new faces",(~own).sum(),"zero-area",(ar<1e-9).sum())
    Z[p]=dict(v=v,f=f.astype(np.int32),l=l,cap=cap)
recess("girl"); recess("boy"); recess("mom","dad")
for n,z in Z.items(): np.savez(f"{O}/{n}.npz",v=z["v"].astype(np.float64),f=z["f"].astype(np.int32),l=z["l"].astype(np.int16),cap=z["cap"].astype(bool))

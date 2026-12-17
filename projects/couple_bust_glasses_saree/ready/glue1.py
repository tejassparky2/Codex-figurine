import numpy as np, trimesh, sys, re; from scipy.spatial import cKDTree
W="projects/couple_bust_glasses_saree/ready/"; g=np.load(W+"groom/groom.npz"); b=np.load(sys.argv[1] if len(sys.argv)>1 else W+"bride/bride.npz")
def ar(z): v,f=z["v"],z["f"]; n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); a=np.linalg.norm(n,axis=1); return a/2,n/np.maximum(a,1e-12)[:,None],v[f].mean(1)
print("floor z groom %.3f bride %.3f"%(g["v"][:,2].min(),b["v"][:,2].min()))
G=trimesh.Trimesh(g["v"],g["f"],process=False); 
for nm,z,o in (("bride->groom",b,g),("groom->bride",g,b)):
    a,n,c=ar(z); k=z["cap"].astype(bool); print(nm,"cap mm2",round(a[k].sum(),1),"z",c[k][:,2].min().round(1),c[k][:,2].max().round(1)); T=trimesh.Trimesh(o["v"],o["f"],process=False)
    rng=np.random.default_rng(0); i=rng.choice(np.flatnonzero(k),60000,p=a[k]/a[k].sum()); p=c[i]-n[i]*.5; loc,ri,_=T.ray.intersects_location(p,n[i],multiple_hits=False); d=np.full(len(i),np.nan); d[ri]=np.einsum("ij,ij->i",loc-p[ri],n[i][ri])-.5
    q=d[np.isfinite(d)]; print("  gap mm: hit",round(np.isfinite(d).mean(),3),"p1/5/25/50/75/95/99",np.percentile(q,[1,5,25,50,75,95,99]).round(3),"share within 0.05-0.2:",round(((q>.05)&(q<.2)).mean(),3),"> 0.4:",round((q>.4).mean(),3)); bad=np.flatnonzero(np.isfinite(d)&(d>.4)); 
    if len(bad): print("  wide gaps at",np.percentile(c[i][bad],[5,50,95],axis=0).round(1).tolist())

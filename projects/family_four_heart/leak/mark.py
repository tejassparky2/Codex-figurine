import numpy as np, sys; R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/scripts",R+"/projects/couple_green_saree/color_v8/ready/glasses"]; import raycam
d=dict(np.load("ready/parts4/dad.npz")); m=np.load("ready/parts4/mom.npz")
def gn(V,F): C=V[F].mean(1); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); a=np.linalg.norm(n,axis=1); return C,n/np.maximum(a[:,None],1e-12),a/2
def cast(V,F,C,n): r=raycam.scene_of(V,F.astype(np.int64)).run((C+n*1e-3).astype(np.float32),n.astype(np.float32),output=1); return np.where(r["geomID"]>=0,r["tfar"],9)
C,n,a=gn(d["v"],d["f"]); cap=d["cap"]>0; i=np.flatnonzero((np.abs(C-[5.8,7.5,88]).max(1)<2.6)&~cap); hit=cast(m["v"],m["f"],C[i],n[i])<.3; cap[i[hit]]=True; d["cap"]=cap; print("hem faces marked as glue",hit.sum(),"of",len(i)); np.savez("ready/parts4/dad.npz",**d)
C,n,a=gn(m["v"],m["f"]); j=np.flatnonzero((m["cap"]>0)&(np.abs(C-[5.8,7.5,88]).max(1)<2.2)); t=cast(d["v"],d["f"],C[j],n[j]); print("mom joint near the hem mm2",a[j].sum().round(2),"gap pct 5/25/50/75/90",np.percentile(t,[5,25,50,75,90]).round(2))

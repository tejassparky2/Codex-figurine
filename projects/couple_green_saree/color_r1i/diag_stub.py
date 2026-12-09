import json, numpy as np
import r1i_lib as RL
from r1i_lib import hc, r6
seed = json.load(open(RL.WORK / "seed.json"))
who="groom"
z = hc.load(who, RL.WORK / "groom_i5.npz"); fr = np.load(RL.WORK/"groom_i5_frame.npy"); eye=np.load(RL.WORK/"groom_i5_eye.npy")
V,F,L = z["V"], z["f"].astype(np.int64), z["l"].astype(np.int64)
cen=V[F].mean(1); _,ar=r6.normals(V,F); a,b,h=hc.abh(who,cen)
ei,ej=RL.face_adj(F); Lc=np.where(fr,9,L); _,cc=RL.label_cc(Lc,ei,ej)
cids=RL.brow_component_ids(cen,Lc,cc,[np.array(seed["groom_targets"][s]) for s in "RL"])
box=(np.abs(a)<8)&(b>-0.5)&(b<4.5)&(h>-4)
stray=box&(L==1)&~fr&~np.isin(cc,cids)&~eye
comps=np.unique(cc[stray])
for c_ in comps:
    k=stray&(cc==c_)
    print("stray black comp", c_, k.sum(), round(ar[k].sum(),4), "a",np.round([a[k].min(),a[k].max()],2),"b",np.round([b[k].min(),b[k].max()],2))
# frame faces in brow region above the frame top bar
print("frame faces in box above b>1.2:", (box&fr&(b>1.2)).sum(), round(ar[box&fr&(b>1.2)].sum(),3))
# sliver stats in the brow region on the input
zi=hc.load(who); Vi,Fi=zi["V"],zi["f"].astype(np.int64); ci=Vi[Fi].mean(1); ai,bi,hi=hc.abh(who,ci)
bx=(np.abs(ai)>1)&(np.abs(ai)<8)&(bi>0.6)&(bi<4.5)&(hi>-3)
E=np.stack([np.linalg.norm(Vi[Fi[bx][:,i]]-Vi[Fi[bx][:,(i+1)%3]],axis=1) for i in range(3)],1)
_,A=r6.normals(Vi,Fi); A=A[bx]; emax=E.max(1); asp=emax**2/np.maximum(2*A,1e-12)
print("brow box faces",bx.sum(),"edge median",round(float(np.median(E)),3),"max-edge p90/p99/max",np.round(np.percentile(emax,[90,99,100]),3),
      "aspect>10:",int((asp>10).sum()),"aspect>10 & maxedge>0.3mm:",int(((asp>10)&(emax>0.3)).sum()), "faces maxedge>0.5:",int((emax>0.5).sum()))

"""Couple (printed shapes) standing on the new base -> work/all.npz + lab + palette for studio4.py."""
import json, glob, numpy as np, os
J="projects/couple_green_saree/"; B=J+"base_v8/"
pb=np.load(J+"color_v8/parts/bride.npz"); pg=np.load(J+"color_v8/parts/groom.npz")
def pick(ref,names):
    for n in names:
        if not (os.path.exists(n) or os.path.exists(n+".packed.json")): continue
        z=np.load(n); l=z["l"] if "l" in z.files else None
        if l is None: continue
        e=np.abs(z["v"].min(0)-ref.min(0)).max()+np.abs(z["v"].max(0)-ref.max(0)).max(); print(n,"bounds diff %.3f"%e,np.bincount(l.astype(int)))
        if e<.6: return z
    raise SystemExit("no match")
F=J+"color_v8/ready/final/"
g=pick(pg["v"],[F+"groom_po2.npz",F+"groom.npz",J+"color_v8/parts/groom.npz"])
b=pick(pb["v"],[F+"bride_face3e.npz",J+"color_v8/parts/bride.npz"])
a=np.load(B+"assembled.npz"); off=a["fig_off"]; 
V=[];FF=[];L=[];n=0
for v,f,l in ((g["v"]+off,g["f"],g["l"]),(b["v"]+off,b["f"],b["l"]),(a["bv"],a["bf"],np.full(len(a["bf"]),6)),(a["pv"],a["pf"],a["pl"].astype(int))):
    V.append(v);FF.append(f.astype(np.int64)+n);L.append(np.asarray(l).astype(np.int64));n+=len(v)
pl=L[3]; print("plaque labels",np.unique(pl,return_counts=True)); u=np.unique(pl); L[3]=np.choose(np.searchsorted(u,pl),[6,7,8])
np.savez(B+"work/all.npz",v=np.vstack(V).astype(np.float32),f=np.vstack(FF)); np.save(B+"work/lab.npy",np.concatenate(L))
# JOB palette order: skin black white gold green red ; then base black, letters white, heart red
json.dump({"palette":["#E6BAA8","#141416","#F4F4F2","#D4AF37","#1E8A3C","#BB1D11","#141416","#F4F4F2","#BB1D11"]},open(B+"work/pal.json","w"))

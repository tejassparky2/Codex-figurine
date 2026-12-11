"""Render the customer's Blender OBJ in its own material colours (Y-up -> Z-up, scaled so the scene is 100 mm wide)."""
import sys, numpy as np
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work/tools"); import rv
from PIL import Image
MAT = {"Material": 0, "Material.004": 1, "Material.003": 2}
HEX = ["#3D9CA2", "#E78C37", "#B195E7", "#E7E08C", "#E74D87"]
V=[]; objs=[]; cur=None
for line in open(sys.argv[1], encoding="utf-8", errors="ignore"):
    if line.startswith("v "): V.append([float(x) for x in line.split()[1:4]])
    elif line.startswith("o "): cur={"name":line[2:].strip(),"mat":None,"f":[]}; objs.append(cur)
    elif line.startswith("usemtl"): cur["mat"]=line.split(None,1)[1].strip()
    elif line.startswith("f "):
        idx=[int(t.split("/")[0]) for t in line.split()[1:]]
        for k in range(1,len(idx)-1): cur["f"].append([idx[0],idx[k],idx[k+1]])
V=np.array(V); V=np.c_[V[:,0], -V[:,2], V[:,1]]
F=[]; L=[]
skip = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else set()
for o in objs:
    if not o["f"] or o["name"] in skip: continue
    f=np.array(o["f"])-1
    if np.ptp(V[f.ravel()],0).max() < 1e-6: continue          # zero-size objects
    F.append(f); L.append(np.full(len(f), MAT.get(o["mat"], 4)))
F=np.vstack(F); L=np.concatenate(L)
used=np.unique(F); s=100.0/np.ptp(V[used,0]); V=(V-V[used].min(0))*s
print("size mm", np.ptp(V[used],0).round(1))
lk=rv.Look(V,F,L,HEX); c=(V[used].min(0)+V[used].max(0))/2; half=np.ptp(V[used],0).max()*0.62
ims=[lk.shot(c,half,yaw=y,elev=e,W=700,mode="lit")[0] for y,e in ((0,0),(0,35),(90,0),(180,0),(0,89))]
sheet=Image.new("RGB",(700*len(ims),700),"white")
for i,im in enumerate(ims): sheet.paste(im,(700*i,0))
sheet.save(sys.argv[2]); print("ok")

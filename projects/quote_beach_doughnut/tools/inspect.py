import sys, numpy as np, trimesh
path = sys.argv[1]
V=[]; objs=[]; cur=None
for line in open(path, encoding="utf-8", errors="ignore"):
    if line.startswith("v "): V.append([float(x) for x in line.split()[1:4]])
    elif line.startswith("o "): cur={"name":line[2:].strip(),"mat":None,"f":[]}; objs.append(cur)
    elif line.startswith("usemtl"): cur["mat"]=line.split(None,1)[1].strip()
    elif line.startswith("f "):
        idx=[int(t.split("/")[0]) for t in line.split()[1:]]
        for k in range(1,len(idx)-1): cur["f"].append([idx[0],idx[k],idx[k+1]])
V=np.array(V); print("verts",len(V),"bbox",V.min(0).round(3),V.max(0).round(3),"size",(V.max(0)-V.min(0)).round(3))
tot=0
for o in objs:
    if not o["f"]: print(f'{o["name"]:14s} (no faces)'); continue
    F=np.array(o["f"])-1; m=trimesh.Trimesh(V,F,process=True); m.remove_unreferenced_vertices()
    b=m.bounds; vol=m.volume if m.is_watertight else float("nan")
    print(f'{o["name"]:14s} {str(o["mat"]):13s} faces {len(F):6d} wt {m.is_watertight!s:5s} bodies {len(m.split(only_watertight=False)):3d} size {(b[1]-b[0]).round(3)} ctr {m.centroid.round(2)} vol {vol:.4f}')

"""Relabel faces of a part by what the same spot was in a reference part (nearest face centroid), inside a box.
Use when a later box paint cut a straight edge through a region (couple r5s groom collar: r2 neck skin had become
purple below z 104; r2 collar purple had become black).
usage: ref_fix.py part_in.npz part_out.npz ref_part.npz ops.json
ops: [{"id", "box": [x0,x1,z0,z1] (whole frame), "y": [y0,y1]?, "ref": [labels in ref], "cur": [labels now], "to": L}]
protect faces are skipped unless "force"."""
import json, sys, numpy as np
from scipy.spatial import cKDTree
S = 130 / 150; DZ = -0.8667
z = dict(np.load(sys.argv[1])); r = np.load(sys.argv[3]); OPS = json.load(open(sys.argv[4]))
v = (z["v"].astype(float) - [0, 0, DZ]) / S; c = v[z["f"]].mean(1)
vr = (r["v"].astype(float) - [0, 0, DZ]) / S; cr = vr[r["f"]].mean(1); Lr = r["l"]
L = z["l"].copy(); prot = z["protect"].astype(bool) if "protect" in z else np.zeros(len(L), bool)
for o in OPS:
    x0, x1, z0, z1 = o["box"]; m = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    if "y" in o: m &= (c[:, 1] > o["y"][0]) & (c[:, 1] < o["y"][1])
    if not o.get("force"): m &= ~prot
    idx = np.flatnonzero(m); d, j = cKDTree(cr).query(c[idx]); ok = np.isin(Lr[j], o["ref"]) & np.isin(L[idx], o["cur"]) & (d < 0.3)
    L[idx[ok]] = o["to"]; print("%-20s changed %7d faces (max match dist %.3f mm)" % (o["id"], ok.sum(), d.max() if len(d) else 0))
z["l"] = L.astype(z["l"].dtype); np.savez_compressed(sys.argv[2], **z)

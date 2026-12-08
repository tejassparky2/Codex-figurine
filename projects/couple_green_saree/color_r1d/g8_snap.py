"""r1d G8: local crease snaps (family r14 snap.py) where a black / skin line is a jagged boolean seam: the g0 fill
meets his temples (both sides, mirrored in the face frame) and the inner rim at the nose.
usage: g8_snap.py in.npz in_prot.npy out.npz"""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1d  # noqa
sys.path.insert(0, str(r1d.ROOT / "projects/family_70th_birthday/color_r14"))
import snap as SNAP  # noqa
z = r1d.load(sys.argv[1], "groom"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
cap = z["cap"].astype(bool); src = z["src"].astype(np.int64); prot = np.load(sys.argv[2]).astype(bool)
o, eu, ev, en, D = r1d.frame("groom")
am0 = -0.221
P0 = [np.array([-17.3, -0.6, 185.8]), np.array([-5.5, -5.7, 183.2])]
pts = []
for p in P0:
    a = (p - o) @ eu
    pts += [p, p - 2 * (a - am0) * eu]
info = {"spots": []}
for p in pts:
    for rr in (0.5, 0.3):
        C = V[F].mean(1)
        reg = (np.linalg.norm(C - p, axis=1) < 2.6) & np.isin(L, [0, 1]) & ~cap
        V, F, L, arrs, inA = SNAP.snap(V, F, L, L == 1, reg, reg & prot & (L == 2), [cap, src, prot], R=rr, eps=0.15,
                                       smooth_it=4, fixed_cost=False)
        reg, _, cap, src, prot = arrs
        L = L.copy(); L[reg & inA] = 1; L[reg & ~inA] = 0
    info["spots"].append(p.round(2).tolist())
L[(src == -1) & ~cap] = 1  # the fill is frame colour
z.update({"V": V, "f": F.astype(np.int32), "l": L.astype(np.int16), "cap": cap, "src": src})
r1d.save(sys.argv[3], z, "groom"); np.save(sys.argv[3].replace(".npz", "_prot.npy"), prot)
info["faces"] = len(F); json.dump(info, open(sys.argv[3] + ".json", "w")); print(info)

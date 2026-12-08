"""r1d G6: undo g2's window clean where it reached his HAIR (temple / behind the ear): faces that r1c had BLACK
(by the shared 'src' id), that are SKIN now, not designed (prot), and lie behind his eye plane (face-frame depth
< DEPTH mm, i.e. not the eyes / brows / rims) go back to black.  Then the skin specks left in that hair are merged.
usage: g6_revert.py in.npz in_prot.npy r1c_final.npz out.npz"""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1d  # noqa
DEPTH = float(os.environ.get("DEPTH", -2.0))
z = r1d.load(sys.argv[1], "groom"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
prot = np.load(sys.argv[2]).astype(bool); src = z["src"].astype(np.int64)
r = np.load(sys.argv[3]); rsrc = r["src"].astype(np.int64); rl = r["l"].astype(np.int64)
lut = np.full(max(rsrc.max(), src.max()) + 2, -1, np.int64); ok = rsrc >= 0; lut[rsrc[ok]] = rl[ok]
old = np.where(src >= 0, lut[np.clip(src, 0, None)], -1)
o, eu, ev, en, D = r1d.frame("groom")
C = V[F].mean(1); h = (C - o) @ en
a_ = (C - o) @ eu
m = (old == 1) & (L == 0) & ~prot & ((h < DEPTH) | (np.abs(a_ + 0.22) > float(os.environ.get('AOUT', 6.6))))
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
L[m] = 1
info = {"reverted_faces": int(m.sum()), "reverted_mm2": round(float(A[m].sum()), 2), "DEPTH": DEPTH}
z["l"] = L.astype(np.int16)
r1d.save(sys.argv[4], z, "groom")
np.save(sys.argv[4].replace(".npz", "_prot.npy"), prot)
json.dump(info, open(sys.argv[4] + ".json", "w")); print(info)

"""tseg: seam length seen from the front, independent of triangle size.  Assembled parts (outer faces only), face-id render
at yaw 0/+-35/+-60, el 0/15 (900 x 1300, the r8_diff.py lens, ~0.18 mm/px).  A seam pixel = a pixel whose right or lower
neighbour shows ANOTHER part at the same place (face centres < 0.6 mm apart: the parts touch there; an occlusion edge jumps
by mm).  Also the seam pixels by height band.  usage: tseg_seams2.py OUT.json PART.npz ..."""
import sys, json
import numpy as np
sys.path[:0] = ["..", "../tools", "../../../../../scripts"]; import rv, pal
V, F, L, src = [], [], [], []; off = 0
for k, fn in enumerate(sys.argv[2:]):
    z = np.load(fn); v = z["v"]; f = z["f"].astype(np.int64); l = z["l"].astype(np.int64)
    if "cap" in z.files:
        cap = z["cap"].astype(bool) | (z["newcap"].astype(bool) if "newcap" in z.files else False); f = f[~cap]; l = l[~cap]
    V.append(v); F.append(f + off); L.append(l); src.append(np.full(len(f), k)); off += len(v)
V = np.vstack(V); F = np.vstack(F); L = np.concatenate(L); src = np.concatenate(src); C = V[F].mean(1)
lk = rv.Look(V, F, L, pal.PREVIEW_HEX); c0 = (np.array([-52.94, -33.28, 0.0]) + np.array([52.94, 33.28, 150.0])) / 2
rep = {}
for el in (0, 15):
    for yaw in (0, 35, -35, 60, -60):
        ids, _ = lk.ids(c0, 80, yaw, el, 900, 1300); ids = np.asarray(ids); ok = ids >= 0; ii = np.clip(ids, 0, len(F) - 1)
        pr = np.where(ok, src[ii], -1); P = C[ii]
        sm = np.zeros(ids.shape, bool)
        for a, b in ((np.s_[:, :-1], np.s_[:, 1:]), (np.s_[:-1, :], np.s_[1:, :])):
            m = ok[a] & ok[b] & (pr[a] != pr[b]) & (np.linalg.norm(P[a] - P[b], axis=-1) < 0.6)
            sm[a] |= m
        zz = P[..., 2]
        rep[f"yaw{yaw}_el{el}"] = {"seam_px": int(sm.sum()), "z<30": int((sm & (zz < 30)).sum()), "z30-71": int((sm & (zz >= 30) & (zz <= 71)).sum()), "z>71": int((sm & (zz > 71)).sum()),
                                   "where_mm": np.round(P[sm][:: max(1, int(sm.sum()) // 5)], 1).tolist()[:5]}
        if yaw == 0 and el == 0: np.save(sys.argv[1].replace(".json", "_yaw0.npy"), sm)
print(json.dumps(rep, indent=0)); json.dump(rep, open(sys.argv[1], "w"), indent=1)

"""tseg: is the Tripo cut seen from the front?  Faces touching the open boundary of the Tripo parts (the seam, as exported)
in the assembled model, face-id renders at yaw 0/+-35/+-60, el 0/15 (900 x 1300, same lens as r8_diff.py).
usage: tseg_seams.py OUT.json"""
import sys, json
import numpy as np
sys.path[:0] = ["..", "../tools", "../../../../../scripts"]; import rv, pal
V, F, L, seam, src = [], [], [], [], []; off = 0
FILES = sys.argv[2:] or [f"tseg_{nm}_open.npz" for nm in ("saint", "cobra", "pot")]
for k, fn in enumerate(FILES):
    z = np.load(fn); v = z["v"]; f = z["f"].astype(np.int64)
    if "cap" in z.files:      # closed part: the seam = outer faces touching a glue face; glue faces are not drawn
        cap = z["cap"].astype(bool) | (z["newcap"].astype(bool) if "newcap" in z.files else False)
        bv = np.zeros(len(v), bool); bv[f[cap].ravel()] = True; f = f[~cap]; l = z["l"].astype(np.int64)[~cap]
    else:
        e = np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1); key = e[:, 0] * (len(v) + 1) + e[:, 1]
        u, cnt = np.unique(key, return_counts=True); bv = np.zeros(len(v), bool); bk = u[cnt == 1]; bv[bk // (len(v) + 1)] = True; bv[bk % (len(v) + 1)] = True
        l = z["l"].astype(np.int64)
    V.append(v); F.append(f + off); L.append(l); seam.append(bv[f].any(1)); src.append(np.full(len(f), k)); off += len(v)
V = np.vstack(V); F = np.vstack(F); L = np.concatenate(L); seam = np.concatenate(seam); src = np.concatenate(src)
lk = rv.Look(V, F, L, pal.PREVIEW_HEX); c = (V.min(0) + V.max(0)) / 2; C = V[F].mean(1)
rep = {"seam_faces": int(seam.sum())}
for el in (0, 15):
    for yaw in (0, 35, -35, 60, -60):
        ids, _ = lk.ids(c, 80, yaw, el, 900, 1300); ids = np.asarray(ids); ok = ids >= 0; ii = np.clip(ids, 0, len(F) - 1)
        s = ok & seam[ii]; w = np.unique(ii[s])
        rep[f"yaw{yaw}_el{el}"] = {"seam_px": int(s.sum()), "by_part_px": [int((s & (src[ii] == k)).sum()) for k in range(len(FILES))],
                                   "where_mm": np.round(C[w][:: max(1, len(w) // 6)], 1).tolist()[:6]}
        if yaw == 0 and el == 0: np.save(sys.argv[1].replace(".json", "_yaw0.npy"), s)
print(json.dumps(rep, indent=0)); json.dump(rep, open(sys.argv[1], "w"), indent=1)

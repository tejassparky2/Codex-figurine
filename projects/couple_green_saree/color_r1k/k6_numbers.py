"""r1k numbers: changed faces vs r1j (outside the brow / eye may-sets must be 0), protected faces changed, eye white
area, brow areas, size of the triangles the new lines run through (tooth size), and the labels-only try npz."""
import json, sys
import numpy as np
import k_common as kc
from k_common import hc
tag = sys.argv[1] if len(sys.argv) > 1 else "final"
out = {}
for who in ("groom", "bride"):
    z0 = np.load(kc.FINAL / f"{who}.npz"); V, F, L0 = z0["v"].astype(float), z0["f"], z0["l"]
    L = np.load(kc.WORK / f"{who}_{tag}.npy")
    z = kc.load_final(who); m = kc.masks(who, z)
    may = np.load(kc.WORK / f"{who}_brow_may.npy") | np.load(kc.WORK / f"{who}_eye_may.npy")
    ar = hc.r1e.areas(V, F); ch = L != L0
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(F)), 3)
    key = E[:, 0].astype(np.int64) * (len(V) + 1) + E[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]
    s = ks[1:] == ks[:-1]; f1, f2 = fid[o][:-1][s], fid[o][1:][s]
    nb = (L[f1] != L[f2]) & (ch[f1] | ch[f2])               # new boundary edges
    bf = np.unique(np.concatenate([f1[nb], f2[nb]]))
    el = kc.edge_len(V, F[bf]).max(1)
    out[who] = dict(changed_faces=int(ch.sum()), changed_mm2=float(ar[ch].sum()),
                    changed_outside_may=int((ch & ~may).sum()), changed_frame=int((ch & m["frame"]).sum()),
                    changed_gold_red=int((ch & np.isin(L0, [3, 4, 5])).sum()),
                    white_mm2_before=float(ar[L0 == 2].sum()) if who == "groom" else float(ar[(L0 == 2)].sum()),
                    white_mm2_after=float(ar[L == 2].sum()),
                    new_line_face_longest_edge_mm=dict(median=float(np.median(el)), p90=float(np.percentile(el, 90)),
                                                       max=float(el.max()), faces=int(len(bf))))
    np.savez(kc.WORK / f"{who}_k_try.npz", v=z0["v"], f=F, l=L.astype(z0["l"].dtype), cap=z0["cap"])
print(json.dumps(out, indent=1))
json.dump(out, open(kc.WORK / f"numbers_{tag}.json", "w"), indent=1)

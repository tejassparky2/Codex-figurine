"""r1j final numbers per person (work/<who>_<TAG>.npz vs the r1h input through the parent map):
  - label change mm2 inside / outside the brow boxes (r1h h2 box: face frame |a| < 7.6, 0.3 < b < 4.2, h > -4),
    on the eye protect / glasses frame masks, per from->to pair; open / non-manifold edges; bodies; black mm2;
  - per brow the PAINTED brow measured in its height map (black, not frame / eye / hair, the piece on the traced
    outline): length, mean / max width, area, r1h vs r1j, and left/right ratios.
-> check/final_<TAG>.json.  usage: j7_final.py [TAG] [BASE_TAG]   (BASE_TAG: compare against work/<who>_<BASE>.npz
   instead of the r1h input; the parent map is then <TAG>_parent composed onto BASE)"""
import sys, json
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import j_common as jc
from j_common import r6, hc
import j2_design as j2

TAG = sys.argv[1] if len(sys.argv) > 1 else "j"
P = jc.PPM


def face_adj_bodies(F):
    nv = int(F.max()) + 1
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64)
    fid = np.tile(np.arange(len(F)), 3)
    key = np.minimum(e[:, 0], e[:, 1]) * nv + np.maximum(e[:, 0], e[:, 1])
    o = np.argsort(key, kind="stable"); ks = key[o]; same = ks[1:] == ks[:-1]
    i, j = fid[o][:-1][same], fid[o][1:][same]
    return connected_components(coo_matrix((np.ones(len(i)), (i, j)), shape=(len(F), len(F))), directed=False)[0]


def painted(z, m, who, side):
    mp = np.load(jc.WORK / f"maps_{who}_{side}.npz"); B = np.load(jc.WORK / f"B_{who}_{side}.npy")
    pr, _ = jc.proj(z, m, who, mp["c"], mp["n"])
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
    blk = ok & (z["l"][fid] == jc.BLACK) & ~m["frame"][fid] & ~m["eye"][fid] & ~mp["hair"]
    lb, k = ndi.label(blk)
    ov = ndi.sum(B, lb, range(1, k + 1))
    return lb == 1 + int(np.argmax(ov))


out = {}
for who in ("groom", "bride"):
    z0, m0 = jc.load_in(who)
    z, m = jc.load_j(who, TAG)
    par = np.load(jc.WORK / f"{who}_{TAG}_parent.npy")
    V, F, L = z["V"], z["f"].astype(np.int64), z["l"].astype(np.int64)
    L0 = z0["l"].astype(np.int64); _, A = r6.normals(V, F)
    a, b, h = hc.abh(who, V[F].mean(1)); box = (np.abs(a) < 7.6) & (b > 0.3) & (b < 4.2) & (h > -4.0)
    ch = L != L0[par]
    prot_par = m0["eye"][par] | m0["frame"][par]
    o = dict(faces=[int(len(L0)), int(len(F))], edges_open_nonmanifold=list(map(int, r6.edge_stats(F))),
             bodies=[int(face_adj_bodies(z0['f'].astype(np.int64))), int(face_adj_bodies(F))],
             changed_mm2_inside_box=round(float(A[ch & box].sum()), 4), changed_mm2_outside_box=round(float(A[ch & ~box].sum()), 4),
             changed_mm2_on_eye_or_frame=round(float(A[ch & prot_par].sum()), 5),
             masks_carried=bool((m["eye"] == m0["eye"][par]).all() and (m["frame"] == m0["frame"][par]).all()),
             from_to_mm2={f"{i}->{j}": round(float(A[ch & (L0[par] == i) & (L == j)].sum()), 4)
                          for i in range(6) for j in range(6) if (ch & (L0[par] == i) & (L == j)).any()},
             black_mm2=[round(float(np.bincount(L0, r6.normals(z0["V"], z0["f"])[1], 6)[1]), 3), round(float(np.bincount(L, A, 6)[1]), 3)])
    for side in ("R", "L"):
        o[f"brow_{side}"] = dict(r1h=j2.stats(painted(z0, m0, who, side)), **{"r1" + TAG: j2.stats(painted(z, m, who, side))})
    for k in ("r1h", "r1" + TAG):
        R_, L_ = o["brow_R"][k], o["brow_L"][k]
        o[f"L_over_R_{k}"] = dict(area=round(L_["area_mm2"] / R_["area_mm2"], 3), mean_width=round(L_["mean_width_mm"] / R_["mean_width_mm"], 3),
                                  max_width=round(L_["max_width_mm"] / R_["max_width_mm"], 3), length=round(L_["length_mm"] / R_["length_mm"], 3))
    for s in ("brow_R", "brow_L"):
        for k in o[s]:
            o[s][k].pop("width_profile", None)
    out[who] = o
    print(who, json.dumps(o), flush=True)
json.dump(out, open(jc.CHK / f"final_{TAG}.json", "w"), indent=1)

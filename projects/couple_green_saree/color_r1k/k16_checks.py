"""r1k3 checks: work/bride_k.npz (r1k2) vs work/bride_k3.npz.  open / non-manifold edges, bodies, old vertices,
changes (split or relabel) outside the 4 circle boxes (bride_k3_box.npy: 1 head, 2 corner, 4 nath; 3/5 tails unused)
and per box; label areas per box.  -> check/checks_k3.json, work/bride_k3_wf.npz (view_sawtooth)."""
import json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import k_common as kc
from k_common import hc


def edges(F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1).astype(np.int64)
    key = e[:, 0] * (F.max() + 1) + e[:, 1]
    _, cnt = np.unique(key, return_counts=True)
    return int((cnt == 1).sum()), int((cnt > 2).sum())


def bodies(F):
    nv = int(F.max()) + 1
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64); fid = np.tile(np.arange(len(F)), 3)
    key = np.minimum(e[:, 0], e[:, 1]) * nv + np.maximum(e[:, 0], e[:, 1])
    o = np.argsort(key, kind="stable"); ks = key[o]; s = ks[1:] == ks[:-1]
    i, j = fid[o][:-1][s], fid[o][1:][s]
    return connected_components(coo_matrix((np.ones(len(i)), (i, j)), shape=(len(F), len(F))), directed=False)[0]


z0 = hc.load("bride", kc.WORK / "bride_k.npz"); z1 = hc.load("bride", kc.WORK / "bride_k3.npz")
par = np.load(kc.WORK / "bride_k3_parent.npy"); box = np.load(kc.WORK / "bride_k3_box.npy")
F0, F1 = z0["f"].astype(np.int64), z1["f"].astype(np.int64); L0, L1 = z0["l"], z1["l"]
nv0 = len(z0["v"])
cnt = np.bincount(par, minlength=len(F0)); split = cnt != 1
changed = split[par] | (F1 != F0[par]).any(1) | (L1 != L0[par])
A1 = hc.r1e.areas(z1["V"], F1)
# box membership of a changed face = its own box or (for a face split only because it shares a cut edge) its parent's
# siblings' box; report both the strict count and where the outside ones are
out_f = np.flatnonzero(changed & (box == 0))
a, b, h = hc.abh("bride", z1["V"][F1[out_f]].mean(1)) if len(out_f) else (np.zeros(0),) * 3
o = dict(faces=[len(F0), len(F1)], verts=[nv0, len(z1["v"])], old_verts_identical=bool(np.array_equal(z0["v"], z1["v"][:nv0])),
         open_nonmanifold_before=edges(F0), open_nonmanifold_after=edges(F1), bodies=[int(bodies(F0)), int(bodies(F1))],
         cap_same=bool(np.array_equal(z1["cap"], z0["cap"][par])), faces_changed=int(changed.sum()),
         faces_changed_outside_boxes=int(len(out_f)),
         outside_changed_label_changed=int((L1[out_f] != L0[par[out_f]]).sum()),
         outside_changed_area_mm2=round(float(A1[out_f].sum()), 5),
         outside_changed_ab_range=[[round(float(a.min()), 2), round(float(a.max()), 2)], [round(float(b.min()), 2), round(float(b.max()), 2)]] if len(out_f) else None)
for bid, nm in ((1, "head"), (2, "corner"), (3, "tail_L"), (4, "nath"), (5, "tail_R")):
    m = box == bid
    lc = m & (L1 != L0[par])
    o[nm] = dict(faces_changed=int((changed & m).sum()), label_changed_mm2=round(float(A1[lc].sum()), 4),
                 to_black_mm2=round(float(A1[lc & (L1 == kc.BLACK)].sum()), 4), to_skin_mm2=round(float(A1[lc & (L1 == kc.SKIN)].sum()), 4),
                 to_gold_mm2=round(float(A1[lc & (L1 == kc.GOLD)].sum()), 4))
json.dump(o, open(kc.K / "check/checks_k3.json", "w"), indent=1)
np.savez(kc.WORK / "bride_k3_wf.npz", v=z1["V"].astype(np.float32), f=z1["f"], l=z1["l"])
print(json.dumps(o))

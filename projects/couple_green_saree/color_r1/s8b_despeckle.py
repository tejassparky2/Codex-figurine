"""color_r1b stage 8b: autocheck --fix (s8) works face by face in image space and leaves real speckle in the MESH:
groom 35 -> 492 colour components < 0.5 mm2 (0.79 -> 11.08 mm2), bride 19 -> 409 (0.62 -> 11.34 mm2) (measured
2026-12-08). Every component < MAX mm2 that holds a face s8 changed (and no locked face) is merged into the colour
it shares the longest boundary with, repeated until nothing changes. Components that existed before s8 are kept; a small component is "new" when it holds a changed face OR its faces
belonged to a component >= MAX before s8 (a remnant cut off by a change).
usage: s8b_despeckle.py before.npz after_s8.npz protect.npy out.npz report.json [MAX=0.5]"""
import sys, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

a_npz, b_npz, prot, out, rep = sys.argv[1:6]
MAX = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5
za = np.load(a_npz); zb = np.load(b_npz)
V = zb["v"].astype(float); F = zb["f"].astype(np.int64); L0 = za["l"].copy(); L = zb["l"].copy()
lock = np.load(prot).astype(bool)
T = V[F]; A = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E.sort(1)
fid = np.tile(np.arange(len(F)), 3)
key = E[:, 0] * np.int64(len(V)) + E[:, 1]
o = np.argsort(key, kind="stable"); k = key[o]; f = fid[o]; Es = E[o]
same = k[1:] == k[:-1]
ea, eb = f[:-1][same], f[1:][same]
elen = np.linalg.norm(V[Es[:-1][same][:, 0]] - V[Es[:-1][same][:, 1]], axis=1)


def comps(L):
    m = L[ea] == L[eb]
    G = coo_matrix((np.ones(m.sum()), (ea[m], eb[m])), shape=(len(F), len(F)))
    return connected_components(G, directed=False)[1]


def count(L):
    lab = comps(L); ar = np.bincount(lab, A)
    return int((ar < MAX).sum()), round(float(ar[ar < MAX].sum()), 2)


before = {"input_small": count(L0), "after_s8_small": count(L)}
lab0 = comps(L0); big0 = (np.bincount(lab0, A) >= MAX)[lab0]          # face sat in a big component before s8
merged = 0; merged_mm2 = 0.0
for it in range(8):
    changed = L != L0
    lab = comps(L); n = lab.max() + 1
    ar = np.bincount(lab, A, minlength=n)
    has_ch = np.bincount(lab, (changed | big0).astype(float), minlength=n) > 0
    has_lock = np.bincount(lab, lock.astype(float), minlength=n) > 0
    cand = (ar < MAX) & has_ch & ~has_lock
    if not cand.any():
        break
    # boundary length to each other colour, per candidate component
    diff = L[ea] != L[eb]
    rows = []
    for x, y in ((ea, eb), (eb, ea)):
        sel = diff & cand[lab[x]]
        rows.append(np.stack([lab[x][sel], L[y][sel], elen[sel]], 1))
    R = np.concatenate(rows)
    if not len(R):
        break
    W = np.zeros((n, 8)); np.add.at(W, (R[:, 0].astype(int), R[:, 1].astype(int)), R[:, 2])
    tgt = W.argmax(1); ok = cand & (W.max(1) > 0)
    fm = ok[lab]
    merged += int(ok.sum()); merged_mm2 += float(A[fm].sum())
    L[fm] = tgt[lab[fm]]
after = count(L)
np.savez_compressed(out, **{k2: (L if k2 == "l" else zb[k2]) for k2 in zb.files})
info = dict(before, after_small=after, merged_components=merged, merged_mm2=round(merged_mm2, 2),
            changed_vs_input_mm2=round(float(A[L != L0].sum()), 2), locked_changed=int(((L != L0) & lock).sum()),
            max_mm2=MAX)
json.dump(info, open(rep, "w"), indent=1); print(json.dumps(info))

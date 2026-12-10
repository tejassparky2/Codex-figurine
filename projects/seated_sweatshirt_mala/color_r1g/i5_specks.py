"""color_r1g g5 = color_r1e/e5_specks.py on final_r1i.npz."""
"""color_r1e e5 (= color_r1d/d5_specks.py on final_r1e.npz)
color_r1d d5 (= color_r1b/b5_specks.py on final_r1e.npz; pre-merge copy work/i1_final_premerge.npz):
color_r1b b5: micro-speck merge after the conforming cuts (the 2-level eye refine leaves sub-0.01 mm2 pieces at the
lash ends): every same-colour piece < 0.05 mm2 takes the label of the neighbour it shares most edge length with
(2 passes). Red never changes. Below print resolution (0.4 mm nozzle): no design change.
in/out: final_r1b.npz (the pre-merge copy is kept as work/b1_final_premerge.npz). usage: b5_specks.py"""
import sys, json, shutil
from pathlib import Path
HB = Path(__file__).resolve().parent
sys.path.insert(0, str(HB.parent / "color_r1"))
import numpy as np, job, meshops  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
src = HB / "final_r1i.npz"; keep = HB / "work/i1_final_premerge.npz"
if True:   # r1i fix: always refresh (a stale premerge copy silently undid later edits)
    shutil.copy(src, keep)
z = dict(np.load(keep)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
A = meshops.face_areas(V, F); fa, fb, _ = meshops.face_adjacency(F, len(V))
rep = {"passes": []}
for it in range(2):
    s = L[fa] == L[fb]
    n, c = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F),) * 2), directed=False)
    ca = np.bincount(c, A, n); cl = np.zeros(n, np.int64); cl[c] = L
    small = (ca < 0.05) & (cl != job.RED)
    if not small.any():
        break
    d = ~s & small[c[fa]]                    # boundary edges of small pieces: (piece, neighbour label)
    e = ~s & small[c[fb]]
    pc = np.r_[c[fa[d]], c[fb[e]]]; nl = np.r_[L[fb[d]], L[fa[e]]]
    cnt = np.zeros((n, 4)); np.add.at(cnt, (pc, nl), 1)
    new = cnt.argmax(1)
    mv = small[c] & (cnt[c].sum(1) > 0)
    before = np.bincount(cl[small], minlength=4)
    L[mv] = new[c[mv]]
    rep["passes"].append({"pieces": int(small.sum()), "by_label": before.tolist(), "mm2": round(float(ca[small].sum()), 4)})
z["l"] = L.astype(np.uint8)
np.savez(src, **z)
json.dump(rep, open(HB / "work/g5.json", "w"), indent=1)
print(json.dumps(rep))

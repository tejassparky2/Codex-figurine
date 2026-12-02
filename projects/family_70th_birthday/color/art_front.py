"""Family 70th: the APPROVED ART decides the front colours (owner 2026-12-01: "use 2d art for front color reference").
in:  labels.npy (label.py), person.npy, art/art_face_lab.npy (scripts/art_transfer.py: mean art Lab per face seen from
     the front, after silhouette alignment + optical-flow drift correction)
out: labels_art.npy (cleanup.py reads it), ../renders/art_front_changes.png

Per person, each of their colours gets art prototypes: k-means (3) of the art Lab over faces already labelled that
colour, interior faces only (all neighbours the same colour), facing the camera.  Then every front-seen face takes
the colour whose prototype is nearest in the art (lightness at half weight: the art is shaded), when that is clearly
nearer than its current colour (distance ratio < 0.75).  Not touched: eye windows (redrawn as Pixar eyes), glasses,
grandpa's buttons/belt/buckle.
"""
import sys
from pathlib import Path

import numpy as np
from scipy.cluster.vq import kmeans2

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402

N = ["skin", "black", "white", "lblue", "silver", "brown", "red", "gold", "tan", "pink"]
OWN = {0: [0, 1, 2, 3, 4], 1: [0, 1, 2, 4, 6, 7], 2: [0, 1, 2, 8], 3: [0, 1, 2, 5, 9], 4: [0, 1, 2, 5, 6], 5: [0, 1, 2, 3, 8]}
NECK = {0: 100.0, 1: 92.0, 2: 104.0, 3: 52.0, 4: 92.0, 5: 64.0}
z = np.load(H / "printable.npz"); V, F = z["v"], z["f"].astype(np.int64)
lab = np.load(H / "labels.npy").astype(int); person = np.load(H / "person.npy").astype(int)
A = np.load(H / "art" / "art_face_lab.npy").astype(float)
seen = ~np.isnan(A[:, 0])
c = V[F].mean(1); x, y, zz = c.T
nrm, area = meshops.face_normals_areas(V, F)
fa, fb, _ = meshops.face_adjacency(F, len(V))
diff = np.zeros(len(F), bool); d = lab[fa] != lab[fb]; diff[fa[d]] = True; diff[fb[d]] = True
interior = ~diff
head = zz > np.array([NECK[p] for p in range(6)])[person]
args = (H / "views" / "eye_args.txt").read_text().split()
wins = [tuple(map(float, args[i + 1:i + 5])) for i, a in enumerate(args) if a == "--win"]
prot = np.zeros(len(F), bool)
for x0, x1, z0, z1 in wins:
    prot |= (x >= x0 - 0.5) & (x <= x1 + 0.5) & (zz >= z0 - 0.5) & (zz <= z1 + 0.5)
prot |= head & np.isin(person, [0, 1]) & (lab == 1)
prot |= head & (person == 5) & (lab == 3)
prot |= (person == 0) & ~head & (zz > 50) & np.isin(lab, [1, 4])
W = np.array([0.5, 1.0, 1.0])
# local candidates: the art may only move a border between colours already within ~2.5 mm (12 face rings),
# never bring a colour that is not there (highlights would read white, hair shadow black)
from scipy.sparse import coo_matrix
sp_ = person[fa] == person[fb]
Adj = coo_matrix((np.ones(2 * sp_.sum()), (np.r_[fa[sp_], fb[sp_]], np.r_[fb[sp_], fa[sp_]])), shape=(len(F),) * 2).tocsr()
near_ = np.zeros((len(F), 10), bool); near_[np.arange(len(F)), lab] = True
for _ in range(12):
    near_ = near_ | ((Adj @ near_.astype(np.float32)) > 0)
# colours that exist only as designed features are never candidates elsewhere
near_[(person == 0), 2] = False                       # grandpa: white = eyes only
near_[np.isin(person, [3, 4]), 1] = False             # girl, mom: black = eyes only
near_[(person == 1) & ~head, 1] = False               # grandma: black = face only
new = lab.copy()
for p, cols in OWN.items():
    mp = (person == p) & seen
    protos = {}
    for k in cols:
        s = mp & (lab == k) & interior & (nrm[:, 1] < -0.4) & ~prot
        if s.sum() < 30:
            continue
        P = A[s] * W
        kk = min(3, max(1, s.sum() // 200))
        ctr, _ = kmeans2(P, kk, minit="++", seed=1)
        protos[k] = ctr
    if len(protos) < 2:
        continue
    ks = sorted(protos)
    cand = mp & ~prot
    P = A[cand] * W
    D = np.stack([np.min(np.linalg.norm(P[:, None] - protos[k][None], axis=2), 1) for k in ks], 1)
    D[~near_[cand][:, ks]] = np.inf
    best = np.array(ks)[D.argmin(1)]
    cur = lab[cand]
    has_cur = np.isin(cur, ks)
    dcur = np.where(has_cur, D[np.arange(len(cur)), np.searchsorted(ks, np.where(has_cur, cur, ks[0]))], np.inf)
    take = (best != cur) & (D.min(1) < 0.75 * dcur)
    idx = np.flatnonzero(cand)[take]
    new[idx] = best[take]
    ch = {}
    for a_, b_ in zip(cur[take], best[take]):
        ch[(N[a_], N[b_])] = ch.get((N[a_], N[b_]), 0) + 1
    top = sorted(ch.items(), key=lambda t: -t[1])[:6]
    print(f"{['grandpa', 'grandma', 'dad', 'girl', 'mom', 'boy'][p]:8s} art changes {take.sum():7d} faces "
          f"({area[idx].sum():6.1f} mm2): " + ", ".join(f"{a}->{b} {n}" for (a, b), n in top))
np.save(H / "labels_art.npy", new.astype(np.uint8))

# picture of the changes on the front
sys.path.insert(0, str(H))
import glb_check as g  # noqa: E402
from PIL import Image  # noqa: E402
PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in
                ["DEA485", "141414", "F4F4F2", "7FB2E5", "A0A0A0", "3B2216", "C8202C", "D9A520", "C49A6C", "F08CAA"]], float)
ims = []
for L in (lab, new):
    Cv = np.zeros((len(V), 3))
    for k in range(3):
        Cv[F[:, k]] = PAL[L]
    ims.append(g.render(V, F, Cv, [0], size=2400)[0])
chg = new != lab
Cv = np.full((len(V), 3), 200.0)
for k in range(3):
    Cv[F[chg, k]] = (255, 0, 160)
ims.append(g.render(V, F, Cv, [0], size=2400)[0])
w, h = ims[0].size
out = Image.new("RGB", (w * 3, h), "white")
for i, im in enumerate(ims):
    out.paste(im, (i * w, 0))
out.save(H.parent / "renders" / "art_front_changes.png")
print("changed", chg.sum(), "faces;", f"{area[chg].sum():.0f} mm2")

"""lash_shelf.py: skin left on the SCULPTED upper-lash shelf, seen from the owner's hero view as well as the face's front.

Owner on the couple bust r3f: "Looks like skin colors on lashesh?" (hero view); fixed in r3g, and brought back in r3k by a
lash designed only in the face's front camera (the shelf sticks out of the lid, so from the hero view its skin top and
front edge hide the black band: a dashed line).  This check measures it from every view given.

Shelf = thin blades of the sculpt near each eye: faces whose inward ray leaves the mesh within THK mm (default 0.40),
connected, below the brows, that carry lash black (the method of r3g g1_shelf.py).  For each view direction (the
frame's normal = the face's front, its +-30 turns about `up`, and every --view X,Y,Z = direction TOWARDS the camera, e.g.
the hero view 0,-1,0) and each eye: mm2 of SKIN shelf faces that face the camera and are not hidden by the mesh.
FAIL when any view of any eye shows more than --max mm2 (default 0.15 = one 0.4 mm nozzle dot).  Exit 1 on FAIL.

usage: lash_shelf.py IN.npz FRAMES.json WHO [--view 0,-1,0 ...] [--max 0.15] [--thk 0.40] [--labels skin,black=0,1] [--json OUT]
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))
from qa_az import render as RD  # noqa: E402


def shelf_faces(V, F, L, eyes, up, black=1, thk=0.40, rb=3.8, upmax=2.9, em=None):
    """-> (face ids of the blades that carry black, eye index per face, EmbreeIds)."""
    C = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(n, axis=1); n /= np.maximum(2 * A, 1e-12)[:, None]
    near = np.zeros(len(F), bool); which = np.zeros(len(F), np.int64); dmin = np.full(len(F), np.inf)
    for i, e in enumerate(eyes):
        d = np.linalg.norm(C - e, axis=1); m = (d < rb) & ((C - e) @ up < upmax); near |= m; which[d < dmin] = i; dmin = np.minimum(dmin, d)
    cand = np.flatnonzero(near); em = em or RD.EmbreeIds(V, F)
    prim, dist = em.cast(C[cand] - 0.003 * n[cand], -n[cand]); thin = cand[np.where(prim >= 0, dist, np.inf) < thk]
    Ft = F[thin]; e = np.sort(np.concatenate([Ft[:, [0, 1]], Ft[:, [1, 2]], Ft[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(thin)), 3)
    key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]; a, b = fid[o][:-1][same], fid[o][1:][same]
    nc, lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(thin),) * 2), directed=False)
    blk = np.bincount(lab, weights=A[thin] * (L[thin] == black), minlength=nc); tot = np.bincount(lab, weights=A[thin], minlength=nc)
    blade = thin[((blk > 0.002) & (tot > 0.01))[lab]]
    return blade, which[blade], em, C, n, A


def check(V, F, L, fr, views=(), skin=0, black=1, thk=0.40, max_mm2=0.15):
    R, U, N = (np.asarray(fr[k], float) for k in ("right", "up", "normal")); o = np.asarray(fr["origin"], float); D = float(fr["interocular_mm"])
    eyes = [np.asarray(fr.get(f"eye_{k}_3d", o + s * 0.5 * D * R), float) for k, s in (("l", -1), ("r", 1))]
    blade, which, em, C, n, A = shelf_faces(V, F, L, eyes, U, black, thk)
    dirs = {"front": N}
    for a in (-30, 30):
        t = np.radians(a); dirs[f"front {a:+d}"] = N * np.cos(t) + np.cross(U, N) * np.sin(t)
    for i, v in enumerate(views):
        v = np.asarray(v, float); dirs[f"view {i} ({','.join(f'{x:g}' for x in v)})"] = v / np.linalg.norm(v)
    sk = blade[L[blade] == skin]; wk = which[L[blade] == skin]; rows = []; worst = 0.0
    for nm, d in dirs.items():
        f = sk[(n[sk] @ d) > 0.05]; w = wk[(n[sk] @ d) > 0.05]
        if len(f):
            prim, _ = em.cast(C[f] + 0.004 * d, np.repeat(d[None], len(f), 0)); vis = prim < 0
        else:
            vis = np.zeros(0, bool)
        ar = [round(float(A[f[vis & (w == i)]].sum()), 3) for i in (0, 1)]; worst = max(worst, *ar)
        rows.append(dict(view=nm, skin_on_shelf_mm2={"l": ar[0], "r": ar[1]}, verdict="FAIL" if max(ar) > max_mm2 else "PASS"))
    return dict(shelf_mm2=round(float(A[blade].sum()), 2), shelf_skin_mm2=round(float(A[sk].sum()), 3), rows=rows, worst_mm2=round(worst, 3),
                limit_mm2=max_mm2, verdict="FAIL" if worst > max_mm2 else "PASS")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("npz"); ap.add_argument("frames"); ap.add_argument("who")
    ap.add_argument("--view", action="append", default=[]); ap.add_argument("--max", type=float, default=0.15); ap.add_argument("--thk", type=float, default=0.40)
    ap.add_argument("--labels", default="0,1"); ap.add_argument("--json")
    a = ap.parse_args(argv); z = np.load(a.npz); fr = json.load(open(a.frames))[a.who]; sk, bk = (int(x) for x in a.labels.split(","))
    r = check(z["v"].astype(np.float64), z["f"].astype(np.int64), z["l"].astype(np.int64), fr, [[float(x) for x in v.split(",")] for v in a.view], sk, bk, a.thk, a.max)
    print(f"lash_shelf {a.npz} {a.who}: shelf {r['shelf_mm2']} mm2, skin on it {r['shelf_skin_mm2']} mm2")
    for q in r["rows"]:
        print(f"  {q['view']:<22} skin on the shelf l {q['skin_on_shelf_mm2']['l']} / r {q['skin_on_shelf_mm2']['r']} mm2  {q['verdict']}")
    print(f"  => {r['verdict']} (worst {r['worst_mm2']} mm2, limit {r['limit_mm2']})")
    if a.json:
        json.dump(r, open(a.json, "w"), indent=1)
    return 1 if r["verdict"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())

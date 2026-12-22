"""lash_membrane.py IN.npz DIR design.json OUT.npz --pal ... [--eyes a,b] : a sculpted lash COMB (thin overhanging teeth) becomes one smooth bevel (2026-12-22).
The shared form of couple_bust m1_membrane.py (owner OK 2026-12-16).  DIR = scripts/qa/spot_fix.py sheet of the eyes, design.json = the eye_cut.py design (its "upper" / "lower" lid curves).
Patch = everything painted black round the opening (the comb), its hidden tooth sides and `grow` mm of skin; the eyeball inside the opening never moves.  The patch border stays, every
vertex inside moves to the membrane (Laplace, same triangles, same labels), so the lash is afterwards PAINTED as one band with eye_cut.py.  A height-field smoother (clay_smooth.py) folds overhanging teeth inside out: not for combs."""
import argparse, json, sys
from pathlib import Path
import cv2
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix, diags, identity
from scipy.sparse.linalg import splu
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "scripts" / "qa"), str(ROOT / "scripts" / "auto")]
import npz_store  # noqa: F401,E402
import review_crops as RC  # noqa: E402
from spot_fix import PX, ray  # noqa: E402
from eye_cut import curve  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("inp"); ap.add_argument("dir"); ap.add_argument("design"); ap.add_argument("out"); ap.add_argument("--pal", required=True)
    ap.add_argument("--eyes"); ap.add_argument("--reach", type=float, default=1.4, help="mm from the lid edge that can belong to the comb"); ap.add_argument("--grow", type=float, default=.12); ap.add_argument("--depth", type=float, default=1.3); a = ap.parse_args()
    z = dict(np.load(a.inp)); names, _ = RC.hexes(a.pal); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"]; C = V[F].mean(1); K = np.load(Path(a.dir) / "points.npz"); M = json.loads((Path(a.dir) / "views.json").read_text()); J = json.loads(Path(a.design).read_text()); P = V.copy()
    for n in (a.eyes.split(",") if a.eyes else J):
        d, m = J[n], M[n]; h = m["half"]; ppm = PX / (2 * h); dv, r, u = ray(m["yaw"], m["elev"]); u = u if u[2] >= 0 else -u; at = np.array(m["at"]); fid = K[n + "_i"]; dep = (K[n + "_p"] - at) @ dv
        op = np.zeros((PX, PX), np.uint8); cv2.fillPoly(op, [np.round(np.vstack([curve(d["upper"]), curve(d["lower"])[::-1]])).astype(np.int32)], 1); op = op.astype(bool)
        blk = (fid >= 0) & (L[np.maximum(fid, 0)] == names.index("black")) & ~op & (ndi.distance_transform_edt(~op) / ppm < a.reach); zone = (ndi.distance_transform_edt(~blk) / ppm < a.grow) & ~op
        rel = C - at; x = np.round((rel @ r / h + 1) / 2 * PX - .5).astype(int); y = np.round((1 - rel @ u / h) / 2 * PX - .5).astype(int); k = np.flatnonzero((x >= 0) & (x < PX) & (y >= 0) & (y < PX)); k = k[zone[y[k], x[k]]]; k = k[np.abs((C[k] - at) @ dv - dep[y[k], x[k]]) < a.depth]
        eye = np.unique(fid[op & (fid >= 0)]); k = np.setdiff1d(k, eye); pt = np.zeros(len(F), bool); pt[k] = True
        i = np.flatnonzero(pt); Fp = F[i]; e = np.sort(np.r_[Fp[:, [0, 1]], Fp[:, [1, 2]], Fp[:, [2, 0]]], 1); f = np.tile(np.arange(len(i)), 3); q = e[:, 0] * len(V) + e[:, 1]; o = np.argsort(q); s = q[o][1:] == q[o][:-1]
        _, c = connected_components(coo_matrix((np.ones(s.sum()), (f[o][:-1][s], f[o][1:][s])), shape=(len(i),) * 2), directed=False); big = np.bincount(c) > 40; pt[i[~big[c]]] = False
        cnt = np.bincount(F.ravel(), minlength=len(V)); cb = np.bincount(F[pt].ravel(), minlength=len(V)); mov = (cb > 0) & (cb == cnt); mi, fx = np.flatnonzero(mov), np.flatnonzero(~mov)
        G = np.r_[F[pt][:, [0, 1]], F[pt][:, [1, 2]], F[pt][:, [2, 0]]]; A = coo_matrix((np.ones(2 * len(G)), (np.r_[G[:, 0], G[:, 1]], np.r_[G[:, 1], G[:, 0]])), shape=(len(V),) * 2).tocsr(); A.data[:] = 1; A = (diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A)[mi]
        P[mi] = splu((identity(len(mi)) - A[:, mi]).tocsc()).solve(A[:, fx] @ V[fx]); n0, n1 = (np.cross(X[F[pt][:, 1]] - X[F[pt][:, 0]], X[F[pt][:, 2]] - X[F[pt][:, 0]]) for X in (V, P)); mv = np.linalg.norm(P[mi] - V[mi], axis=1)
        print(f"{n}: patch {pt.sum()} faces, {np.linalg.norm(n0, axis=1).sum() / 2:.2f} -> {np.linalg.norm(n1, axis=1).sum() / 2:.2f} mm2, moved {len(mi)} vertices, median {np.median(mv):.2f}, max {mv.max():.2f} mm, faces turned from the camera {int((n0 @ dv > 0).sum())}/{int((n0 @ dv < 0).sum())} -> {int((n1 @ dv > 0).sum())}/{int((n1 @ dv < 0).sum())}")
    z["v"] = P.astype(np.float32); np.savez(a.out, **z)


if __name__ == "__main__": main()

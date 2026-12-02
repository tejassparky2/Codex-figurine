"""Family 70th, experiment E2: colour by GEOMETRIC OBJECT.  The base (printable) mesh is cut into patches along sculpted
creases (edges whose dihedral angle exceeds a threshold, concave or convex); every patch is one sculpted object or part
of one (a hair lock, a hinge block, a brow, a moustache, the forehead).  On the finished model each patch absorbs SMALL
minority colours (a skin tip on a hair lock, a skin wedge on a frame hinge, the skin wall under a brow) into its
dominant colour - but never erases a real feature (a minority larger than MAX_ABSORB mm2 or 35 % of the patch stays).
Locked: the eye drawing, glasses frames in their boxes, teeth and smile lines, grandpa's buttons.
usage: python patches.py in.npz out.npz [--deg 25] [--viz out_viz.npz]
"""
import sys
import time
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import meshops  # noqa: E402
import eyes_pixar as EP  # noqa: E402
import mouth_geo as MG  # noqa: E402
from face_geo import NAMES  # noqa: E402
from thin_lock import BOX  # noqa: E402

MAX_ABSORB = 4.0
MAX_FRAC = 0.35
PATCH_MAX = 80.0


def base_patches(deg):
    zp = np.load(H / "printable.npz"); Vb = zp["v"].astype(float); Fb = zp["f"].astype(np.int64)
    person = np.load(H / "person.npy").astype(int)
    nb, _ = meshops.face_normals_areas(Vb, Fb)
    fa, fb, _ = meshops.face_adjacency(Fb, len(Vb))
    theta = np.degrees(np.arccos(np.clip((nb[fa] * nb[fb]).sum(1), -1, 1)))
    keep = (theta < deg) & (person[fa] == person[fb])
    n, pid = connected_components(coo_matrix((np.ones(keep.sum()), (fa[keep], fb[keep])), shape=(len(Fb), len(Fb))),
                                  directed=False)
    return n, pid


def main():
    args = sys.argv[1:]
    deg, viz = 25.0, None
    if "--deg" in args:
        i = args.index("--deg"); deg = float(args[i + 1]); args = args[:i] + args[i + 2:]
    if "--viz" in args:
        i = args.index("--viz"); viz = args[i + 1]; args = args[:i] + args[i + 2:]
    src, dst = args[0], args[1]
    t0 = time.time()
    n, pid_b = base_patches(deg)
    z = np.load(src)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    L = np.asarray(z["l"]).astype(int); par = np.asarray(z["parent"])
    person = np.load(H / "person.npy").astype(int)[par]
    nrm, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    pid = pid_b[par]
    if viz:
        np.savez(viz, v=V, f=F.astype(np.int32), l=(pid * 7919 % 10).astype(np.uint8), parent=par)
    lock = np.zeros(len(F), bool)
    for _nm, (ex, ez), (hx, hz), _ in EP.EYES:
        lock |= (np.abs(c[:, 0] - ex) < hx + 0.3) & (np.abs(c[:, 2] - ez) < hz + 0.3)
    for p, (x0, x1, z0, z1) in MG.MOUTHBOX.items():
        lock |= (person == p) & np.isin(L, [1, 2]) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    lock |= (person == 0) & (L == 1) & (c[:, 2] < 92) & (c[:, 2] > 60)
    pa = np.bincount(pid, weights=area, minlength=n)
    la = coo_matrix((area, (pid, L)), shape=(n, 10)).toarray()           # area per patch per colour
    dom = la.argmax(1)
    cand = (pa < PATCH_MAX) & (pa > 0.2)
    # a face changes when its patch is a candidate, its colour is a small minority there, and it is not locked
    mino = la[pid, L]
    ch = cand[pid] & (L != dom[pid]) & (mino < MAX_ABSORB) & (mino < MAX_FRAC * pa[pid]) & ~lock
    # frames: inside a glasses box only frame colour may be absorbed INTO (never repaint the frame itself)
    for p, (x0, x1, y0, y1, z0, z1, fc) in BOX.items():
        inb = (person == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
        ch &= ~(inb & (L == fc))
    L2 = L.copy(); L2[ch] = dom[pid[ch]]
    print(f"patches at {deg} deg: {n:,} on the base mesh | candidates {int(cand.sum()):,} | absorbed {int(ch.sum()):,} faces, "
          f"{area[ch].sum():.1f} mm2 | " + ", ".join(f"{NAMES[p]} {area[ch & (person == p)].sum():.1f}" for p in range(6))
          + f" ({time.time() - t0:.0f}s)")
    np.savez(dst, v=V, f=F.astype(np.int32), l=L2.astype(np.uint8), parent=par)


if __name__ == "__main__":
    main()

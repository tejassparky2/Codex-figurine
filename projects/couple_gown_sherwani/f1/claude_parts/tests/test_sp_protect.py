"""sp_protect --mode edge: the lock grows along mesh edges only and covers the whole small feature (ChatGPT review
2026-12-05).  Fixture: two flat grids 0.3 mm apart (a sleeve resting on the dress), not joined by any edge.  On the
top grid a 1 x 1 mm gold patch, half of which the small-parts painter flipped (changed), half already gold.
  - edge mode: the already-gold half is locked too; NOTHING on the bottom grid is locked
  - centroid mode (old): the bottom grid under the patch IS locked (the bug), the already-gold half is not.
run: python tests/test_sp_protect.py"""
import sys, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sp_protect


def grid(n, h, z):
    xs = np.arange(n + 1) * h
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    V = np.c_[X.ravel(), Y.ravel(), np.full(X.size, z)]
    i = lambda a, b: a * (n + 1) + b
    F = []
    for a in range(n):
        for b in range(n):
            F += [[i(a, b), i(a + 1, b), i(a + 1, b + 1)], [i(a, b), i(a + 1, b + 1), i(a, b + 1)]]
    return V, np.array(F)


def build():
    V1, F1 = grid(40, 0.1, 0.3)          # top: 4 x 4 mm, 0.1 mm cells
    V2, F2 = grid(40, 0.1, 0.0)          # bottom, 0.3 mm below, no shared vertex
    V = np.r_[V1, V2]; F = np.r_[F1, F2 + len(V1)]
    C = V[F].mean(1)
    top = np.arange(len(F)) < len(F1)
    patch = top & (abs(C[:, 0] - 2) < 0.5) & (abs(C[:, 1] - 2) < 0.5)
    pre = np.zeros(len(F), np.int16); pre[patch & (C[:, 0] >= 2)] = 3      # right half already gold
    post = pre.copy(); post[patch] = 3                                      # painter makes the whole patch gold
    return V, F, pre, post, top, patch, C


def run(mode):
    V, F, pre, post, top, patch, C = build()
    d = Path(tempfile.mkdtemp())
    np.savez(d / "pre.npz", v=V, f=F, l=pre); np.savez(d / "post.npz", v=V, f=F, l=post)
    sp_protect.main([str(d / "pre.npz"), str(d / "post.npz"), str(d / "m.npy"), "--grow", "0.6", "--mode", mode])
    return np.load(d / "m.npy"), top, patch, pre, C


def main():
    bad = []
    m, top, patch, pre, C = run("edge")
    already = patch & (pre == 3)
    if not m[already].all(): bad.append(f"edge: {int((~m[already]).sum())} already-gold patch faces not locked")
    if m[~top].any(): bad.append(f"edge: {int(m[~top].sum())} faces locked on the touching surface 0.3 mm below")
    dq = np.linalg.norm(np.maximum(abs(C[:, :2] - 2) - 0.5, 0), axis=1)   # distance to the square patch
    ring = top & ~patch & (dq < 0.4)
    far = top & (dq > 1.0)
    if m[far].any(): bad.append(f"edge: {int(m[far].sum())} faces locked > 1 mm from the patch")
    if not m[ring].all(): bad.append("edge: the 0.6 mm grow along the surface did not reach 0.4 mm round the patch")
    mc, *_ = run("centroid")
    print(f"centroid (old) locks {int(mc[~top].sum())} faces on the touching surface, edge locks {int(m[~top].sum())}")
    if not mc[~top].any(): bad.append("fixture too weak: the old rule should leak to the bottom grid")
    for b in bad: print("FAIL", b)
    print(f"{4 - len([b for b in bad if b.startswith('edge')])}/4 edge checks passed" + ("" if bad else ", fixture reproduces the old leak"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

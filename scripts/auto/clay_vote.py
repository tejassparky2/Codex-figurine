"""clay_vote.py: one colour per SCULPTED part (experimental, reusable).

Owner: "The ART decides which colour each sculpted part gets; the CLAY decides every edge."
Where Tripo sculpted a part (a Pixar iris disc, pupil, catchlight bump, a tooth row, a bead, a button) the clay lines
(scripts/qa/clay_lines.py) close round it.  This tool splits the surface into the pieces between clay lines and gives
each small piece ONE colour: the colour most of its area already has.  A texture-coloured iris with skin patches and
holes becomes one clean disc; its edge is the clay line.  Pieces that are large (skin, hair, cloth), nearly evenly
mixed, or protected are left alone, so flat painted features (a brow on smooth skin, a bindi) are never voted away.

usage: python scripts/auto/clay_vote.py IN.npz OUT.npz [--zone x0,x1,y0,y1,z0,z1] [--kb 0.8] [--sigma 0.12]
       [--max-mm2 40] [--min-mm2 0.15] [--share 0.65] [--no-protect] [--report J.json]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
sys.path.insert(0, str(ROOT / "scripts" / "auto"))


def pieces(P, sigma=0.12, kb=0.8):
    """faces -> piece id; a piece = faces connected without crossing a clay line (|curvature| > kb 1/mm)."""
    import clay_lines as CL
    kf, ke, E = CL.curvature(P, sigma)
    ok = np.abs(ke) < kb
    # a face ON a line (strong curvature itself) is its own thin piece: it must not glue two parts together
    on = np.abs(kf) > kb
    ok &= ~on[E["fa"]] & ~on[E["fb"]]
    n = len(P.F)
    nc, comp = connected_components(sparse.coo_matrix((np.ones(ok.sum()), (E["fa"][ok], E["fb"][ok])), shape=(n, n)), directed=False)
    return comp, nc, on


def vote(P, free, sigma=0.12, kb=0.8, max_mm2=40.0, min_mm2=0.15, share=0.65, log=print):
    comp, nc, on = pieces(P, sigma, kb)
    K = int(P.L.max()) + 1
    A = np.zeros((nc, K)); np.add.at(A, (comp, P.L), P.area)
    tot = A.sum(1); top = A.argmax(1); sh = A.max(1) / np.maximum(tot, 1e-12)
    locked = np.zeros(nc, bool); np.logical_or.at(locked, comp, ~free)
    good = (tot >= min_mm2) & (tot <= max_mm2) & (sh >= share) & (sh < 1.0) & ~locked
    L = P.L.copy()
    m = good[comp] & ~on
    L[m] = top[comp[m]]
    ch = L != P.L
    rep = dict(pieces=int(nc), voted=int(good.sum()), changed_mm2=round(float(P.area[ch].sum()), 2),
               list=[dict(area_mm2=round(float(tot[k]), 2), to=int(top[k]), share=round(float(sh[k]), 2),
                          at=[round(float(x), 2) for x in P.cent[comp == k].mean(0)]) for k in np.flatnonzero(good)[:200]])
    log(f"  clay_vote: {nc} clay pieces, {int(good.sum())} made one colour, {rep['changed_mm2']} mm2 changed")
    return L, rep


def vote_region(V, F, L, free, margin=1.0, **kw):
    import clay_lines as CL
    from qa_az.core import Part
    idx = np.flatnonzero(free)
    if not len(idx):
        return L.copy(), {}
    P = Part(V, F, L)
    Q, box = CL.crop(P, P.cent[idx].min(0) - margin, P.cent[idx].max(0) + margin)
    # pieces cut by the crop rim are not whole: lock them
    out = np.ones(len(F), bool); out[box] = False
    rim_v = np.zeros(len(V), bool); rim_v[F[out].ravel()] = True
    fq = free[box] & ~rim_v[F[box]].any(1)
    Lq, rep = vote(Q, fq, **kw)
    res = L.copy(); res[box] = Lq
    return res, rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--zone")
    ap.add_argument("--kb", type=float, default=0.8); ap.add_argument("--sigma", type=float, default=0.12)
    ap.add_argument("--max-mm2", type=float, default=40.0); ap.add_argument("--min-mm2", type=float, default=0.15)
    ap.add_argument("--share", type=float, default=0.65); ap.add_argument("--no-protect", action="store_true"); ap.add_argument("--report")
    a = ap.parse_args(argv)
    t0 = time.time()
    z = dict(np.load(a.inp))
    V, F, L = z["v"].astype(np.float64), z["f"].astype(np.int64), z["l"].astype(np.int64)
    cent = V[F].mean(1)
    free = np.ones(len(F), bool)
    if "protect" in z and not a.no_protect:
        free &= ~z["protect"].astype(bool)
    if a.zone:
        q = np.array([float(x) for x in a.zone.split(",")]).reshape(3, 2)
        free &= ((cent >= q[:, 0]) & (cent <= q[:, 1])).all(1)
    L2, rep = vote_region(V, F, L, free, sigma=a.sigma, kb=a.kb, max_mm2=a.max_mm2, min_mm2=a.min_mm2, share=a.share)
    z["l"] = L2.astype(z["l"].dtype)
    np.savez(a.out, **z)
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1))
    print(f"{a.out}: {int((L2 != L).sum())} faces changed, {time.time() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())

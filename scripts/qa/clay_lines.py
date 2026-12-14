"""clay_lines.py: where the CLAY itself has a line, at the scale the eye sees it (reusable, colour-free).

A sculpted edge on a Tripo figurine (the step at the hairline, the foot of a brow pad, a lid fold) is soft: it is spread
over many 0.03-0.05 mm triangles, so the angle between two neighbouring triangles is small and misses it.  Here the
face normals are first smoothed on the surface (heat equation, sigma mm), then the bending is measured:
    kappa(edge) = (N_b - N_a) . (c_b - c_a) / |c_b - c_a|^2      [1/mm]   > 0 ridge (convex), < 0 valley (concave)
    curvature(P, sigma) -> kappa per face (edge-length weighted), kappa per edge
A VALLEY line is the foot of a raised part: where its colour should end (owner: "the CLAY decides every edge").

usage: python scripts/qa/clay_lines.py MESH.npz OUT.npz [--sigma 0.12] [--zone x0,x1,y0,y1,z0,z1]   (writes kappa per face)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy import sparse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))


def smooth_normals(P, E, sigma):
    import speed
    fa, fb = E["fa"], E["fb"]
    el = np.linalg.norm(P.V[E["e"][:, 0]] - P.V[E["e"][:, 1]], axis=1)
    dc = np.linalg.norm(P.cent[fa] - P.cent[fb], axis=1) + 1e-9
    w = el / dc
    n = len(P.F)
    Lap = sparse.coo_matrix((np.r_[w, w, -w, -w], (np.r_[fa, fb, fa, fb], np.r_[fa, fb, fb, fa])), shape=(n, n)).tocsr()
    M = (sparse.diags(P.area + 1e-12) + (sigma ** 2 / 2.0) * Lap).tocsr()
    N = np.stack([np.asarray(speed.solve_spd(M, P.area * P.normal[:, k], x0=P.normal[:, k], maxiter=120, rtol=1e-4)) for k in range(3)], 1)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def curvature(P, sigma=0.12, E=None):
    """-> kappa per face, kappa per edge, edges dict.  1/mm; valley < 0 < ridge."""
    E = E or P.edges()
    fa, fb = E["fa"], E["fb"]
    N = smooth_normals(P, E, sigma)
    d = P.cent[fb] - P.cent[fa]
    ke = np.einsum("ij,ij->i", N[fb] - N[fa], d) / (np.einsum("ij,ij->i", d, d) + 1e-12)
    el = np.linalg.norm(P.V[E["e"][:, 0]] - P.V[E["e"][:, 1]], axis=1)
    num = np.zeros(len(P.F)); den = np.zeros(len(P.F))
    for f in (fa, fb):
        np.add.at(num, f, ke * el); np.add.at(den, f, el)
    return num / (den + 1e-12), ke, E


def crop(P, lo, hi):
    """sub-mesh of the faces whose centre is in the box -> Part, face index into P"""
    from qa_az.core import Part
    box = np.flatnonzero(((P.cent >= lo) & (P.cent <= hi)).all(1))
    vid, inv = np.unique(P.F[box].ravel(), return_inverse=True)
    return Part(P.V[vid], inv.reshape(-1, 3), P.L[box]), box


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh"); ap.add_argument("out"); ap.add_argument("--sigma", type=float, default=0.12); ap.add_argument("--zone")
    a = ap.parse_args(argv)
    import clay_parts as CP
    P = CP.load_part(a.mesh)
    k = np.zeros(len(P.F), np.float32)
    if a.zone:
        q = np.array([float(x) for x in a.zone.split(",")]).reshape(3, 2)
        Q, box = crop(P, q[:, 0], q[:, 1]); k[box] = curvature(Q, a.sigma)[0]
    else:
        k[:] = curvature(P, a.sigma)[0]
    np.savez(a.out, kappa=k)
    print(f"{a.out}: valley p1 {np.percentile(k, 1):.2f}, ridge p99 {np.percentile(k, 99):.2f} 1/mm")
    return 0


if __name__ == "__main__":
    sys.exit(main())

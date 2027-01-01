"""hidden_solve.py IN.npz OUT.npz --pal ... [--mu 2.0] [--min .03] [--full 6] [--keep white,silver,red] : paint in HIDDEN places follows the clay, not the texture (2026-01-01, family bust).
Tripo invents the colour where no picture shows it (under curls, inside collars, behind hands): skin inside the hair, a pale collar lining, ragged borders 0.3-2 mm beside the fold.  auto_review.py found 30 such
spots on one model; naming each by hand would take an evening.  Here every triangle is looked at from 24 outside directions (ray test).  What is seen from many directions keeps its colour; what is seen from few pays
almost nothing for changing, so its border falls into the sculpted fold (same solver and same fold price as tex_cut.py, all colours together).  Designed parts (`protect`, --keep colours) never move.
Afterwards: LOOK (qa/before_after.py or auto_review.py), then edge_finish.py."""
import argparse, sys, time; from pathlib import Path; import numpy as np
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / "scripts"), str(R), str(R / "scripts" / "qa"), str(R / "scripts" / "auto")]
import npz_store, review_crops as RC, clay_lines as CL; from clay_snap import edge_price; from qa_az.core import Part; from tex_cut import expand, crumbs  # noqa: F401


def openness(V, F, C, N, step=4):
    """how many of 24 outside directions (12 round, 0 and 30 degrees up) see each triangle"""
    from embreex import rtcore_scene; from embreex.mesh_construction import TriangleMesh; from scipy.spatial import cKDTree
    sc = rtcore_scene.EmbreeScene(); TriangleMesh(sc, V[F].astype(np.float32)); i = np.arange(0, len(F), step); n = np.zeros(len(i), np.float32); o = (C[i] + .02 * N[i]).astype(np.float32)
    for e in (0, 30):
        for y in range(0, 360, 30):
            a, b = np.radians([y, e]); d = np.array([-np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)], np.float32); k = np.flatnonzero(N[i] @ d > .1)
            n[k] += sc.run(o[k], np.repeat(d[None], len(k), 0), query="OCCLUDED") < 0
    return n[cKDTree(C[i]).query(C, workers=-1)[1]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--pal", required=True); ap.add_argument("--mu", type=float, default=2.); ap.add_argument("--min", type=float, default=.03)
    ap.add_argument("--full", type=float, default=6.); ap.add_argument("--keep", default="white,silver,red"); ap.add_argument("--small", type=float, default=.5); a = ap.parse_args(); t = time.time()
    z = dict(np.load(a.inp)); names, _ = RC.hexes(a.pal); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int); P = Part(V, F, L); C = P.cent; N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)
    o = openness(V, F, C, N); print(f"seen from: none {(P.area[o == 0]).sum():.0f} mm2, 1-3 {(P.area[(o > 0) & (o < 4)]).sum():.0f}, more {(P.area[o >= 4]).sum():.0f} | {time.time() - t:.0f} s", flush=True)
    _, ke, E = CL.curvature(P, .12); fa, fb = E["fa"], E["fb"]; el = np.linalg.norm(V[E["e"][:, 0]] - V[E["e"][:, 1]], axis=1); w = a.mu * el * edge_price(ke); print(f"clay read | {time.time() - t:.0f} s", flush=True)
    K = len(names); U = np.repeat(np.clip(o / a.full, a.min, 1)[:, None], K, 1); U[np.arange(len(F)), L] = 0; fix = np.isin(L, [names.index(k) for k in a.keep.split(",") if k in names]); fix &= o >= 2; fix |= z["protect"].astype(bool) if "protect" in z else False;      # a pale stain in a slot nobody sees is not a designed white
    U[fix] *= 1e6 / np.maximum(np.clip(o[fix] / a.full, a.min, 1), 1e-9)[:, None]
    for k in a.keep.split(","): U[~fix, names.index(k)] += 1e3                  # designed colours do not grow either
    M = expand(U, P.area, fa, fb, w, L.copy(), 2); M = np.where(fix, L, crumbs(M, P.area, fa, fb, el, a.small)); ch = M != L
    for i in range(K):
        for j in range(K):
            s = P.area[(L == i) & (M == j) & ch].sum()
            if s > .5: print(f"  {names[i]} -> {names[j]}: {s:.1f} mm2")
    b0, b1 = L[fa] != L[fb], M[fa] != M[fb]; print(f"{ch.sum()} triangles, {P.area[ch].sum():.1f} mm2 | borders {el[b0].sum():.0f} -> {el[b1].sum():.0f} mm, in a fold {el[b0 & (ke < -.6)].sum() / el[b0].sum():.0%} -> {el[b1 & (ke < -.6)].sum() / el[b1].sum():.0%} | {time.time() - t:.0f} s")
    z["l"] = M.astype(z["l"].dtype); np.savez(a.out, **z)


if __name__ == "__main__": main()

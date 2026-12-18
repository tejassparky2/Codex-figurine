"""joint_path.py A.npz B.npz [--clear .12] [--out path.json] : can two glued parts really be put together by hand?  (owner 2026-12-18, saree couple: "glue part also if I try to fit one another not fitting")
glue_fit.py tests the parts AT REST; this tests the WAY IN.  A = distance field on a fine grid, B = its surface points; B is pulled 40 mm out of its seat in small steps in every direction and the deepest bite is kept (bites are measured up to 6 mm).
Memory-safe since 2026-12-18 (the grandma|dad run took 12.9 GB and froze the PC): slabs, --max-gb (default 5), and a guard that quits when free RAM < 1.5 GB.
Reports the best way out, and exactly which surface of B hooks A (place, depth).  FAIL = nothing slides free: relieve the hooks with joint_relief.py before any READY file."""
import argparse, json, sys, time, numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]


def rot(w):
    a = np.linalg.norm(w)
    if a < 1e-12: return np.eye(3)
    k = w / a; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


GUARD_GB = 1.5      # the test stops itself when the PC has less free memory than this (owner 2026-12-18: the PC froze, 12.9 GB)


def guard(min_gb=None):
    """watchdog: exit at once (code 3) when free RAM falls under GUARD_GB, before Windows starts swapping"""
    import os, threading, psutil
    lim = (min_gb or GUARD_GB) * 2 ** 30
    def w():
        while True:
            if psutil.virtual_memory().available < lim:
                print("STOPPED: free memory under %.1f GB, the test quit so the PC stays usable" % (lim / 2 ** 30), flush=True); os._exit(3)
            time.sleep(.5)
    threading.Thread(target=w, daemon=True).start()


class Field:
    """signed distance to a closed mesh on a grid (mm, + inside), clamped to +-band.
    Memory-safe (2026-12-18): the distance transform runs in z slabs (each slab + band of overlap, exact up to band),
    the grid gets coarser when it would not fit in max_gb, the GPU is used only when its free memory allows."""
    def __init__(s, V, F, lo, hi, h=.25, band=6., max_gb=3.):
        import embreex, trimesh, psutil
        from scipy import ndimage as ndi
        s.lo = np.asarray(lo, float); ext = np.asarray(hi) - s.lo
        avail = psutil.virtual_memory().available / 2 ** 30 - GUARD_GB - .5; bud = max(.5, min(max_gb, avail)) * 2 ** 30
        while True:                                   # fixed cost ~7 B a cell (inside 1, parity 1+1, field 4) must stay under 60 % of the budget
            n = np.ceil(ext / h).astype(int) + 1
            if n.prod() * 7 <= .6 * bud: break
            h2 = h * (n.prod() * 7 / (.6 * bud)) ** (1 / 3) * 1.02; print("grid %.2f -> %.2f mm to fit %.1f GB" % (h, h2, bud / 2 ** 30)); h = h2
        s.h = h; T = trimesh.Trimesh(V, F, process=False); I = T.ray
        # inside test: parity of crossings along x rays
        Y, Z = np.meshgrid(np.arange(n[1]), np.arange(n[2]), indexing="ij"); o = np.stack([np.full(Y.size, V[:, 0].min() - 5), s.lo[1] + Y.ravel() * h + .013, s.lo[2] + Z.ravel() * h + .017], 1); P, r, _ = I.intersects_location(o, np.tile([1., 0, 0], (len(o), 1)), multiple_hits=True); del o, Y, Z
        x = ((P[:, 0] - s.lo[0]) / h); i = np.clip(np.ceil(x).astype(int), 0, n[0]); c = np.zeros((n[0] + 1, n[1] * n[2]), np.uint8); np.add.at(c, (i, r), 1); del P, r, x, i
        c &= 1; np.bitwise_xor.accumulate(c, axis=0, out=c); ins = c[:-1].view(bool).reshape(n[0], n[1], n[2]); del c
        m = int(np.ceil(band / h)) + 1; per = n[0] * n[1]       # cells in one z layer
        try:
            import cupy as cp; from cupyx.scipy import ndimage as ci; free = cp.cuda.Device().mem_info[0]; gl = int((free - 6e8) / 40 / per)
        except Exception: cp = None; gl = 0
        cl = int((bud - n.prod() * 7) / 64 / per)               # scipy edt peaks ~60 B a cell
        L = max(1, max(gl, cl) - 2 * m); s.g = np.empty(tuple(n), "f4"); done = 0; gpu = cp is not None and gl > 2 * m + 1
        for z0 in range(0, n[2], L):
            a, b = max(0, z0 - m), min(n[2], z0 + L + m); sl = np.ascontiguousarray(ins[:, :, a:b])
            if gpu:
                try:
                    q = cp.asarray(sl); d = ci.distance_transform_edt(q, float64_distances=False) - ci.distance_transform_edt(~q, float64_distances=False); d = cp.asnumpy(d); del q; cp.get_default_memory_pool().free_all_blocks()
                except Exception as e: print("edt slab on the CPU:", type(e).__name__); gpu = False; cp.get_default_memory_pool().free_all_blocks()
            if not gpu: d = ndi.distance_transform_edt(sl).astype("f4"); d -= ndi.distance_transform_edt(~sl).astype("f4")
            s.g[:, :, z0:min(n[2], z0 + L)] = d[:, :, z0 - a:z0 - a + min(L, n[2] - z0)]; del d, sl; done += 1
        del ins
        s.g *= h; s.g += np.where(s.g > 0, -h / 2, h / 2).astype("f4"); np.clip(s.g, -band, band, out=s.g)
        print("field %d x %d x %d = %.0f M cells at %.2f mm, %d slabs on the %s" % (*n, n.prod() / 1e6, h, done, "GPU" if gpu else "CPU"))
        s.cp = None
        if cp is not None:
            try:
                if cp.cuda.Device().mem_info[0] > s.g.nbytes * 1.5 + 4e8: s.cp = cp; s.G = cp.asarray(s.g)
            except Exception: s.cp = None
    def __call__(s, P):
        if s.cp is not None:
            from cupyx.scipy.ndimage import map_coordinates as mc; q = ((s.cp.asarray(P) - s.cp.asarray(s.lo)) / s.h).T; return s.cp.asnumpy(mc(s.G, q.astype("f4"), order=1, cval=-99))
        from scipy.ndimage import map_coordinates as mc; return mc(s.g, ((P - s.lo) / s.h).T, order=1, cval=-99)


def vec(el, az): e, z = np.radians([el, az]); return np.array([np.cos(e) * np.sin(z), -np.cos(e) * np.cos(z), np.sin(e)])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("a"); ap.add_argument("b", help="the part that is moved; needs v,f (l, cap optional)"); ap.add_argument("--out", help="prefix: OUT.json + OUT_mark.npz (what must go, pink = label 7)"); ap.add_argument("--h", type=float, default=.15); ap.add_argument("--tol", type=float, default=.12, help="bite allowed, mm"); ap.add_argument("--step", type=int, default=12); ap.add_argument("--dir", help="el,az: only this way in"); ap.add_argument("--max-gb", type=float, default=5., help="memory for the distance field; the grid gets coarser to fit"); a = ap.parse_args(); guard(); t = time.time(); Z = [np.load(p) for p in (a.a, a.b)]; V, F = Z[0]["v"].astype(float), Z[0]["f"].astype(np.int64); W, H = Z[1]["v"].astype(float), Z[1]["f"].astype(np.int64)
    lo = np.maximum(V.min(0), W.min(0)) - 12; hi = np.minimum(V.max(0), W.max(0)) + 12; S = Field(V, F, lo, hi, a.h, max_gb=a.max_gb); P = W[H].mean(1); A = np.linalg.norm(np.cross(W[H[:, 1]] - W[H[:, 0]], W[H[:, 2]] - W[H[:, 0]]), axis=1) / 2; near = np.flatnonzero(((P > lo) & (P < hi)).all(1)); rng = np.random.default_rng(1); sm = rng.choice(near, min(150000, len(near)), replace=False); st = np.r_[np.arange(.4, 4, .4), np.arange(4, 9, .8), 10, 13, 17, 22, 30, 40]
    rest = S(P[near]); print("at rest: deepest bite %.2f mm, %.2f mm2 deeper than %.2f" % (rest.max(), A[near][rest > a.tol].sum(), a.tol)); r = []
    for el in range(-84, 85, a.step):
        for az in range(0, 360, a.step):
            d = vec(el, az); m = 0
            for s in st:
                m = max(m, float(np.sort(S(P[sm] + d * s))[-8]))
                if m > 3: break
            r.append((m, el, az))
    r.sort(); print("ways out, worst bite mm (elev, azimuth; 0 = to the viewer, 90 = +x):", [(round(x[0], 2), x[1], x[2]) for x in r[:8]]); fr = [x for x in r if x[0] <= a.tol]; print("free directions:", len(fr))
    b = tuple(float(q) for q in a.dir.split(",")) if a.dir else (r[0][1:] if not fr else tuple(sorted(fr, key=lambda x: -sum(np.dot(vec(*x[1:]), vec(*y[1:])) > .95 for y in fr))[0][1:])); d = vec(*b); m = np.zeros(len(near), "f4")
    for s in np.r_[0, st]: m = np.maximum(m, S(P[near] + d * s))
    D = np.zeros(len(P), "f4"); D[near] = m; k = np.flatnonzero(D > a.tol); cap = Z[1]["cap"].astype(bool) if "cap" in Z[1].files else np.zeros(len(P), bool); z = []; print("way out", b, d.round(3), "| must go: %.1f mm2, deepest %.2f mm, on glue face %.1f mm2" % (A[k].sum(), m.max(), A[k][cap[k]].sum()))
    if len(k):
        from scipy.cluster.hierarchy import fclusterdata
        w = k[rng.choice(len(k), min(4000, len(k)), replace=False)]; c = fclusterdata(P[w], 1.5, "distance") if len(w) > 1 else np.ones(len(w), int)
        for j in np.argsort(-np.bincount(c))[:12]:
            q = w[c == j]
            if len(q): z.append(dict(centre=P[q].mean(0).round(1).tolist(), lo=P[q].min(0).round(1).tolist(), hi=P[q].max(0).round(1).tolist(), depth=round(float(D[q].max()), 2), glue=round(float(cap[q].mean()), 2))); print("   ", z[-1])
    R = "PASS" if D.max() <= a.tol or A[k].sum() < .5 else "FAIL"; print(R, round(time.time() - t, 1), "s")
    if a.out:
        json.dump(dict(direction=d.tolist(), elev_az=b, worst=float(m.max()), must_go_mm2=float(A[k].sum()), zones=z, free=len(fr), result=R), open(a.out + ".json", "w"), indent=1); L = np.where(cap, 6, Z[1]["l"].astype(int) if "l" in Z[1].files else 0); L[k] = 7; np.savez(a.out + "_mark.npz", v=W, f=H, l=L)
    sys.exit(R != "PASS")


if __name__ == "__main__": main()

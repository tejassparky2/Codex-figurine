"""strong_ankles.py PART.3mf|PART.npz OUT.npz [--target 120] [--max-back 4] [--top Z] [--tilt-x DEG] [--walls 3 --infill .1] : make thin ankles strong, front unchanged.

Why (owner 2026-12-24, kurta boy delivered with a leg off at the ankle): scripts/qa/ship_strength.py gives the shock in g that snaps the legs.  Below the target this
step pulls the BACK of each shoe, ankle and lower trouser leg backwards (the front half does not move, nothing gets wider seen from the front) and says which
height range to print with 100 % infill.  Same triangles, same paint: only points move, so no new colour edges.
The figure must stand upright and face -y.  Look at the side and the back afterwards: the leg gets deeper there by --back mm."""
import argparse, sys
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "qa")]
import fragile_gate as FG, ship_strength as SS
from scipy.ndimage import gaussian_filter1d, label

smooth = lambda t: (lambda u: u * u * (3 - 2 * u))(np.clip(t, 0, 1))


def legs(V, top):
    """x range of every leg at the ankles, from the points between 5 mm and top"""
    z = V[:, 2] - V[:, 2].min(); x = V[(z > 5) & (z < top * .7), 0]; lo = x.min(); h, _ = np.histogram(x, np.arange(lo - .25, x.max() + .5, .25)); L, n = label(h > 0)
    out = [(lo - .25 + .25 * np.flatnonzero(L == i)[0], lo + .25 * np.flatnonzero(L == i)[-1]) for i in range(1, n + 1)]
    return [r for r in out if r[1] - r[0] > 3]


def pull(V, back, top):
    z = V[:, 2] - V[:, 2].min(); W = V.copy(); R = legs(V, top); mid = [-1e9] + [(a[1] + b[0]) / 2 for a, b in zip(R, R[1:])] + [1e9]; zz = np.arange(0, top + .5, .5)
    for a, b in zip(mid, mid[1:]):
        m = (V[:, 0] >= a) & (V[:, 0] < b) & (z <= top); f = np.full(len(zz), np.nan); r = f.copy(); k = np.clip((z[m] / .5).round().astype(int), 0, len(zz) - 1); y = V[m, 1]
        for i in range(len(zz)):
            q = y[k == i]
            if len(q) > 4: f[i], r[i] = q.min(), q.max()
        ok = np.isfinite(f); f = np.interp(zz, zz[ok], f[ok]); r = np.interp(zz, zz[ok], r[ok]); f, r = gaussian_filter1d(f, 3), gaussian_filter1d(r, 3)
        F, Rr = np.interp(z[m], zz, f), np.interp(z[m], zz, r); dep = np.minimum(Rr - F, 11.0)                 # a long shoe: only its heel end moves
        W[m, 1] = y + back * smooth((y - (Rr - .75 * dep)) / (.75 * dep)) * (1 - smooth((z[m] - .55 * top) / (.45 * top)))
    return W


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("src"); p.add_argument("out"); p.add_argument("--target", type=float, default=SS.MIN_G); p.add_argument("--max-back", type=float, default=4.0)
    p.add_argument("--top", type=float, default=24.0, help="the pull fades out up to this height (stay under a skirt hem)"); p.add_argument("--tilt-x", type=float, default=0.0); p.add_argument("--walls", type=int, default=3); p.add_argument("--infill", type=float, default=.1); a = p.parse_args()
    w, d, bands = SS.solid_ranges(a.src); w = w or a.walls; d = a.infill if d is None else d; V, F, L, _ = FG.load_model(a.src); V = FG.tilt_x(V, -a.tilt_x) if a.tilt_x else V; H = np.ptp(V[:, 2])
    low = lambda U, b: [r for r in SS.measure(U, F, w, .42, d, b)[0] if r["z"] < .35 * H]; g = lambda U, b: min(low(U, b), key=lambda r: r["g"])
    rows = low(V, bands); r = min(rows, key=lambda r: r["g"]); weak = [q["z"] for q in rows if q["g"] < 1.1 * a.target]; hi = max(weak + [a.top]) + 2      # solid as far up as the legs are weak, under the skirt too
    print(f"now: {r['g']:.0f} g at {r['z']} mm, section {r['area']} mm2"); full = bands + [(3.0, round(hi, 1))]; U = V; back = 0.0; r = g(V, full); print(f"solid inside from 3 to {hi:.0f} mm: {r['g']:.0f} g")
    while r["g"] < a.target and back < a.max_back:
        back = min(a.max_back, back + .75); U = pull(V, back, a.top); r = g(U, full); print(f"+ {back:.1f} mm deeper at the back: {r['g']:.0f} g at {r['z']} mm, section {r['area']} mm2")
    n0 = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n1 = np.cross(U[F[:, 1]] - U[F[:, 0]], U[F[:, 2]] - U[F[:, 0]]); moved = np.abs(U - V).max(1) > 1e-6
    print(f"points moved {moved.sum()}, triangles turned over {int(((n0 * n1).sum(1) < 0).sum())}, height and width unchanged: {np.allclose(U[:, [0, 2]], V[:, [0, 2]])}")
    np.savez_compressed(a.out, v=U, f=F, l=L, back=back, solid=np.array(full)); ok = r["g"] >= a.target; print("RESULT:", "PASS" if ok else "FAIL: still too weak, widen the trouser hem or print the leg tilted"); return 0 if ok else 1


if __name__ == "__main__": sys.exit(main())

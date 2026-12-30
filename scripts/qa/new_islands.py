"""new_islands.py plate_1.gcode [--box x0,x1,y0,y1 --off ox,oy] [--min 1.0] : model lines that start in the AIR: every patch of a layer (mm2, line width .42) with neither model nor support within reach in the layer(s) under it.
Run after a support was blocked: what loses its support must still have something to stand on. (scarf lady's biscuit, 2026-12-23)"""
import argparse, sys, numpy as np; from pathlib import Path; from scipy import ndimage as ndi; sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import fast3mf
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("gcode"); ap.add_argument("--min", type=float, default=1.0); ap.add_argument("--gap", type=float, default=.55, help="height below that still counts as standing on something (support gap), mm"); a = ap.parse_args()
q = Path(a.gcode).read_bytes()
if b"\n; FEATURE: " in q:      # a Bambu G-code: same lines, other names
    import tempfile, os; t = Path(tempfile.gettempdir()) / f"islands_{os.getpid()}.gcode"; t.write_bytes(q.replace(b"\n; FEATURE: ", b"\n;TYPE:").replace(b"\n; Z_HEIGHT: ", b"\n;Z:")); a.gcode = str(t)
g = fast3mf.gcode(a.gcode); [t.unlink() for t in [globals().get("t")] if t]; bad = ("prime tower", "skirt", "brim", "custom", "wipe")
def pts(test):
    A, B, h = fast3mf.segments(g, test); n = np.maximum(1, (np.hypot(*(B - A).T) / .15).astype(int)); i = np.repeat(np.arange(len(n)), n + 1); k = (np.arange(len(i)) - np.repeat(np.cumsum(n + 1) - n - 1, n + 1)) / n[i]; return np.c_[A[i] + k[:, None] * (B - A)[i], h[i]]
M = pts(lambda k: "support" not in k.lower() and not any(b in k.lower() for b in bad)); S = pts(lambda k: "support" in k.lower()); S = S if len(S) else M[:1] * [1, 1, 0] - [0, 0, 9]; s = .2; o = np.minimum(M[:, :2].min(0), S[:, :2].min(0)) - 2; sh = tuple((np.ceil((np.maximum(M[:, :2].max(0), S[:, :2].max(0)) + 2 - o) / s)).astype(int)); Z = np.unique(M[:, 2].round(3))
V = pts(lambda k: "support" not in k.lower() and "sparse infill" not in k.lower() and "internal solid" not in k.lower() and not any(b in k.lower() for b in bad)); V = V[np.argsort(V[:, 2], kind="stable")]; vs = V[:, 2].round(3)        # all but the inner lattice and the solid crumbs inside the walls (a part that really starts in the air always has a wall): a patch of lattice alone crosses open cells inside the walls by design (coder base, 27 Dec)
def grid(P): q = ((P[:, :2] - o) / s).astype(int); m = np.zeros(sh, bool); m[q[:, 0], q[:, 1]] = True; return ndi.binary_dilation(m, iterations=1)
im = {z: k for z, k in zip(*[Z, range(len(Z))])}; mo = np.argsort(M[:, 2], kind="stable"); M = M[mo]; ms = np.searchsorted(M[:, 2].round(3), np.r_[Z, 1e9]); so = np.argsort(S[:, 2], kind="stable"); S = S[so]; sz = S[:, 2]; prev = []; n = 0
for k, z in enumerate(Z):
    m = grid(M[ms[k]:ms[k + 1]]); under = np.zeros(sh, bool)
    for pz, pm in prev: under |= pm
    q = S[np.searchsorted(sz, z - a.gap):np.searchsorted(sz, z - .01)]
    if len(q): under |= grid(q)
    if k:
        l, c = ndi.label(m); keep = np.unique(l[ndi.binary_dilation(under, iterations=2) & (l > 0)]); ar = ndi.sum(m, l, np.arange(c + 1)) * s * s
        for j in range(1, c + 1):
            if j not in keep and ar[j] > a.min and (l == j)[tuple(((V[np.searchsorted(vs, z - .001):np.searchsorted(vs, z + .001), :2] - o) / s).astype(int).T)].any(): x = np.argwhere(l == j).mean(0) * s + o; n += 1; print(f"AIR z {z:.2f} mm: {ar[j]:.1f} mm2 at plate x {x[0]:.1f} y {x[1]:.1f}")
    prev = [p for p in prev if p[0] > z - .2] + [(z, m)]
print(n, "patches start in the air"); sys.exit(1 if n else 0)

"""Same model sliced for two printers (U1 Orca G-code vs A1 Bambu G-code): do the printed outlines match?
(owner 2026-12-19: groom bust on the A1, bride on the U1: "Check it i don't want the print and time to go waste").
Reads every OUTER WALL extrusion (Orca ';TYPE:Outer wall', Bambu '; FEATURE: Outer wall'), layer by layer, lines the two
prints up by one XY shift (plate positions differ), then reports how far each A1 outer-wall point is from the U1 outer wall
on the same layer.  Optional --box x0,y0,z0,x1,y1,z1 (in the U1 G-code's coordinates) limits the report to a region (a glue face).
usage: gcode_shape_compare.py U1.gcode A1.gcode [--box ...]"""
import re, sys, numpy as np
from scipy.spatial import cKDTree
def walls(path, step=0.25):
    z = 0.0; t = None; x = y = 0.0; rel_e = False; out = {}
    for ln in open(path, errors="ignore"):
        if ln.startswith(";"):
            m = re.match(r";\s*(?:TYPE|FEATURE):\s*(.*)", ln)
            if m: t = m.group(1).strip().lower(); continue
            m = re.match(r";\s*(?:Z|Z_HEIGHT):\s*([\d.]+)", ln)
            if m: z = round(float(m.group(1)), 2)
            continue
        if ln.startswith(("G1 ", "G0 ", "G2 ", "G3 ")):
            mx = re.search(r"X(-?[\d.]+)", ln); my = re.search(r"Y(-?[\d.]+)", ln); me = re.search(r"E(-?[\d.]+)", ln)
            nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
            if t == "outer wall" and me and float(me.group(1)) > 0 and (nx, ny) != (x, y):
                mi = re.search(r"I(-?[\d.]+)", ln); mj = re.search(r"J(-?[\d.]+)", ln)
                if ln[:2] in ("G2", "G3") and (mi or mj):     # arc (Bambu arc fitting): follow the circle, not the chord
                    cx = x + (float(mi.group(1)) if mi else 0); cy = y + (float(mj.group(1)) if mj else 0); r = np.hypot(x - cx, y - cy)
                    a0 = np.arctan2(y - cy, x - cx); a1 = np.arctan2(ny - cy, nx - cx); da = a1 - a0
                    if ln[:2] == "G3" and da <= 0: da += 2 * np.pi
                    if ln[:2] == "G2" and da >= 0: da -= 2 * np.pi
                    n = max(2, int(abs(da) * r / step)); a = a0 + da * np.linspace(0, 1, n + 1)[1:]
                    out.setdefault(z, []).append(np.c_[cx + r * np.cos(a), cy + r * np.sin(a)])
                else:
                    n = max(1, int(np.hypot(nx - x, ny - y) / step)); s = np.linspace(0, 1, n + 1)[1:]
                    out.setdefault(z, []).append(np.c_[x + (nx - x) * s, y + (ny - y) * s])
            x, y = nx, ny
    return {k: np.vstack(v) for k, v in out.items()}
U, A = walls(sys.argv[1], 0.02), walls(sys.argv[2])   # dense reference: a 0.25 mm sampled reference reads up to 0.12 mm of false distance
zs = sorted(set(U) & set(A)); print("layers with outer wall: U1", len(U), "A1", len(A), "shared", len(zs))
cu = np.vstack([U[z] for z in zs]).mean(0); ca = np.vstack([A[z] for z in zs]).mean(0); sh = cu - ca
for it in range(3):   # refine the shift with nearest points
    d = []
    for z in zs[::10]:
        tr = cKDTree(U[z]); _, i = tr.query(A[z] + sh); d.append(U[z][i] - (A[z] + sh))
    sh = sh + np.median(np.vstack(d), 0)
print("A1 -> U1 shift mm", sh.round(3))
box = None
if "--box" in sys.argv: box = np.array(sys.argv[sys.argv.index("--box") + 1].split(","), float)
D, Z = [], []
for z in zs:
    p = A[z] + sh
    if box is not None:
        k = (p[:, 0] >= box[0]) & (p[:, 1] >= box[1]) & (p[:, 0] <= box[3]) & (p[:, 1] <= box[4]) & (z >= box[2]) & (z <= box[5]); p = p[k]
        if not len(p): continue
    d, _ = cKDTree(U[z]).query(p); D.append(d); Z.append(np.full(len(d), z))
D = np.concatenate(D); Z = np.concatenate(Z)
print("points", len(D), "distance A1 outer wall -> U1 outer wall, mm: p50 %.3f p90 %.3f p99 %.3f p99.9 %.3f max %.3f" % tuple(np.percentile(D, [50, 90, 99, 99.9, 100])))
print("share > 0.05 mm: %.4f   > 0.1 mm: %.4f" % ((D > .05).mean(), (D > .1).mean()))
if (D > .1).any(): print("layers (z) with > 0.1 mm points:", sorted(set(Z[D > .1].round(2).tolist()))[:20])

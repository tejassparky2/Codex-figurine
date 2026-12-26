"""wall_print.py plate_1.gcode OUT.png --heads "#0E0E10;#FFFFFF;#01387B;#FFCC33>19.4>#0F7A4A>25.6>#F1B3C0" --box x0,x1,z0,z1 [--yaw 0] [--off cx,cy] [--px 40] [--top]
how small letters and logos on a STANDING wall (or, with --top, on a flat top) will really come out: every printed line drawn at its true width in the colour of its spool, nearest line on top.  (2026-12-23, order 55: may the books stand, or must they lie?)
--box in plate coordinates (after --yaw round --off); --top: box = x0,x1,y0,y1."""
import argparse, sys, numpy as np, cv2; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import fast3mf
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("gcode"); p.add_argument("out"); p.add_argument("--heads", required=True); p.add_argument("--box", required=True); p.add_argument("--yaw", type=float, default=0); p.add_argument("--off", default="135,135"); p.add_argument("--px", type=float, default=40); p.add_argument("--top", action="store_true"); p.add_argument("--lh", type=float, default=.16); p.add_argument("--w", type=float, default=.42); a = p.parse_args()
q = Path(a.gcode).read_bytes()
if b"\n; FEATURE: " in q:      # a Bambu G-code (A1): same lines, other names
    import tempfile, os; t = Path(tempfile.gettempdir()) / f"wall_{os.getpid()}.gcode"; t.write_bytes(q.replace(b"\n; FEATURE: ", b"\n;TYPE:").replace(b"\n; Z_HEIGHT: ", b"\n;Z:")); a.gcode = str(t)
g = fast3mf.gcode(a.gcode); bad = ("prime tower", "skirt", "brim", "custom", "wipe", "support"); ok = np.array([not any(b in k.lower() for b in bad) for k in g["kinds"]] + [False, False]); br = g["kind"] == -2
i = np.arange(len(g["x"])); i[br] = 0; i = np.maximum.accumulate(i); x, y = g["x"][i], g["y"][i]; px, py = np.r_[np.nan, x[:-1]], np.r_[np.nan, y[:-1]]; m = g["moved"] & (g["e"] > 0) & ok[g["kind"]] & np.isfinite(px) & np.isfinite(py)
A, B, z, T = np.c_[px, py][m], np.c_[x, y][m], g["z"][m], np.maximum(g["tool"][m], 0); c0 = np.array([float(q) for q in a.off.split(",")]); t = np.radians(a.yaw); R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]); A, B = (A - c0) @ R.T + c0, (B - c0) @ R.T + c0
hexc = lambda h: tuple(int(h[k:k + 2], 16) for k in (5, 3, 1)); plan = []
for h in a.heads.split(";"): q = h.split(">"); plan.append([(-1e9, hexc(q[0]))] + [(float(q[k]), hexc(q[k + 1])) for k in range(1, len(q), 2)])
x0, x1, v0, v1 = [float(q) for q in a.box.split(",")]; S = a.px; im = np.full((int((v1 - v0) * S), int((x1 - x0) * S), 3), 255, np.uint8); hw = a.w / 2
va, vb = (A[:, 1], B[:, 1]) if a.top else (z, z); k = (np.maximum(A[:, 0], B[:, 0]) > x0 - 1) & (np.minimum(A[:, 0], B[:, 0]) < x1 + 1) & (np.maximum(va, vb) > v0 - 1) & (np.minimum(va, vb) < v1 + 1); k = np.flatnonzero(k); k = k[np.argsort(z[k] if a.top else -np.minimum(A[k, 1], B[k, 1]), kind="stable")]
for j in k:
    c = [q[1] for q in plan[int(T[j])] if q[0] <= z[j] + 1e-6][-1]
    if a.top: P = lambda u: (int((u[0] - x0) * S), int((v1 - u[1]) * S)); cv2.line(im, P(A[j]), P(B[j]), c, max(1, int(a.w * S)), cv2.LINE_AA)
    else: l, r = sorted((A[j, 0], B[j, 0])); q0, q1 = (int((l - hw - x0) * S), int((v1 - z[j]) * S)), (int((r + hw - x0) * S), int((v1 - z[j] + a.lh) * S) - 1); cv2.rectangle(im, q0, q1, c, -1)
cv2.imwrite(a.out, im); print(a.out, im.shape, "lines", len(k))

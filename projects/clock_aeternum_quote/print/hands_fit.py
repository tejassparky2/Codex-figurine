"""do the hands fit?  (1) shape: drop them on from the front, side play, other quarter turns; (2) as PRINTED: real pin and pocket size from the A1 lines (line centre +- half the width)."""
import io, contextlib, re, math, sys, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    from onepiece import *
clock = union([white, black, red]); h = hands.translate((0, 0, ZH))
print("way in free:", all((h.translate((0, 0, d)) ^ clock).volume() < .01 for d in (.02, .3, .8, 1.5, 3, 6)), "| side play mm:", max(s for s in (0, .05, .1, .14, .2) if all((h.translate((s * np.cos(t), s * np.sin(t), .02)) ^ clock).volume() < .01 for t in np.radians(range(0, 360, 45)))))
for q in (90, 180, 270): print(f"turned {q}: also goes on" if (hands.rotate((0, 0, q)).translate((0, 0, ZH + .02)) ^ clock).volume() < .05 else f"turned {q}: blocked")
print("touches when seated: post tops and boss at", round(ZH - Z0, 2), "mm; posts under the hands:", [round((ext(circ(1.2, x, y, 48), ZH, ZH + .1) ^ h).volume() / (math.pi * 1.44 * .1) * 100) for _, x, y in found], "% covered")
# printed lines near the pin (clock centre 138,128) and near the pocket (hands on the plate)
z = np.load("one/p_hands.npz"); v = z["v"]; hv = np.load("one/hands.npz")["v"]; i = np.argmin(np.hypot(hv[:, 0] - hv[:, 0].mean() * 0, hv[:, 1]) + hv[:, 2] * 9); T = np.radians(305); R = np.array([[np.cos(T), np.sin(T)], [-np.sin(T), np.cos(T)]]); off = v[i, :2] - hv[i, :2] @ R; C2 = off + 128
num = re.compile(r"([XYZE])(-?\d*\.?\d+)"); x = y = 0.; zl = 0.; w = .42; A = {}
rot = lambda dx, dy: (dx * math.cos(-T) - dy * math.sin(-T), dx * math.sin(-T) + dy * math.cos(-T))
for ln in open("one/w_e1/re/plate_1.gcode", errors="ignore"):
    if ln.startswith("; Z_HEIGHT:"): zl = float(ln.split(":")[1])
    elif ln.startswith("; LINE_WIDTH:"): w = float(ln.split(":")[1])
    elif ln[:2] in ("G0", "G1", "G2", "G3"):
        d = {k: float(q) for k, q in num.findall(ln.split(";")[0])}; nx, ny = d.get("X", x), d.get("Y", y)
        if d.get("E", 0) > 0 and (nx, ny) != (x, y):
            for name, c in (("pin", (138., 128.)), ("pocket", tuple(C2))):
                if max(abs((x + nx) / 2 - c[0]), abs((y + ny) / 2 - c[1])) < 5:
                    for s in np.linspace(0, 1, 9): A.setdefault((name, round(zl, 2)), []).append((x + (nx - x) * s - c[0], y + (ny - y) * s - c[1], w))
        x, y = nx, ny
for (n, zq), L in sorted(A.items()):
    a = np.array(L)
    if n == "pin" and zq > ZH - Z0 - .2: print(f"pin    z {zq:6.2f}: {2 * 0 + a[:, 0].max() - a[:, 0].min() + a[:, 2].mean():.2f} x {a[:, 1].max() - a[:, 1].min() + a[:, 2].mean():.2f} mm")
    if n == "pocket" and zq < 2.4:
        p = np.array([rot(q[0], q[1]) for q in a]); wq = a[:, 2]; fx = [np.min(np.abs(p[(np.abs(p[:, 1]) < 1.2) & (np.sign(p[:, 0]) == s), 0]) - wq[(np.abs(p[:, 1]) < 1.2) & (np.sign(p[:, 0]) == s)] / 2, initial=9) for s in (-1, 1)]; fy = [np.min(np.abs(p[(np.abs(p[:, 0]) < 1.2) & (np.sign(p[:, 1]) == s), 1]) - wq[(np.abs(p[:, 0]) < 1.2) & (np.sign(p[:, 1]) == s)] / 2, initial=9) for s in (-1, 1)]
        print(f"pocket z {zq:6.2f}: free {sum(fx):.2f} x {sum(fy):.2f} mm")

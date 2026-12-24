"""slot_printed.py plate_1.gcode : the V slot as the printer will lay it (from the lines' centres and widths): width of the gap at each depth, and where a 1.75 mm filament sits.  The clip lies on its side: x = across the rim, y = away from the spool."""
import re, sys, numpy as np
import clip as K
num = re.compile(r"([XYE])(-?\d*\.?\d+)"); x = y = z = 0; w = .42; S = []; ty = ""; rel = True; e0 = 0
for L in open(sys.argv[1], encoding="utf-8", errors="ignore"):
    if L.startswith("; Z_HEIGHT:"): z = float(L.split(":")[1])
    elif L.startswith("; LINE_WIDTH:"): w = float(L.split(":")[1])
    elif L.startswith("; FEATURE:"): ty = L.split(":")[1].strip()
    elif L[:3] in ("G0 ", "G1 "):
        m = {a: float(b) for a, b in num.findall(L)}; nx, ny = m.get("X", x), m.get("Y", y)
        if m.get("E", 0) > 0 and (nx, ny) != (x, y) and "wall" in ty.lower(): S.append((z, x, y, nx, ny, w))
        x, y = nx, ny
S = np.array(S); top = S[S[:, 0] > 1]; zs = np.unique(top[:, 0]); s = K.off(K.outline(K.SIZES["S"][0])[0], 0); bx = s.bounds()
mid = top[abs(top[:, 0] - 5) < 1.5]; x0 = min(mid[:, 1].min(), mid[:, 3].min()) - .21 - K.FACE; y0 = min(mid[:, 2].min(), mid[:, 4].min()) - .21 - K.END      # G-code -> clip
rows = []
for z in zs[(zs > 1.2) & (zs < 11.8)]:
    a = top[top[:, 0] == z]; row = []
    for X in (-1.6, -2, -2.5, -3, -3.5, -4, -4.5):
        gx = X + x0; ups, dn = [], []
        for _, ax, ay, bx_, by, wd in a:
            if min(ax, bx_) <= gx <= max(ax, bx_) and abs(bx_ - ax) > .05:
                yy = ay + (by - ay) * (gx - ax) / (bx_ - ax) - y0; c = K.CY + float(K.WAVE * (.5 + .5 * np.cos(2 * np.pi * (z - 6.5) / 11)) if abs(z - 6.5) < 5.5 else 0)
                (ups if yy > c else dn).append(yy - wd / 2 if yy > c else yy + wd / 2)
        row.append(min(ups) - max(dn) if ups and dn else np.nan)
    rows.append(row)
R = np.array(rows); X = np.array((-1.6, -2, -2.5, -3, -3.5, -4, -4.5)); print("depth x      ", X); print("designed     ", K.vw(X).round(2)); md = np.nanmedian(R, 0); print("printed lines", md.round(2)); print("least / most ", np.nanmin(R, 0).round(2), np.nanmax(R, 0).round(2))
for extra in (0, -.15, -.3, .15): q = md + extra; print(f"printer {extra:+.2f} mm: 1.75 filament sits at x", round(float(np.interp(1.755, q, X)), 2) if q[0] < 1.755 < q[-1] else ("at the bottom" if q[0] >= 1.755 else "does not go in"))

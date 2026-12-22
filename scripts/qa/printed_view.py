"""printed_view.py plate_1.gcode OUT.png [x0,x1,y0,y1] [px/mm] : what the A1 really lays down, seen from the front: every line in its real width and filament colour, drawn in print order (last line = what you see). Bambu G-code, arcs included."""
import re, sys, math, numpy as np, cv2
g, out = sys.argv[1:3]; X0, X1, Y0, Y1 = map(float, sys.argv[3].split(",")) if len(sys.argv) > 3 else (0, 256, 0, 256); S = float(sys.argv[4]) if len(sys.argv) > 4 else 8
W, H = int((X1 - X0) * S), int((Y1 - Y0) * S); im = np.full((H, W, 3), 90, np.uint8); hm = np.zeros((H, W), np.float32); COL = [(248, 243, 238), (16, 14, 14), (17, 29, 187)]
num = re.compile(r"([XYZEIJ])(-?\d*\.?\d+)"); x = y = z = zl = 0.; t = 0; w = .42; feat = ""; path = []; low = {}
def flush():
    global path
    if len(path) > 1:
        P = np.array(path); q = np.c_[(P[:, 0] - X0) * S, (Y1 - P[:, 1]) * S]
        if q[:, 0].max() > -9 and q[:, 0].min() < W + 9 and q[:, 1].max() > -9 and q[:, 1].min() < H + 9:
            c = np.array(COL[t]) * (.93 + .07 * ((int(round(zl / .16)) % 2))); sh = 1 + .05 * math.sin(math.atan2(P[-1, 1] - P[0, 1], P[-1, 0] - P[0, 0])); cv2.polylines(im, [np.round(q * 16).astype(np.int32)], False, tuple(float(min(255, v * sh)) for v in c), max(1, int(round(w * S))), cv2.LINE_AA, 4)
    path = []
for ln in open(g, errors="ignore"):
    c = ln[0]
    if c == "G" and ln[1] in "0123" and ln[2] == " ":
        d = {k: float(v) for k, v in num.findall(ln.split(";")[0])}; nx, ny = d.get("X", x), d.get("Y", y); z = d.get("Z", z)
        if d.get("E", 0) > 0 and (nx, ny) != (x, y) or (d.get("E", 0) > 0 and ln[1] in "23"):
            if not path: path = [(x, y)]
            if ln[1] in "23":
                cx, cy = x + d.get("I", 0), y + d.get("J", 0); r = math.hypot(x - cx, y - cy); a0 = math.atan2(y - cy, x - cx); a1 = math.atan2(ny - cy, nx - cx); da = a1 - a0
                if ln[1] == "3" and da <= 1e-9: da += 2 * math.pi
                if ln[1] == "2" and da >= -1e-9: da -= 2 * math.pi
                n = max(2, int(abs(da) * r / .3)); path += [(cx + r * math.cos(a0 + da * k / n), cy + r * math.sin(a0 + da * k / n)) for k in range(1, n + 1)]
            else: path.append((nx, ny))
        else: flush()
        x, y = nx, ny
    elif c == ";":
        if ln.startswith("; LINE_WIDTH:"): flush(); w = float(ln.split(":")[1])
        elif ln.startswith("; Z_HEIGHT:"): flush(); zl = float(ln.split(":")[1])
        elif ln.startswith("; FEATURE:"): flush(); feat = ln[11:].strip()
    elif c == "M" and ln.startswith("M620 S"):
        m = re.match(r"M620 S(\d+)A", ln); flush(); t = int(m[1]) if m and int(m[1]) < 3 else t
flush(); cv2.imwrite(out, im); print(out, im.shape)

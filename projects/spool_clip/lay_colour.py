"""one printed layer drawn in its real colours + the prime tower's place.   python lay_colour.py plate_1.gcode Z[,Z..] OUT.png [x0,x1,y0,y1 S]"""
import re, sys, numpy as np
from PIL import Image, ImageDraw
g, Z, out = sys.argv[1], [float(a) for a in sys.argv[2].split(",")], sys.argv[3]; box = [float(a) for a in sys.argv[4].split(",")] if len(sys.argv) > 4 else [0, 256, 0, 256]; S = float(sys.argv[5]) if len(sys.argv) > 5 else 4
C = (sys.argv[6].split(",") if len(sys.argv) > 6 else ["#c3c9d2", "#101010", "#ee5f86", "#cc9900"]); H = int((box[3] - box[2]) * S); w0 = int((box[1] - box[0]) * S); im = Image.new("RGB", (w0 * len(Z), H), "white"); d = ImageDraw.Draw(im); x = y = z = 0; t = 0; w = .42; ty = ""; tow = []; num = re.compile(r"([XYE])(-?\d*\.?\d+)")
for L in open(g, encoding="utf-8", errors="ignore"):
    if L[0] == ";":
        if L.startswith("; Z_HEIGHT:"): z = float(L.split(":")[1])
        elif L.startswith("; LINE_WIDTH:"): w = float(L.split(":")[1])
        elif L.startswith("; FEATURE:"): ty = L.split(":")[1].strip()
    elif L.startswith("M620 S") and L[6:].split("A")[0].isdigit() and int(L[6:].split("A")[0]) < 16: t = int(L[6:].split("A")[0])      # also the spool the print starts with
    elif L[0] == "T" and L[1:].strip().isdigit() and int(L[1:]) < 16: t = int(L[1:])
    elif L[:2] in ("G1", "G0", "G2", "G3"):
        m = {a: float(b) for a, b in num.findall(L)}; nx, ny = m.get("X", x), m.get("Y", y)
        if m.get("E", 0) > 0 and (nx, ny) != (x, y):
            if "tower" in ty.lower(): tow.append((nx, ny))
            for i, q in enumerate(Z):
                if abs(z - q) < .02 and box[0] <= nx <= box[1]: d.line([(i * w0 + (x - box[0]) * S, H - (y - box[2]) * S), (i * w0 + (nx - box[0]) * S, H - (ny - box[2]) * S)], fill=C[t], width=max(1, int(w * S)))
        x, y = nx, ny
im.save(out); a = np.array(tow) if tow else None; print("tower x", a[:, 0].min(), a[:, 0].max(), "y", a[:, 1].min(), a[:, 1].max()) if tow else print("no tower")

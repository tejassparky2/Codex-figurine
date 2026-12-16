"""As-printed beads of a part from the sliced G-code, in the ASSEMBLY frame helpers.
beads.py PART GCODE READY.3mf PART.npz -> PART_beads.npz: samples (plate xyz mid-bead, half width, height, inward flag), M, t, off"""
import sys, re, zipfile, numpy as np
name, gc, mf, npz = sys.argv[1:5]
KEEP = {"Outer wall", "Inner wall", "Overhang wall", "Top surface", "Bottom surface", "Bridge", "Gap infill", "Internal solid infill"}
X = Y = 0.0; Z = 0.0; h = 0.16; w = 0.42; typ = ""; zl = 0.0; rows = []
wid = re.compile(r"([XYZEF])(-?\d*\.?\d+)")
for ln in open(gc, encoding="utf8", errors="ignore"):
    if ln[0] == ";":
        if ln.startswith(";TYPE:"): typ = ln[6:].strip()
        elif ln.startswith(";WIDTH:"): w = float(ln[7:])
        elif ln.startswith(";HEIGHT:"): h = float(ln[8:])
        elif ln.startswith(";Z:"): zl = float(ln[3:])
        continue
    if ln.startswith(("G1 ", "G0 ")):
        d = {k: float(v) for k, v in wid.findall(ln.split(";")[0])}
        nx, ny = d.get("X", X), d.get("Y", Y)
        if d.get("E", 0) > 0 and ("X" in d or "Y" in d) and typ in KEEP: rows.append((X, Y, nx, ny, zl, w, h, typ in ("Outer wall", "Overhang wall")))
        X, Y = nx, ny
    elif ln.startswith(("G2 ", "G3 ")):
        d = dict(re.findall(r"\b([XY])(-?\d*\.?\d+)", ln)); X = float(d.get("X", X)); Y = float(d.get("Y", Y))
R = np.array(rows, float); L = np.hypot(R[:, 2] - R[:, 0], R[:, 3] - R[:, 1]); n = np.maximum(1, np.ceil(L / 0.06).astype(int)) + 1
i = np.repeat(np.arange(len(R)), n); t = (np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)) / (n[i] - 1)
P = R[i]; xy = P[:, :2] + (P[:, 2:4] - P[:, :2]) * t[:, None]
z = zipfile.ZipFile(mf); m = [k for k in z.namelist() if k.startswith("3D/Objects/")][0]
V = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', z.read(m)), float); a = np.load(npz)["v"]; off = (V - a).mean(0)
T = np.array(re.search(r'<item [^>]*transform="([^"]+)"', z.read("3D/3dmodel.model").decode()).group(1).split(), float); M, tr = T[:9].reshape(3, 3), T[9:]
W = V @ M + tr; o = R[R[:, 7] > 0]
print(name, "segments", len(R), "samples", len(i), "heights", np.unique(R[:, 6])[:8], "widths", R[:, 5].min(), R[:, 5].max())
print(" mesh plate bbox ", W.min(0).round(3), W.max(0).round(3)); print(" walls +-w/2 bbox", (o[:, :2].min(0) - .21).round(3), (o[:, :2].max(0) + .21).round(3), "z", R[:, 4].min(), R[:, 4].max())
np.savez(name + "_beads.npz", xy=xy.astype(np.float64), ztop=P[:, 4].astype(np.float32), w=P[:, 5].astype(np.float32), h=P[:, 6].astype(np.float32), outer=P[:, 7] > 0, M=M, tr=tr, off=off)

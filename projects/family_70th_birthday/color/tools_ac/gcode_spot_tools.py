"""Which head printed grandpa's pocket hand in the owner's G-code?
Maps the skin faces of the pocket hand (part npz frame) through the owner's project placement onto the plate, then
lists the G-code extrusion near them by tool."""
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(r"C:\Users\tejas\Documents\figurines")
sys.path.insert(0, str(ROOT / "scripts"))
import mesh3mf  # noqa: E402

J = ROOT / "projects" / "family_70th_birthday"
P3 = J / "models" / "parts" / "Family70-Grandpa-U1.3mf"          # the owner's saved project
G = J / "color" / "fragile_trial" / "grandpa_owner_gcode" / "plate_1.gcode"
BOX = [float(v) for v in sys.argv[1:7]] if len(sys.argv) >= 7 else [-77, -71, -13, -4, 53, 63]

tm = mesh3mf.read_3mf(P3)
m = tm.meshes[0]
Vo, Fo = np.asarray(m.vertices, float), np.asarray(m.triangles, np.int64)
codes = np.array(m.paint_codes) if m.paint_codes is not None else None
z = np.load(J / "color" / "parts" / "grandpa.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int)
print("faces owner", len(Fo), "ours", len(F), "filaments", tm.filament_colour)
off = (V.min(0) + V.max(0)) / 2 - (Vo.min(0) + Vo.max(0)) / 2
co = Vo[Fo].mean(1) + off
c = V[F].mean(1)
d, j = cKDTree(c).query(co)
print(f"owner->ours face match: median {np.median(d):.4f} max {d.max():.4f} mm")
x0, x1, y0, y1, z0, z1 = BOX
inb = (co[:, 0] > x0) & (co[:, 0] < x1) & (co[:, 1] > y0) & (co[:, 1] < y1) & (co[:, 2] > z0) & (co[:, 2] < z1)
skin = inb & (L[j] == 0)
print("faces in box", inb.sum(), "skin (ours)", skin.sum())
if codes is not None:
    u, n = np.unique(codes[skin], return_counts=True)
    print("owner paint codes on those skin faces:", dict(zip(u.tolist(), n.tolist())))

zz = zipfile.ZipFile(P3)
tr = re.findall(r'<item objectid="\d+"[^>]*transform="([^"]+)"', zz.read("3D/3dmodel.model").decode())[0]
t = np.array([float(v) for v in tr.split()]).reshape(4, 3)
plate = lambda p: p @ t[:3] + t[3]  # noqa: E731
pts = plate(Vo[Fo[skin]].mean(1))
print("pocket skin on the plate: x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % (
    pts[:, 0].min(), pts[:, 0].max(), pts[:, 1].min(), pts[:, 1].max(), pts[:, 2].min(), pts[:, 2].max()))

# G-code: extrusion points per tool (segment end points, with the type comment)
tool, zc, x, y = -1, 0.0, 0.0, 0.0
typ = ""
rx = re.compile(rb"X(-?[\d.]+)"); ry = re.compile(rb"Y(-?[\d.]+)"); rz = re.compile(rb"Z(-?[\d.]+)"); re_ = re.compile(rb"E(-?[\d.]+)")
zlo, zhi = pts[:, 2].min() - 1, pts[:, 2].max() + 1
X, Y, Z, T, TY = [], [], [], [], []
types = {}
with open(G, "rb") as fh:
    for ln in fh:
        if ln[:1] == b"T" and ln[1:2].isdigit():
            tool = int(ln[1:].split()[0]); continue
        if ln.startswith(b";TYPE:"):
            typ = ln[6:].strip().decode(); continue
        if ln.startswith(b";Z:"):
            zc = float(ln[3:]); continue
        if ln.startswith(b"G1") or ln.startswith(b"G0"):
            mx, my = rx.search(ln), ry.search(ln)
            if mx: x = float(mx.group(1))
            if my: y = float(my.group(1))
            mz = rz.search(ln)
            if mz: zc = float(mz.group(1))
            me = re_.search(ln)
            if me and float(me.group(1)) > 0 and zlo <= zc <= zhi:
                X.append(x); Y.append(y); Z.append(zc); T.append(tool); TY.append(types.setdefault(typ, len(types)))
P = np.c_[X, Y, Z]; T = np.array(T); TY = np.array(TY); names = {v: k for k, v in types.items()}
print("extrusion points in that height band:", len(P))
tr2 = cKDTree(P)
for r in (0.5, 0.8, 1.2):
    hits = tr2.query_ball_point(pts, r)
    hit = np.array([len(h) > 0 for h in hits])
    allh = np.unique(np.concatenate([np.array(h, int) for h in hits if len(h)])) if hit.any() else np.array([], int)
    tt = {int(k): int(v) for k, v in zip(*np.unique(T[allh], return_counts=True))} if len(allh) else {}
    ty = {names[int(k)]: int(v) for k, v in zip(*np.unique(TY[allh], return_counts=True))} if len(allh) else {}
    print(f"r {r} mm: skin faces with extrusion nearby {hit.mean():.0%}; tools {tt}; types {ty}")

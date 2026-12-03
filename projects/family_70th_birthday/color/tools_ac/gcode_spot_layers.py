"""Per layer: the skin (T1) extrusion at grandpa's pocket hand in the owner's G-code: length, flow, and where in the
T1 run it comes (right after the tool change or later)."""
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
P3 = J / "models" / "parts" / "Family70-Grandpa-U1.3mf"
G = J / "color" / "fragile_trial" / "grandpa_owner_gcode" / "plate_1.gcode"
tm = mesh3mf.read_3mf(P3)
m = tm.meshes[0]
Vo, Fo = np.asarray(m.vertices, float), np.asarray(m.triangles, np.int64)
z = np.load(J / "color" / "parts" / "grandpa.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int)
off = (V.min(0) + V.max(0)) / 2 - (Vo.min(0) + Vo.max(0)) / 2
co = Vo[Fo].mean(1) + off
skin = (co[:, 0] > -77) & (co[:, 0] < -71) & (co[:, 1] > -13) & (co[:, 1] < -4) & (co[:, 2] > 53) & (co[:, 2] < 63) & (L == 0)
zz = zipfile.ZipFile(P3)
tr = re.findall(r'<item objectid="\d+"[^>]*transform="([^"]+)"', zz.read("3D/3dmodel.model").decode())[0]
t = np.array([float(v) for v in tr.split()]).reshape(4, 3)
pts = (Vo[Fo[skin]].mean(1)) @ t[:3] + t[3]
tree = cKDTree(pts)
zlo, zhi = pts[:, 2].min() - 0.3, pts[:, 2].max() + 0.3

rx = re.compile(rb"X(-?[\d.]+)"); ry = re.compile(rb"Y(-?[\d.]+)"); rz = re.compile(rb"Z(-?[\d.]+)"); re_ = re.compile(rb"E(-?[\d.]+)")
tool, zc, x, y, typ, width = -1, 0.0, 0.0, 0.0, "", 0.0
rows = {}            # layer z -> list of (tool, seq-in-tool-run, mm, E, type, near)
seq = 0
lastline = b""
with open(G, "rb") as fh:
    for ln in fh:
        if ln[:1] == b"T" and ln[1:2].isdigit():
            tool = int(ln[1:].split()[0]); seq = 0; continue
        if ln.startswith(b";TYPE:"):
            typ = ln[6:].strip().decode(); continue
        if ln.startswith(b";Z:"):
            zc = float(ln[3:]); continue
        if ln.startswith(b";WIDTH:"):
            width = float(ln[7:]); continue
        if ln.startswith(b"G1") or ln.startswith(b"G0"):
            mx, my = rx.search(ln), ry.search(ln)
            nx = float(mx.group(1)) if mx else x
            ny = float(my.group(1)) if my else y
            mz = rz.search(ln)
            if mz:
                zc = float(mz.group(1))
            me = re_.search(ln)
            e = float(me.group(1)) if me else 0.0
            if e > 0 and (nx != x or ny != y):
                seq += 1
                if zlo <= zc <= zhi:
                    mid = np.array([(x + nx) / 2, (y + ny) / 2, zc])
                    d, _ = tree.query(mid)
                    if d < 0.6:
                        L_ = float(np.hypot(nx - x, ny - y))
                        rows.setdefault(round(zc, 2), []).append((tool, seq, L_, e, typ, width))
            x, y = nx, ny
tot = {}
for zl in sorted(rows):
    r = rows[zl]
    s = ", ".join(f"T{tl}:{sum(q[2] for q in r if q[0]==tl):.1f}mm" for tl in sorted({q[0] for q in r}))
    t1 = [q for q in r if q[0] == 1]
    fl = (sum(q[3] for q in t1) / max(sum(q[2] for q in t1), 1e-9)) if t1 else 0
    first = min((q[1] for q in t1), default=-1)
    wid = sorted({q[5] for q in t1})
    print(f"z {zl:6.2f}  {s:32s} T1 E/mm {fl:.4f}  first T1 seg # in its run {first}  types {sorted({q[4] for q in t1})} widths {wid[:3]}")

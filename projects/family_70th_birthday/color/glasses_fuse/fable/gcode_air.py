"""What does the slicer print in mid-air in a zone?  Reads the real G-code, maps model extrusion (not support) back to
the part, samples every 0.15 mm, and tests whether there is part material one layer below (point at z - 1.5 layers is
inside the solid) or a support interface under it.  Reports per feature type: length in air, the longest air run, and
runs with a FREE END (start or end of the run not followed by supported extrusion of the same path = droop).
usage: gcode_air.py <part.npz> <print.3mf> <slice_dir> x0 x1 y0 y1 z0 z1"""
import json, re, sys, zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\glasses_fuse")
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\scripts")
import raycam, mesh3mf


def load_paths(part, f3, sd):
    sd = Path(sd)
    pl = json.load(open(str(f3) + ".placement.json"))
    ours = np.vstack([np.asarray(m.vertices, float) for m in mesh3mf.read_3mf(f3).meshes])
    z = zipfile.ZipFile(sd / "sliced.3mf")
    tr = re.findall(r'<item objectid="\d+"[^>]*transform="([^"]+)"', z.read("3D/3dmodel.model").decode())[0]
    t = np.array([float(v) for v in tr.split()]).reshape(4, 3); R, T = t[:3], t[3]
    obj = sorted(n for n in z.namelist() if n.startswith("3D/Objects/"))[0]
    body = z.read(obj)
    vs = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), float)
    off = (ours - vs).mean(0) if len(vs) == len(ours) else ours.mean(0) - vs.mean(0)
    paths, cur, zc, typ, x, y = [], None, 0.0, "", None, None
    for line in open(sd / "plate_1.gcode", encoding="utf-8", errors="ignore"):
        if line.startswith(";Z:"):
            zc = float(line[3:]); cur = None; continue
        if line.startswith(";TYPE:"):
            typ = line[6:].strip(); cur = None; continue
        if line.startswith(("G1 ", "G0 ")):
            mx, my, me = re.search(r"X([-\d.]+)", line), re.search(r"Y([-\d.]+)", line), re.search(r"E([-\d.]+)", line)
            px, py = x, y
            if mx: x = float(mx.group(1))
            if my: y = float(my.group(1))
            if me and float(me.group(1)) > 0 and (mx or my) and px is not None:
                if cur is None:
                    cur = [typ, zc, [(px, py)]]; paths.append(cur)
                cur[2].append((x, y))
            else:
                cur = None
    conv = lambda G: (G - T) @ np.linalg.inv(R) + off - np.array(pl["offset"])
    return paths, conv


def main():
    part, f3, sd = sys.argv[1:4]
    x0, x1, y0, y1, z0, z1 = map(float, sys.argv[4:10])
    P = np.load(part); V, F = P["v"].astype(float), P["f"].astype(np.int64)
    sc = raycam.scene_of(V, F)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    paths, conv = load_paths(part, f3, sd)
    lh = 0.2
    sup = []   # support interface points
    model = []
    for typ, zc, pts in paths:
        G = conv(np.c_[np.array(pts), np.full(len(pts), zc)])
        if G[:, 2].max() < z0 - 1 or G[:, 2].min() > z1 or G[:, 0].max() < x0 or G[:, 0].min() > x1 or G[:, 1].max() < y0 or G[:, 1].min() > y1:
            continue
        (sup if typ.lower().startswith("support") else model).append((typ, G))
    from scipy.spatial import cKDTree
    S = np.vstack([g for _, g in sup]) if sup else np.zeros((0, 3))
    st = cKDTree(S) if len(S) else None
    tot = {}
    worst = []
    for typ, G in model:
        seg = np.linalg.norm(np.diff(G, axis=0), axis=1)
        pts, own = [], []
        for i, L_ in enumerate(seg):
            k = max(1, int(np.ceil(L_ / 0.15)))
            w = (np.arange(k) + 0.5) / k
            pts.append(G[i] + w[:, None] * (G[i + 1] - G[i])); own.append(np.full(k, L_ / k))
        if not pts: continue
        pts = np.vstack(pts); ds = np.concatenate(own)
        inz = (pts[:, 0] > x0) & (pts[:, 0] < x1) & (pts[:, 1] > y0) & (pts[:, 1] < y1) & (pts[:, 2] > z0) & (pts[:, 2] < z1)
        if not inz.any(): continue
        q = pts - [0, 0, 1.5 * lh]
        res = sc.run(q.astype(np.float32), np.repeat([[0, 0, 1.0]], len(q), 0).astype(np.float32), output=1)
        inside = (res["geomID"] >= 0) & (n[np.maximum(res["primID"], 0), 2] > 0)
        if st is not None:
            dd, _ = st.query(pts - [0, 0, 0.3]); inside |= dd < 0.6
        air = ~inside
        a = tot.setdefault(typ, [0.0, 0.0, 0.0, 0, 0]); a[0] += ds[inz].sum(); a[1] += ds[inz & air].sum()
        # air runs along this path
        i = 0
        while i < len(air):
            if air[i]:
                j = i
                while j + 1 < len(air) and air[j + 1]: j += 1
                if inz[i:j + 1].any():
                    ln = ds[i:j + 1].sum(); free = (i == 0) or (j == len(air) - 1)
                    a[2] = max(a[2], ln); a[3] += 1; a[4] += int(free and ln > 0.6)
                    worst.append((ln, free, typ, pts[(i + j) // 2].round(1).tolist()))
                i = j + 1
            else:
                i += 1
    print(f"zone x {x0}..{x1} y {y0}..{y1} z {z0}..{z1}: support points in zone {len(S)}")
    for typ, (l, al, mx, nr, nf) in sorted(tot.items()):
        print(f"   {typ:22s} {l:7.1f} mm printed, {al:6.1f} mm over air; longest air run {mx:5.1f} mm; runs {nr}, with a free end (>0.6 mm) {nf}")
    worst.sort(key=lambda r: -r[0])
    for ln, free, typ, p in worst[:8]:
        print(f"      {ln:5.1f} mm {'FREE END' if free else 'anchored both ends'} {typ} at {p}")


if __name__ == "__main__":
    main()

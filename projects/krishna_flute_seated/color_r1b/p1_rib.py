"""r1b p1 (row 6, PROPOSAL, not applied to work/krishna_r1b.npz): hidden ribs from the peacock feather's back into
the hair behind it.  Gaps measured on the mesh (feather_gaps.json): 0.8 / 1.3 / 1.7 / 2.9 mm at z 111 / 113 / 119 /
121; nothing behind above z ~123.  Ribs = 7 cylinders r 0.9 mm (2.5 mm2 section each) from the feather back
(sunk 0.4 mm into it) to the hair (sunk 0.6 mm), in BLACK (reads as hair; pause plan: black head 61-123 mm, ribs
110-122).  Joined span after ribs: feather free only above z ~122.5 -> ~7.5 mm free (< 13).  Separate overlapping
bodies here (render only); applying it needs a boolean union + fragile_gate.  -> work/p1_rib.npz (mesh + ribs)"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
from scipy.spatial import cKDTree
z, V, F, L = r.load(r.WB / "h1.npz"); c = V[F].mean(1)
fe = (L == r.GREEN) & (c[:, 2] > 108) & (c[:, 0] > -6) & (c[:, 0] < 18) & (c[:, 1] < -0.5)
ribs = []
for zz in (111.0, 113.0, 115.5, 118.0, 120.5, 122.0):
    for xx in (1.0, 5.0, 9.0, 12.0):
        s = fe & (np.abs(c[:, 2] - zz) < 0.6) & (np.abs(c[:, 0] - xx) < 0.8)
        if s.sum() < 5: continue
        p = c[s][np.argmax(c[s][:, 1])]          # back-most feather point here
        oth = np.isin(L, [r.BLACK, r.GOLD]) & (c[:, 1] > p[1] + 0.5) & (np.abs(c[:, 2] - zz) < 2.5) & (np.abs(c[:, 0] - xx) < 2.5)
        if not oth.any(): continue
        d, i = cKDTree(c[oth]).query(p)
        if d > 3.2: continue
        q = c[oth][i]
        u = (q - p) / max(np.linalg.norm(q - p), 1e-6)
        ribs.append((p - 0.4 * u, q + 0.6 * u, round(float(d), 2)))
# keep up to 7 ribs spread over height
# spread: highest first (the free tip is the lever), then any rib >= 2.5 mm from the chosen ones, max 8
ribs = sorted(ribs, key=lambda t: -t[0][2]); pick = []
for t_ in ribs:
    if all(np.linalg.norm(t_[0] - u[0]) > 2.5 for u in pick):
        pick.append(t_)
ribs = pick[:8]


def cyl(p0, p1, rad=0.9, n=16):
    ax = p1 - p0; ax = ax / np.linalg.norm(ax)
    t = np.cross(ax, [0, 0, 1.0]); t = t if np.linalg.norm(t) > 1e-3 else np.cross(ax, [1.0, 0, 0]); t /= np.linalg.norm(t)
    b = np.cross(ax, t); ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = np.cos(ang)[:, None] * t + np.sin(ang)[:, None] * b
    v = np.r_[p0 + rad * ring, p1 + rad * ring, [p0], [p1]]
    f = []
    for k in range(n):
        k2 = (k + 1) % n
        f += [[k, k2, n + k2], [k, n + k2, n + k], [2 * n, k2, k], [2 * n + 1, n + k, n + k2]]
    return v, np.array(f)


Vs, Fs, Ls = [V], [F], [L]; off = len(V)
for p0, p1, _ in ribs:
    v, f = cyl(p0, p1); Vs.append(v); Fs.append(f + off); Ls.append(np.full(len(f), r.BLACK)); off += len(v)
V2 = np.concatenate(Vs); F2 = np.concatenate(Fs); L2 = np.concatenate(Ls)
np.savez(r.WB / "p1_rib.npz", v=V2.astype(np.float32), f=F2.astype(np.int32), l=L2.astype(np.uint8))
info = {"ribs": [{"from": np.round(a, 2).tolist(), "to": np.round(b, 2).tolist(), "gap_mm": g} for a, b, g in ribs],
        "rib_section_mm2": round(float(np.pi * 0.9 ** 2), 2), "z_range": [round(float(min(a[2] for a, _, _ in ribs)), 1), round(float(max(a[2] for a, _, _ in ribs)), 1)] if ribs else None}
json.dump(info, open(r.WB / "p1_rib.json", "w"), indent=1); print(json.dumps(info))

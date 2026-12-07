"""Clip-on watch to hide mom's wrist glue seam (family 70th, owner 2026-12-07: "to hide that line give me watch").
Her wrist touches her shirt at the back, so the watch is a C-clip open toward her body: it slides on from the
front, covers the front, top and bottom of the seam, and the open side hides against the shirt. Glue with CA gel.
Frame: t along the forearm (+ toward the hand, seam at t=0), u up, w toward her body (+y).
Writes watch_world.npz (v,f,l in the figure frame, for renders and checks) and watch_print.npz (print pose: lying on
its side, x=w, y=u, z=t)."""
import numpy as np
from pathlib import Path
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
from skimage.draw import line as dline
P = Path(__file__).resolve().parents[1] / "color" / "parts"
T0, T1 = -1.8, 0.6          # band along the forearm (seam at 0)
CLR, THK = 0.20, 0.9         # inner clearance, wall
WCLIP = 3.0                  # arm ends (shirt at w >= ~3.3)
DIAL_W, DIAL_H = 3.0, 0.55   # dial length along the band, height above the strap
DIAL_DIR = np.array([-1.0, 0.55])  # (w, u): front, tilted up
G = 0.025                    # grid mm
W = np.load("wrist.npz"); c, n, uv, wv = W["c"], W["n"], W["u"], W["w"]
Vs, Fs, k = [], [], 0
for nm in ("mom", "boy"):
    z = np.load(P / f"{nm}.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)[~z["cap"].astype(bool)]
    keep = np.linalg.norm(V[F].mean(1) - c, axis=1) < 8; Vs.append(V); Fs.append(F[keep] + k); k += len(V)
V = np.vstack(Vs); F = np.vstack(Fs)
ax = np.arange(-6, 6 + 1e-9, G); N = len(ax)
def ij(p): return np.clip(np.round((p + 6) / G).astype(int), 0, N - 1)
Pm = np.zeros((N, N), bool)   # [w index, u index]
dd = (V - c) @ n
for t in np.arange(T0 - 0.1, T1 + 0.1001, 0.05):
    if abs(t) < 0.12: continue
    s = np.sign(dd[F] - t); cr = (s.min(1) < 0) & (s.max(1) > 0)
    img = np.zeros((N, N), bool)
    for f in F[cr]:
        q = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            da, db = dd[f[a]] - t, dd[f[b]] - t
            if (da < 0) != (db < 0):
                p = V[f[a]] + (V[f[b]] - V[f[a]]) * (da / (da - db)); q.append(((p - c) @ wv, (p - c) @ uv))
        if len(q) == 2:
            (w0, u0), (w1, u1) = q
            if np.hypot((w0 + w1) / 2, (u0 + u1) / 2) > 4.6: continue
            rr, cc = dline(ij(w0), ij(u0), ij(w1), ij(u1)); img[rr, cc] = True
    fill = ndi.binary_fill_holes(ndi.binary_dilation(img, iterations=1))
    lab, _ = ndi.label(fill); l0 = lab[N // 2, N // 2]
    if l0: Pm |= lab == l0
print("wrist union: w %.2f..%.2f  u %.2f..%.2f" % (ax[Pm.any(1)].min(), ax[Pm.any(1)].max(), ax[Pm.any(0)].min(), ax[Pm.any(0)].max()))
I = np.maximum.accumulate(Pm, axis=0)                      # sweep toward +w (slide-on path)
disk = lambda r: (lambda g: (g[0] ** 2 + g[1] ** 2) <= (r / G) ** 2)(np.mgrid[-int(r / G):int(r / G) + 1, -int(r / G):int(r / G) + 1])
Ic = ndi.binary_dilation(I, structure=disk(CLR))
O = ndi.binary_dilation(Ic, structure=disk(THK))
Wg, Ug = np.meshgrid(ax, ax, indexing="ij")
band = O & ~Ic & (Wg <= WCLIP)
# dial: raise the outer surface by DIAL_H inside a DIAL_W window around the point where DIAL_DIR leaves the strap
d = DIAL_DIR / np.linalg.norm(DIAL_DIR); tg = np.array([-d[1], d[0]])
r = np.arange(0, 6, G / 2); pts = np.outer(r, d); inside = O[ij(pts[:, 0]), ij(pts[:, 1])]
q = pts[np.flatnonzero(inside)[-1]]
rel = np.stack([Wg - q[0], Ug - q[1]], -1)
win = (np.abs(rel @ tg) <= DIAL_W / 2) & (rel @ d <= DIAL_H) & (rel @ d >= -1.5)
dial = ndi.binary_opening(win & ndi.binary_dilation(O, structure=disk(DIAL_H + 0.05)) & ~Ic, structure=disk(0.15)) & ~O
prof = band | dial
print("dial centre on strap (w,u)", np.round(q, 2), "profile area %.1f mm2" % (prof.sum() * G * G))
# 3-D: extrude along t, light blur for rounded edges, marching cubes
nt = int(round((T1 - T0) / G)); pad = 3
vol = np.zeros((nt + 2 * pad, N, N), np.float32); vol[pad:pad + nt] = prof
vol = ndi.gaussian_filter(vol, 1.2)
vv, ff, _, _ = marching_cubes(vol, 0.5, spacing=(G, G, G))
tt = vv[:, 0] - pad * G + T0; ww = vv[:, 1] - 6; uu = vv[:, 2] - 6
ff = ff[:, ::-1]
# gold dial faces: centroid outside the strap outline
fc = np.stack([ww, uu], 1)[ff].mean(1)
isdial = dial[ij(fc[:, 0]), ij(fc[:, 1])] & ~ndi.binary_dilation(band, iterations=2)[ij(fc[:, 0]), ij(fc[:, 1])]
lab = np.where(isdial, 7, 1).astype(np.int16)
world = c + np.outer(tt, n) + np.outer(uu, uv) + np.outer(ww, wv)
np.savez("watch_world.npz", v=world, f=ff, l=lab)
pr = np.stack([ww, uu, tt - tt.min()], 1)
np.savez("watch_print.npz", v=pr, f=ff, l=lab)
e = pr.max(0) - pr.min(0)
print(f"watch {len(ff)} faces, size {e[0]:.2f} x {e[1]:.2f} x {e[2]:.2f} mm, dial faces {isdial.sum()}")
# fit: figure vertices inside the watch volume (should be 0) and the smallest gap to the shirt
Vn = np.vstack([np.load(P / f"{x}.npz")["v"].astype(float) for x in ("mom", "boy")])
dv = Vn - c; t3, u3, w3 = dv @ n, dv @ uv, dv @ wv
m = (t3 > T0 - 0.2) & (t3 < T1 + 0.2) & (np.abs(u3) < 6) & (np.abs(w3) < 6)
ins = prof[ij(w3[m]), ij(u3[m])] & (t3[m] > T0) & (t3[m] < T1)
print("figure vertices inside the watch:", int(ins.sum()))
ring = ndi.distance_transform_edt(~prof) * G
dist = ring[ij(w3[m]), ij(u3[m])]
inPm = Pm[ij(w3[m]), ij(u3[m])] | ndi.binary_dilation(Pm, iterations=4)[ij(w3[m]), ij(u3[m])]
print("closest non-wrist geometry (shirt) to the watch: %.2f mm" % dist[~inPm].min())

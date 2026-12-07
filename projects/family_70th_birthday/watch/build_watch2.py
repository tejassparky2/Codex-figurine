"""Watch v2 for mom's wrist seam (owner 2026-12-07: "I want it to fit correctly and hide the lines and should look
clean good with outfit"). v1 (build_watch.py) was a C swept straight back (no flex), which left chunky arms sticking out
toward her body. v2 hugs the wrist all round at constant thickness and SNAPS on: the open side faces her shirt (the
wrist touches it at the back), the tips reach SNAP mm past the widest point so the clip flexes open over the wrist and
closes behind it. Smooth outline, domed cushion face with a strap-coloured rim (face = slot 2, strap = slot 1).
Frame: t along the forearm (+ toward the hand, seam at t=0), u up, w toward her body."""
import sys, numpy as np
from pathlib import Path
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
from skimage.draw import line as dline
P = Path(__file__).resolve().parents[1] / "color" / "parts"
T0, T1 = -1.45, 0.75         # strap along the forearm (seam at t = 0 +- 0.23)
CLR, THK = 0.15, 0.75        # inner clearance, strap thickness
SNAP = float(sys.argv[1]) if len(sys.argv) > 1 else 0.70                  # tips close this much (total) narrower than the widest wrist chord
FACE_L, FACE_H = 2.7, 0.50   # face length along the strap, dome height above the strap
FACE_DIR = np.array([-1.0, 0.6])   # (w, u): front, tilted up ~30 deg (seen from the front and from above)
G = 0.02
W = np.load("wrist.npz"); c, n, uv, wv = W["c"], W["n"], W["u"], W["w"]
Vs, Fs, k = [], [], 0
for nm in ("mom", "boy"):
    z = np.load(P / f"{nm}.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)[~z["cap"].astype(bool)]
    keep = np.linalg.norm(V[F].mean(1) - c, axis=1) < 8; Vs.append(V); Fs.append(F[keep] + k); k += len(V)
V = np.vstack(Vs); F = np.vstack(Fs)
ax = np.arange(-6, 6 + 1e-9, G); N = len(ax)
def ij(p): return np.clip(np.round((np.asarray(p) + 6) / G).astype(int), 0, N - 1)
Pm = np.zeros((N, N), bool); dd = (V - c) @ n
for t in np.arange(T0 - 0.1, T1 + 0.1001, 0.05):
    if abs(t) < 0.12: continue
    s = np.sign(dd[F] - t); cr = (s.min(1) < 0) & (s.max(1) > 0); img = np.zeros((N, N), bool)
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
    fill = ndi.binary_fill_holes(ndi.binary_dilation(img, iterations=1)); lab, _ = ndi.label(fill)
    if lab[N // 2, N // 2]: Pm |= lab == lab[N // 2, N // 2]
Wg, Ug = np.meshgrid(ax, ax, indexing="ij")
def smooth(m, s=4): return ndi.gaussian_filter(m.astype(np.float32), s) > 0.5
def disk(r):
    g = np.mgrid[-int(r / G):int(r / G) + 1, -int(r / G):int(r / G) + 1]; return (g[0] ** 2 + g[1] ** 2) <= (r / G) ** 2
Ic = smooth(ndi.binary_dilation(Pm, structure=disk(CLR)))
O = smooth(ndi.binary_dilation(Ic, structure=disk(THK)))
# chord of the inner opening per w column; tips where the chord is SNAP narrower than the widest
cols = Ic.any(1); top = np.where(cols, N - 1 - np.argmax(Ic[:, ::-1], 1), 0); bot = np.where(cols, np.argmax(Ic, 1), 0)
chord = np.where(cols, (top - bot) * G, 0); iw = int(np.argmax(chord)); cmax = chord[iw]
after = np.flatnonzero((np.arange(N) > iw) & (chord <= cmax - SNAP))
w_tip = ax[after[0]] if len(after) else ax[cols].max()
for wq in np.arange(0.0, 3.01, 0.25): print(f"  chord at w {wq:.2f}: {chord[ij(wq)]:.2f}")
print(f"wrist union w {ax[Pm.any(1)].min():.2f}..{ax[Pm.any(1)].max():.2f} u {ax[Pm.any(0)].min():.2f}..{ax[Pm.any(0)].max():.2f}")
print(f"widest inner chord {cmax:.2f} mm at w {ax[iw]:.2f}; tips at w {w_tip:.2f} (opening {cmax - SNAP:.2f} mm)")
band = O & ~Ic & (Wg <= w_tip)
band = ndi.binary_opening(band, structure=disk(0.2))            # round the tips
lab, nl = ndi.label(band); sizes = ndi.sum(band, lab, range(1, nl + 1)); band = lab == (1 + int(np.argmax(sizes)))
# domed cushion face
d = FACE_DIR / np.linalg.norm(FACE_DIR); tg = np.array([-d[1], d[0]])
r = np.arange(0, 6, G / 2); pts = np.outer(r, d); q = pts[np.flatnonzero(O[ij(pts[:, 0]), ij(pts[:, 1])])[-1]]
rel = np.stack([Wg - q[0], Ug - q[1]], -1); a, b = rel @ tg, rel @ d
dome = (np.abs(a) <= FACE_L / 2) & (b <= FACE_H * (1 - (2 * a / FACE_L) ** 4) ** 0.5) & (b >= -1.2) & ~Ic
face = smooth(dome | band, 2) & ~band & ~Ic
prof = band | face
nt = int(round((T1 - T0) / G)); pad = 4
vol = np.zeros((nt + 2 * pad, N, N), np.float32); vol[pad:pad + nt] = prof
vol = ndi.gaussian_filter(vol, (2.0, 1.0, 1.0))                 # rounded strap edges along the forearm
vv, ff, nrm, _ = marching_cubes(vol, 0.5, spacing=(G, G, G)); ff = ff[:, ::-1]
tt = vv[:, 0] - pad * G + T0; ww = vv[:, 1] - 6; uu = vv[:, 2] - 6
# face colour: the dome top only (a strap-coloured rim stays round it)
fc2 = np.stack([ww, uu], 1)[ff].mean(1); ft = tt[ff].mean(1)
fa, fb = (fc2 - q) @ tg, (fc2 - q) @ d
lab3 = np.where((fb > 0.22) & (np.abs(fa) < FACE_L / 2 - 0.30) & (ft > T0 + 0.30) & (ft < T1 - 0.30), 2, 1).astype(np.int16)
world = c + np.outer(tt, n) + np.outer(uu, uv) + np.outer(ww, wv)
np.savez("watch2_world.npz", v=world, f=ff, l=lab3)
np.savez("watch2_print.npz", v=np.stack([ww, uu, tt - tt.min()], 1), f=ff, l=lab3)
pr = np.stack([ww, uu, tt], 1); e = pr.max(0) - pr.min(0)
print(f"watch v2 {len(ff)} faces, {e[0]:.2f} x {e[1]:.2f} x {e[2]:.2f} mm, face {int((lab3 == 2).sum())} faces")
# fit checks
Vn = np.vstack([np.load(P / f"{x}.npz")["v"].astype(float) for x in ("mom", "boy")])
dv = Vn - c; t3, u3, w3 = dv @ n, dv @ uv, dv @ wv
m = (t3 > T0) & (t3 < T1) & (np.abs(u3) < 6) & (np.abs(w3) < 6)
print("figure vertices inside the watch:", int(prof[ij(w3[m]), ij(u3[m])].sum()))
far = ~ndi.binary_dilation(Pm, structure=disk(0.3))[ij(w3[m]), ij(u3[m])]
dist = (ndi.distance_transform_edt(~prof) * G)[ij(w3[m]), ij(u3[m])]
print("closest shirt/other geometry to the watch: %.2f mm" % dist[far].min())
gap = (ndi.distance_transform_edt(~Pm) * G)[band & ndi.binary_dilation(Ic, iterations=2) & ~Ic]
print("inner gap strap -> wrist: median %.2f, 95%% %.2f mm" % (np.median(gap), np.percentile(gap, 95)))
# snap strain estimate (thin C-ring, tips pulled apart by SNAP): eps ~ SNAP * t / (3 pi R^2)
R = (cmax / 2 + CLR + THK / 2); print("snap: open %.2f mm, ring R %.2f -> bending strain ~%.1f %% (PLA yield ~3 %%)" % (SNAP, R, 100 * SNAP * THK / (3 * np.pi * R * R) * 2))
np.save("watch2_profile.npy", prof)

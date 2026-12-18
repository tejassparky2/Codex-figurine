"""Gold clip-on kada for the groom's FRONT wrist glue line (owner 2026-12-19: "make gold jewelry for his hand like
watch we made rather then dress continue ... front is main"). Method = family-70 mom watch v2 (build_watch2.py):
union of wrist sections over the band, +CLR clearance, THK wall, C open toward OPEN side so it snaps on; plain gold
with a groove so it reads as two stacked kadas. Printed with the ring axis vertical (no supports), Silk Gold.
Frame (frame.npz): t along the forearm -> hand (seam plane), u up, w toward the back (+y).
The wrist sections are OPEN at the back (sections.png: the wrist sits against his kurta and her arm), so a closed or
snap ring cannot go on: the kada is a front half-ring (C) whose ends stop at w = WEND before the body; glued on.
usage: build_kada.py [WEND]"""
import sys, numpy as np
from pathlib import Path
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
from skimage.draw import line as dline
R = Path(__file__).resolve().parents[1] / "ready"
T0, T1 = -2.25, 2.15
CLR, THK = 0.20, 1.10
WEND = float(sys.argv[1]) if len(sys.argv) > 1 else -0.4
WCLOSE, SEED = 0.3, (-5.0, -1.0)   # close the open back with a line at w = WCLOSE; wrist seed (w, u)
OPEN = 0.0
GROOVE_W, GROOVE_D = 0.45, 0.30
G = 0.03; H = 13.0
Fr = np.load("frame.npz"); c, n, uv, wv = Fr["c"], Fr["n"], Fr["u"], Fr["w"]
parts = [np.load(R / "glasses/g_D.npz"), np.load(R / "final/bride_face3e.npz")]
Vs, Fs, k = [], [], 0
for z in parts:
    V = z["v"].astype(float); F = z["f"].astype(np.int64)[~z["cap"].astype(bool)]
    keep = np.linalg.norm(V[F].mean(1) - c, axis=1) < 12; Vs.append(V); Fs.append(F[keep] + k); k += len(V)
V = np.vstack(Vs); F = np.vstack(Fs)
# rotate the frame so the opening points along +w'
ow = np.cos(OPEN) * wv + np.sin(OPEN) * uv; ou = np.cross(ow, n)
if ou @ uv < 0: ou = -ou
ax = np.arange(-H, H + 1e-9, G); N = len(ax)
def ij(p): return np.clip(np.round((np.asarray(p) + H) / G).astype(int), 0, N - 1)
Wb, Ub = np.meshgrid(ax, ax, indexing='ij'); BOX = (Wb <= WCLOSE) & (Ub > -9.5) & (Ub < 5.5)
Pm = np.zeros((N, N), bool); dd = (V - c) @ n; others = np.zeros((N, N), bool)
for t in np.arange(T0 - 0.1, T1 + 0.1001, 0.05):
    s = np.sign(dd[F] - t); cr = (s.min(1) < 0) & (s.max(1) > 0); img = np.zeros((N, N), bool)
    for f in F[cr]:
        q = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            da, db = dd[f[a]] - t, dd[f[b]] - t
            if (da < 0) != (db < 0):
                p = V[f[a]] + (V[f[b]] - V[f[a]]) * (da / (da - db)); q.append(((p - c) @ ow, (p - c) @ ou))
        if len(q) == 2:
            (w0, u0), (w1, u1) = q; rr, cc = dline(ij(w0), ij(u0), ij(w1), ij(u1)); img[rr, cc] = True
    img2 = img.copy(); img2[ij(WCLOSE), ij(-9):ij(5)] = True
    fill = ndi.binary_fill_holes(ndi.binary_dilation(img2, iterations=1)); lab, _ = ndi.label(fill)
    l0 = lab[ij(SEED[0]), ij(SEED[1])]
    if l0:
        comp = (lab == l0) & BOX; ar = comp.sum() * G * G
        if ar < 140: Pm |= comp
        else: print(f'  t {t:+.2f}: section not closed (area {ar:.0f} mm2), skipped')
    others |= fill & (lab != l0)
Wg, Ug = np.meshgrid(ax, ax, indexing="ij")
def smooth(m, s=4): return ndi.gaussian_filter(m.astype(np.float32), s) > 0.5
def disk(r):
    g = np.mgrid[-int(r / G):int(r / G) + 1, -int(r / G):int(r / G) + 1]; return (g[0] ** 2 + g[1] ** 2) <= (r / G) ** 2
Wr = ndi.binary_closing(Pm | (others & BOX), structure=disk(0.5)); Wr = ndi.binary_fill_holes(Wr)
Wr = ndi.binary_opening(Wr, structure=disk(1.0)); lab, _ = ndi.label(Wr); Wr = lab == lab[ij(SEED[0]), ij(SEED[1])]
Pm = Wr
Ic = smooth(ndi.binary_dilation(Pm, structure=disk(CLR)))
O = smooth(ndi.binary_dilation(Ic, structure=disk(THK)))
print(f"wrist union w' {ax[Pm.any(1)].min():.2f}..{ax[Pm.any(1)].max():.2f} u' {ax[Pm.any(0)].min():.2f}..{ax[Pm.any(0)].max():.2f}")
band = O & ~Ic & (Wg <= WEND) & ~ndi.binary_dilation(others & ~Pm, structure=disk(CLR + 0.1))
band = ndi.binary_opening(band, structure=disk(0.3))
lab, nl = ndi.label(band); sizes = ndi.sum(band, lab, range(1, nl + 1)); band = lab == (1 + int(np.argmax(sizes)))
# outer-skin depth for the groove (distance from the outer edge)
depth = ndi.distance_transform_edt(band) * G
nt = int(round((T1 - T0) / G)); pad = 4
vol = np.zeros((nt + 2 * pad, N, N), np.float32)
tc = T0 + (np.arange(nt) + 0.5) * G
for i, t in enumerate(tc):
    vol[pad + i] = band & ~((abs(t - (T0 + T1) / 2) < GROOVE_W / 2) & (depth < GROOVE_D) & ~ndi.binary_dilation(Ic, structure=disk(THK - GROOVE_D)))
vol = ndi.gaussian_filter(vol, (2.5, 1.0, 1.0))
vv, ff, _, _ = marching_cubes(vol, 0.5, spacing=(G, G, G)); ff = ff[:, ::-1]
tt = vv[:, 0] - pad * G + T0; ww = vv[:, 1] - H; uu = vv[:, 2] - H
world = c + np.outer(tt, n) + np.outer(uu, ou) + np.outer(ww, ow)
np.savez("kada_world.npz", v=world, f=ff, l=np.full(len(ff), 3, np.int16))
np.savez("kada_print.npz", v=np.stack([ww, uu, tt - tt.min()], 1), f=ff, l=np.full(len(ff), 3, np.int16))
pr = np.stack([ww, uu, tt], 1); e = pr.max(0) - pr.min(0)
print(f"kada {len(ff)} faces, {e[0]:.2f} x {e[1]:.2f} x {e[2]:.2f} mm")
Vn = np.vstack([z["v"].astype(float) for z in parts]); dv = Vn - c; t3, u3, w3 = dv @ n, dv @ ou, dv @ ow
m = (t3 > T0) & (t3 < T1) & (np.abs(u3) < H) & (np.abs(w3) < H)
print("figure vertices inside the kada:", int(band[ij(w3[m]), ij(u3[m])].sum()))
far = ~ndi.binary_dilation(Pm, structure=disk(0.3))[ij(w3[m]), ij(u3[m])]
dist = (ndi.distance_transform_edt(~band) * G)[ij(w3[m]), ij(u3[m])]
print("closest other geometry to the kada: %.2f mm" % (dist[far].min() if far.any() else 99))
print("other bodies in the band sections (pixels):", int((others & band).sum()))
np.save("kada_profile.npy", band); np.save("kada_pm.npy", Pm); np.save("kada_others.npy", others)

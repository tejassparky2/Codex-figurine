"""Gold bangle v3 = MOM WATCH METHOD (owner 2026-12-19 "Please see how we made mom watch make same way"; family_70th_birthday/watch/build_watch2.py):
hugs the wrist all round at constant thickness, open toward his kurta, tips SNAP mm narrower than the widest wrist chord so it CLICKS
on; smoothed outline, rounded edges, printed flat (ring axis vertical). v2 notes follow.
Gold bangle v2 for the groom's front wrist line (owner 2026-12-19 "Make bangle correctly so it hides", photos: the
line is where the printed gold cuff ends and the hand starts). v1 (build_kada.py) used the seam-plane normal as the axis
and the sleeve sections: too big, tilted, sat on the sleeve with hooked ends. v2: axis = the cuff ring's normal (+x, the
forearm), sections of the WRIST just past the cuff (x X0..X1, bride part = hand), back closed against his kurta, a
C open toward the body (ends stop at y = YEND), sitting right against the cuff's hand-side edge. Glued on.
usage: build_bangle_snap.py [X0 X1 THK CLR]"""
import sys, numpy as np
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
from skimage.draw import line as dline
a = [float(x) for x in sys.argv[1:]] + [None] * 4
X0 = a[0] if a[0] is not None else -10.0; X1 = a[1] if a[1] is not None else -8.0
THK = a[2] if a[2] is not None else 1.0; CLR = a[3] if a[3] is not None else 0.15
YCLOSE, YEND, SEED = -12.6, -13.1, (-15.0, 131.0)
C = np.array([-11.63, -16.38, 129.27]); G = 0.025; H = 10.0
R = "../ready/"; parts = [np.load(R + "glasses/g_D.npz"), np.load(R + "final/bride_face3e.npz")]
ay = np.arange(C[1] - H, C[1] + H + 1e-9, G); az = np.arange(C[2] - H, C[2] + H + 1e-9, G); N = len(ay)
def iy(y): return np.clip(np.round((np.asarray(y) - ay[0]) / G).astype(int), 0, N - 1)
def iz(z): return np.clip(np.round((np.asarray(z) - az[0]) / G).astype(int), 0, N - 1)
Yg, Zg = np.meshgrid(ay, az, indexing="ij")
Pm = np.zeros((N, N), bool); others = np.zeros((N, N), bool)
for x in np.arange(X0, X1 + 0.001, 0.05):        # only the band's own range (the cuff end at x -9.98 must not count as "other")
    img = np.zeros((N, N), bool)
    for z in parts:
        V = z["v"].astype(float); F = z["f"].astype(np.int64)[~z["cap"].astype(bool)]
        F = F[np.linalg.norm(V[F].mean(1)[:, 1:] - C[1:], axis=1) < H]; d = V[:, 0] - x; s = np.sign(d[F]); F = F[(s.min(1) < 0) & (s.max(1) > 0)]
        for f in F:
            q = []
            for i, j in ((0, 1), (1, 2), (2, 0)):
                if (d[f[i]] < 0) != (d[f[j]] < 0):
                    p = V[f[i]] + (V[f[j]] - V[f[i]]) * (d[f[i]] / (d[f[i]] - d[f[j]])); q.append((p[1], p[2]))
            if len(q) == 2:
                rr, cc = dline(iy(q[0][0]), iz(q[0][1]), iy(q[1][0]), iz(q[1][1])); img[rr, cc] = True
    img2 = img.copy(); img2[iy(YCLOSE), iz(C[2] - 4):iz(C[2] + 8.5)] = True
    fill = ndi.binary_fill_holes(ndi.binary_dilation(img2, iterations=1)); lab, _ = ndi.label(fill)
    l0 = lab[iy(SEED[0]), iz(SEED[1])]; comp = (lab == l0) & (Yg <= YCLOSE + 0.05)
    if l0 and comp.sum() * G * G < 90: Pm |= comp
    else: print(f"  x {x:+.2f}: skipped (area {comp.sum() * G * G:.0f})")
    others |= ndi.binary_dilation(img, iterations=1) & ~comp
def disk(r):
    g = np.mgrid[-int(r / G):int(r / G) + 1, -int(r / G):int(r / G) + 1]; return (g[0] ** 2 + g[1] ** 2) <= (r / G) ** 2
def smooth(m, s=4): return ndi.gaussian_filter(m.astype(np.float32), s) > 0.5
Pm = ndi.binary_fill_holes(ndi.binary_closing(Pm, structure=disk(0.4))); Pm = ndi.binary_opening(Pm, structure=disk(0.6))   # drop thin spikes (body line)
Pm = ndi.binary_closing(np.pad(Pm, 200), structure=disk(2.0))[200:-200, 200:-200]   # smooth outline: fill the 2 mm step under the wrist (cuff bottom vs hand bottom) like the watch's smoothed strap
Ic = smooth(ndi.binary_dilation(Pm, structure=disk(CLR))); O = smooth(ndi.binary_dilation(Ic, structure=disk(THK)), 6)
cols = Ic.any(1); top = np.where(cols, N - 1 - np.argmax(Ic[:, ::-1], 1), 0); bot = np.where(cols, np.argmax(Ic, 1), 0)
chord = ndi.uniform_filter1d(np.where(cols, (top - bot) * G, 0.0), 9); iw = int(np.argmax(chord)); cmax = chord[iw]
y_tip = YEND   # tips as far back as his kurta allows (the wrist sits against it)
SNAP = cmax - chord[iy(y_tip)]
print(f"widest inner chord {cmax:.2f} mm at y {ay[iw]:.2f}; tips at y {y_tip:.2f} (opening {chord[iy(y_tip)]:.2f} mm)")
band = O & ~Ic & (Yg <= y_tip)
band = ndi.binary_opening(band, structure=disk(0.3)); lab, nl = ndi.label(band)   # round the tips
band = lab == (1 + int(np.argmax(ndi.sum(band, lab, range(1, nl + 1)))))
print(f"wrist y {ay[Pm.any(1)].min():.2f}..{ay[Pm.any(1)].max():.2f} z {az[Pm.any(0)].min():.2f}..{az[Pm.any(0)].max():.2f}")
nt = int(round((X1 - X0) / G)); pad = 5
vol = np.zeros((nt + 2 * pad, N, N), np.float32); vol[pad:pad + nt] = band
vol = ndi.gaussian_filter(vol, (4.0, 1.2, 1.2))                  # rounded edges (~0.1 mm)
vv, ff, _, _ = marching_cubes(vol, 0.5, spacing=(G, G, G)); ff = ff[:, ::-1]
xx = vv[:, 0] - pad * G + X0; yy = vv[:, 1] + ay[0]; zz = vv[:, 2] + az[0]
world = np.stack([xx, yy, zz], 1)
# orientation check: marching cubes axes (x, y, z) are right-handed, so faces keep their winding
np.savez("snap_world.npz", v=world, f=ff, l=np.full(len(ff), 3, np.int16))
np.savez("snap_print.npz", v=np.stack([yy - yy.min(), zz - zz.min(), xx - xx.min()], 1), f=ff[:, ::-1], l=np.full(len(ff), 3, np.int16))
e = world.max(0) - world.min(0); print(f"bangle {len(ff)} faces, {e[0]:.2f} (along arm) x {e[1]:.2f} x {e[2]:.2f} mm, THK {THK} CLR {CLR}")
Vn = np.vstack([z["v"].astype(float) for z in parts]); m = (Vn[:, 0] > X0) & (Vn[:, 0] < X1) & (np.abs(Vn[:, 1] - C[1]) < H) & (np.abs(Vn[:, 2] - C[2]) < H)
Rr = cmax / 2 + CLR + THK / 2; print("snap: open %.2f mm, ring R %.2f -> bending strain ~%.1f %% (PLA ~3 %%)" % (SNAP, Rr, 100 * SNAP * THK / (3 * np.pi * Rr * Rr) * 2))
print("figure vertices inside the bangle:", int(band[iy(Vn[m, 1]), iz(Vn[m, 2])].sum()))
np.save("snap_profile.npy", band)

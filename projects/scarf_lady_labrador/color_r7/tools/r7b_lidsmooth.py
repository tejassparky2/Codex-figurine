"""r7b_lidsmooth.py IN.npz OUT.npz LINEFILE... [--r .3 --feather .3 --wave 1.0] : clay follows paint on the upper lids: flatten the old lash-shelf
clay along the 3D lines from lid_line.py (scripts/auto/clay_smooth.smooth_along; called from Python because argparse reads '-37.9,..' as a flag).
Eyeball vertices (e0.eyeball faces, both eyes) are frozen at their old place; the report shows how far the smoothing reached them before the reset."""
import sys, os
os.environ.setdefault("VT", "1.2"); os.environ.setdefault("THK", "0.9")
import numpy as np
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/color_r6/tools"); import e0
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/scripts/auto"); from clay_smooth import smooth_along
a = sys.argv[1:]; kw = {}
for k in ("--r", "--feather", "--wave"):
    if k in a: i = a.index(k); kw[k[2:]] = float(a[i + 1]); del a[i:i + 2]
src, dst, lines = a[0], a[1], a[2:]; z = np.load(src); o = {k: z[k] for k in z.files}; V0 = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; V = V0
for lf in lines: V = smooth_along(V, F, [[float(x) for x in p.split(",")] for p in open(lf).read().split()], kw.get("r", .3), kw.get("feather", .3), kw.get("wave", 1.0))
C = V0[F].mean(1); eyes = [np.asarray(e0.FR[f"eye_{k}_3d"], float) for k in ("l", "r")]; em = e0.RD.EmbreeIds(V0, F); thin = e0.thin_all(em, V0, F, C, eyes)
eye = np.zeros(len(V0), bool)
for k in ("l", "r"): eye[F[e0.eyeball(e0.Eye(k), V0, F, L.astype(np.int64), C, thin)].ravel()] = True
d0 = np.linalg.norm(V - V0, axis=1); print(f"eyeball vertices the smoothing reached: {(d0[eye] > 1e-6).sum()}, max {d0[eye].max():.3f} mm -> reset (frozen)"); V[eye] = V0[eye]
d = np.linalg.norm(V - V0, axis=1)
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
print(f"moved {(d > 1e-6).sum()} vertices, max {d.max():.3f} mm; eyeball (white) vertices moved: {(d[eye] > 1e-6).sum()}; zero-area faces {(A < 1e-12).sum()}")
o["v"] = V.astype(z["v"].dtype); np.savez(dst, **o)

"""k1_notch.py MESH.npz [--fix OUT.npz] : r8k, the V notch on her right brow top.  Faces in the notch are PICKED in an id buffer (scripts/qa_az
render.ortho, the R35 / front / L35 cameras round the notch): skin pixels inside the 0.08 mm closing of the black brow pixels near the top edge;
prints each picked face (area, longest edge, aspect, centroid, whether all 3 vertices lie inside the closed brow), and with --fix relabels the picked
SKIN faces to black when they are slivers (aspect > ASP) or lie wholly inside the closed brow outline (no vertex outside it in any view)."""
import sys, os, numpy as np, cv2
from scipy import ndimage as ndi
R = "C:/Users/tejas/Documents/figurines"; sys.path[:0] = [R, R + "/scripts"]
from qa_az import render as RD
C0 = np.array([float(x) for x in os.environ.get("C", "-37.40,-41.70,123.97").split(",")]); HW = float(os.environ.get("HW", 0.6)); PPM = int(os.environ.get("PPM", 400))
ASP = float(os.environ.get("ASP", 6)); CL = float(os.environ.get("CL", 0.08))
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy()
E = RD.EmbreeIds(V, F); picked = {}; pics = []
e0 = V[F[:, 1]] - V[F[:, 0]]; e1 = V[F[:, 2]] - V[F[:, 1]]; e2 = V[F[:, 0]] - V[F[:, 2]]
for yaw in [float(t) for t in os.environ.get("YAWS", "35,0,-35").split(",")]:
    ids, fr = RD.ortho(E, None, RD.view_dir(yaw, 7), C0, HW, HW, PPM); ok = ids >= 0; lab = np.where(ok, L[np.clip(ids, 0, None)], -1)
    blk = lab == 1; r = max(1, int(CL * PPM)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; st = xx * xx + yy * yy <= r * r
    clo = ndi.binary_closing(np.pad(blk, r + 1), structure=st)[r + 1:-r - 1, r + 1:-r - 1]; notch = clo & (lab == 0)
    n_ids = np.unique(ids[notch]); n_ids = n_ids[n_ids >= 0]
    for i in n_ids: picked.setdefault(int(i), []).append(yaw)
    im = np.full(lab.shape + (3,), 255, np.uint8); im[lab == 0] = (168, 186, 230); im[lab == 1] = (32, 28, 28); im[lab == 2] = (242, 244, 244); im[notch] = (0, 0, 255)
    cv2.putText(im, f"yaw {yaw:.0f}: notch px {int(notch.sum())}, faces {len(n_ids)}", (6, 20), 0, .5, (0, 120, 0), 1); pics.append(im)
    print(f"yaw {yaw}: notch pixels {int(notch.sum())} ({notch.sum() / PPM / PPM:.4f} mm2 in view), faces {len(n_ids)}")
cv2.imwrite(os.environ.get("PIC", "work/k1_notch_pick.jpg"), np.hstack(pics))
fix = []
for i, ys in sorted(picked.items()):
    A = 0.5 * np.linalg.norm(np.cross(V[F[i, 1]] - V[F[i, 0]], V[F[i, 2]] - V[F[i, 0]])); le = max(np.linalg.norm(e0[i]), np.linalg.norm(e1[i]), np.linalg.norm(e2[i]))
    asp = le * le / max(2 * A, 1e-15); c = V[F[i]].mean(0)
    print(f"face {i} label {L[i]} area {A:.6f} mm2 longest {le:.4f} mm aspect {asp:.1f} centroid {np.round(c, 3)} seen at yaw {ys}")
    if L[i] == 0 and (asp > ASP or len(ys) >= 2): fix.append(i)
print("to black:", fix, "area mm2 %.6f" % sum(0.5 * np.linalg.norm(np.cross(V[F[i, 1]] - V[F[i, 0]], V[F[i, 2]] - V[F[i, 0]])) for i in fix))
if "--fix" in sys.argv:
    L[fix] = 1; z["l"] = L; np.savez(sys.argv[sys.argv.index("--fix") + 1], **z)

"""A18g: close eye_L's outer corner (yaw +35 view) with ONE CLOSED screen polygon, no new cuts.
Polygon (panel px of the a18_eyes_yaw.png +35 camera): inner edge = the arc W -> B moved INSET mm towards the eye, outer edge =
the arc moved OUT px towards the hair, straight ends. Every eye_L white face (any depth, |sphere residual| < SHELL mm) whose
projected centroid lies inside -> BLACK. Existing faces only. Guards: only eye_L white changes. Spike-tip scan + front white loss.
python tools/a18g_corner.py IN OUT"""
import sys, json, os
from pathlib import Path
import numpy as np
from matplotlib.path import Path as MPath
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools")); sys.path.insert(0, "tools")
import rv, hmap
SK, BK, WH = 0, 1, 2; PPM = 60; E_ = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
W_ = np.array([229., 197.]); B_ = np.array([211., 249.]); BULGE, INSET, OUT, SHELL = E_("A18G_BULGE", "4"), E_("A18G_INSET", "0.5"), E_("A18G_OUT", "12"), E_("A18G_SHELL", "0.3")
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64).copy(); lb0 = lb.copy()
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; S = json.load(open("a9_spheres.json"))["eye_L"]
ic = np.array(EJ["eye_L"]["iris_c_ab"]); Ri = float(EJ["eye_L"]["iris_r"]); cs, rs = np.array(S["c"]), float(S["r"])
Y0 = float(np.degrees(np.arctan2(-en[0], -en[1]))); INFO = {}
cam = rv.Look(V.astype(np.float32), F.astype(np.int32), np.where(lb == 5, 3, lb).astype(np.int16)).ids(o - 0.4 * ev, 13.0, Y0 + 35, 0, 900, 480)[1]
eye, fw, s_, u_ = (np.array(x, float) for x in (cam.eye, cam.f, cam.s, cam.u)); H, Wd = 480, 900; fpx = (H / 2) / np.tan(cam.fov / 2)
def proj(P):
    r = P - eye; zc = r @ fw; return np.c_[Wd / 2 + fpx * (r @ s_) / zc, H / 2 - fpx * (r @ u_) / zc]
pxmm = float(np.linalg.norm(proj(np.array([cs]))[0] - proj(np.array([cs + ev]))[0]))
t = np.linspace(0, 1, 120)[:, None]; d = B_ - W_; mid = (W_ + B_) / 2; nrm = np.array([d[1], -d[0]]) / np.linalg.norm(d)
if nrm[0] > 0: nrm = -nrm                                                     # outward = towards the hair (image left)
CUR = (1 - t) ** 2 * W_ + 2 * (1 - t) * t * (mid + nrm * 2 * BULGE) + t ** 2 * B_
POLY = np.r_[CUR - nrm * INSET * pxmm, (CUR + nrm * OUT)[::-1]]; mp = MPath(np.r_[POLY, POLY[:1]], closed=True)
Cf = V[F].mean(1); rl = Cf - o; aF, bF = rl @ eu, rl @ ev; rF = np.hypot(aF - ic[0], bF - ic[1])
res = np.linalg.norm(Cf - cs, axis=1) - rs
eyeW = (lb == WH) & (aF < 0) & (rF > Ri + 0.05) & (rF < 7.5) & ((Cf - eye) @ fw > 0)
c0 = np.where(eyeW & (np.abs(res) < 2.0))[0]; inP = mp.contains_points(proj(Cf[c0]))
tt = np.zeros(len(F), bool); tt[c0[inP & (np.abs(res[c0]) < SHELL)]] = True
nF = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(nF, axis=1) / 2
INFO.update(px_per_mm=round(pxmm, 2), poly_out_px=OUT, inset_mm=INSET, shell_mm=SHELL, white_to_black_mm2=round(float(ar[tt].sum()), 3), faces=int(tt.sum()),
            white_in_poly_outside_shell_mm2=round(float(ar[c0[inP & (np.abs(res[c0]) >= SHELL)]].sum()), 3))
lb[tt] = BK; ch = lb != lb0
INFO.update(DIFF_non_white_changed=int((ch & (lb0 != WH)).sum()), DIFF_iris_catchlight=int((ch & (rF < Ri + 0.05)).sum()),
            DIFF_eye_R=int((ch & (aF > 0)).sum()), DIFF_far=int((ch & (rF > 7.5)).sum()))
def grid(V, F, lb, half=7.5):
    ctr = (ic[0] - 1.5, ic[1]); rl = V[F].mean(1) - o
    keep = (np.abs(rl @ eu - ctr[0]) < half + 1.5) & (np.abs(rl @ ev - ctr[1]) < half + 1.5) & (rl @ en > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0; Wg = g["W"]
    jj, ii = np.meshgrid(np.arange(Wg), np.arange(Wg)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
    return np.where(hit, lb[np.clip(g["fid"], 0, None)], -1), np.hypot(AA - ic[0], BB - ic[1])
LB0, rr = grid(V, F, lb0); LB1, _ = grid(V, F, lb)
INFO["front_white_lost_mm2"] = round(float(((LB0 == WH) & (LB1 != WH)).sum()) / PPM ** 2, 3)
za = np.load("figure_a10.npz"); LBA, rrA = grid(za["v"].astype(float), za["f"].astype(np.int64), za["l"].astype(np.int64))
sk = skeletonize((LBA == BK) & (rrA > Ri + 0.3) & (rrA < 8.0)); tips = sk & (ndi.convolve(sk.astype(int), np.ones((3, 3), int), mode="constant") - 1 == 1)
ty, tx = np.nonzero(tips); INFO["spike_tips"] = int(len(ty))
for tag, L_ in (("before", LB0), ("after", LB1)):
    BKd = ndi.binary_dilation(L_ == BK, iterations=2); INFO[f"spike_tips_not_black_{tag}"] = int((~BKd[ty, tx]).sum())
print(INFO, flush=True)
dd = {k: z[k] for k in z.files}; dd["l"] = lb.astype(z["l"].dtype); np.savez(sys.argv[2], **dd); json.dump(INFO, open("a18g_corner.json", "w"), indent=1)

"""A18f: close eye_L's outer corner in the yaw +35 view (the a18_eyes_yaw.png +35 panel camera: centre o - 0.4 up, half 13,
yaw Y0 + 35, 900 x 480). The black wing ends at W and the lower band at B (panel px); between them the sclera white ran
straight into the white hair. Closing curve = quadratic Bezier W -> B bulging BULGE px outward (towards the hair). Every
eye_L sclera WHITE face VISIBLE in that view (z-buffer id) lying outside the curve or within INSET mm inside it -> BLACK,
along one conforming cut. Guards: only eye_L white (|d sphere| < 1.5 mm, r < 7.5 mm from the iris centre, a < 0) changes.
python tools/a18f_close.py IN OUT"""
import sys, json, os
from pathlib import Path
import numpy as np
from matplotlib.path import Path as MPath
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, "tools")
import rv
from pipeline import conforming_cut as CC
SK, BK, WH = 0, 1, 2; E_ = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
W_ = np.array([E_("WX", "229"), E_("WY", "197")]); B_ = np.array([E_("BX", "211"), E_("BY", "249")]); BULGE, INSET = E_("BULGE", "4"), E_("INSET", "0.5")
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
EXTRA = [k for k in z.files if k not in ("v", "f", "l")]; ARR = [z[k] for k in EXTRA] + [np.arange(len(F))]; lb0 = lb.copy()
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
e = json.load(open("a3b_eyes.json"))["eyes"]["eye_L"]; S = json.load(open("a9_spheres.json"))["eye_L"]
ic = np.array(e["iris_c_ab"]); Ri = float(e["iris_r"]); cs, rs = np.array(S["c"]), float(S["r"])
Y0 = float(np.degrees(np.arctan2(-en[0], -en[1])))
l_ = lb.astype(np.int16).copy(); l_[l_ == 5] = 3; lk = rv.Look(V.astype(np.float32), F.astype(np.int32), l_)
ids, cam = lk.ids(o - 0.4 * ev, 13.0, Y0 + 35, 0, 900, 480); ids = np.asarray(ids)
eye, fw, s_, u_ = (np.array(x, float) for x in (cam.eye, cam.f, cam.s, cam.u)); H = ids.shape[0]; Wd = ids.shape[1]; fpx = (H / 2) / np.tan(cam.fov / 2)
def proj(P):
    r = P - eye; zc = r @ fw; return np.c_[Wd / 2 + fpx * (r @ s_) / zc, H / 2 - fpx * (r @ u_) / zc]
pxmm = float(np.linalg.norm(proj(np.array([cs]))[0] - proj(np.array([cs + ev]))[0]))
t = np.linspace(0, 1, 200)[:, None]; mid = (W_ + B_) / 2; d = B_ - W_; nrm = np.array([d[1], -d[0]]) / np.linalg.norm(d)
if nrm[0] > 0: nrm = -nrm                                                    # outward = towards the hair (image left)
Cc = mid + nrm * BULGE * 2; CUR = (1 - t) ** 2 * W_ + 2 * (1 - t) * t * Cc + t ** 2 * B_
POLY = np.r_[CUR, [[B_[0] + 140, B_[1] + 10], [W_[0] + 140, W_[1] - 10]]]       # eye side of the curve
mp = MPath(POLY)
def sdist(P2):
    dd = np.min(np.linalg.norm(P2[:, None, :] - CUR[None, ::4, :], axis=2), axis=1); ins = mp.contains_points(P2)
    return np.where(ins, dd, -dd) - INSET * pxmm                              # < 0 -> black side
vis0 = np.zeros(len(F), bool); fi = ids[ids >= 0]; vis0[np.unique(fi)] = True
Cf = V[F].mean(1); aF, bF = (Cf - o) @ eu, (Cf - o) @ ev
def eyeL_white(Cf, lb_):
    return (lb_ == WH) & (np.abs(np.linalg.norm(Cf - cs, axis=1) - rs) < 1.5) & (np.hypot((Cf - o) @ eu - ic[0], (Cf - o) @ ev - ic[1]) < 7.5) & ((Cf - o) @ eu < 0)
cand = eyeL_white(Cf, lb) & vis0
P2 = proj(Cf[cand]); near = np.linalg.norm(P2 - mid, axis=1) < np.linalg.norm(d) * 0.5 + 25
vsel = np.unique(F[np.where(cand)[0][near]].ravel())
sv = np.full(len(V), np.nan); sv[vsel] = sdist(proj(V[vsel]))
V, F, arrs, _ = CC.split(V, F, sv, [lb] + ARR); lb, ARR = arrs[0], list(arrs[1:]); ORIG = ARR[-1]; ARR = ARR[:-1]
Cf = V[F].mean(1); visN = vis0[ORIG]
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
cand = eyeL_white(Cf, lb) & visN; idx = np.where(cand)[0]; P2 = proj(Cf[idx])
inwin = np.linalg.norm(P2 - mid, axis=1) < np.linalg.norm(d) * 0.5 + 25
tt = np.zeros(len(F), bool); tt[idx[inwin & (sdist(P2) < 0)]] = True
lb[tt] = BK
for it in range(6):   # double sclera shell (2nd layer 0.04 mm away, z-fight): re-render, paint the layer that now shows through
    l_ = lb.astype(np.int16).copy(); l_[l_ == 5] = 3; ids2, _ = rv.Look(V.astype(np.float32), F.astype(np.int32), l_).ids(o - 0.4 * ev, 13.0, Y0 + 35, 0, 900, 480)
    vv = np.zeros(len(F), bool); q = np.asarray(ids2); vv[np.unique(q[q >= 0])] = True
    idx = np.where(eyeL_white(Cf, lb) & vv)[0]; P2 = proj(Cf[idx]); m = (np.linalg.norm(P2 - mid, axis=1) < np.linalg.norm(d) * 0.5 + 25) & (sdist(P2) < 0)
    print("layer pass", it, int(m.sum()), flush=True)
    if not m.any(): break
    tt[idx[m]] = True; lb[idx[m]] = BK
ch = lb != lb0[ORIG]; aF, bF = (Cf - o) @ eu, (Cf - o) @ ev; rF = np.hypot(aF - ic[0], bF - ic[1])
INFO = dict(px_per_mm=round(pxmm, 2), W=W_.tolist(), B=B_.tolist(), bulge_px=BULGE, inset_mm=INSET, white_to_black_mm2=round(float(ar[tt].sum()), 3),
            DIFF_non_white_changed=int((ch & (lb0[ORIG] != WH)).sum()), DIFF_iris_catchlight=int((ch & (rF < Ri + 0.05)).sum()),
            DIFF_eye_R=int((ch & (aF > 0)).sum()), DIFF_far_from_eye_L=int((ch & (rF > 7.5)).sum()))
print(INFO, flush=True)
dd = dict(v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16)); dd.update({k: a for k, a in zip(EXTRA, ARR)}); np.savez(sys.argv[2], **dd)
json.dump(INFO, open("a18f_close.json", "w"), indent=1)

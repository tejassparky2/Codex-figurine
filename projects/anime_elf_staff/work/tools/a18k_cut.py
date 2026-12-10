# A18k: same cut as a18j_cut.py, target label from env A18J_TO (owner 2026-12-11 "Not skin white as opposite eye" -> 2 = white)
"""A18j: owner line on a18h_hero_art_angle.png ("Cut that extending black lashes on the line i draw no more black after that
line"). Hero art-angle camera (figure + staff_a17z bbox, yaw -20, 1400 x 2400). Line (588,920) -> (614,1019), extended both ways.
eye_L LOWER-lid black (below the iris centre by > LOWF * Ri, outside the iris disc, r < 8 mm) on the NOSE side of the line (right
in that view) -> SKIN, any depth; one conforming cut along the line inside those faces gives a straight band end.
Guards: iris, catchlight, upper lash, eye_R, white unchanged.   python tools/a18j_cut.py IN OUT"""
import sys, json, os
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, "tools")
import rv
from pipeline import conforming_cut as CC
SK, BK, WH = 0, 1, 2; LOWF = float(os.environ.get("A18J_LOWF", "0.3"))
P1, P2 = np.array([588., 920.]), np.array([614., 1019.])
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
EXTRA = [k for k in z.files if k not in ("v", "f", "l")]; ARR = [z[k] for k in EXTRA] + [np.arange(len(F))]; lb0 = lb.copy()
sz = np.load("staff_a17z.npz"); AV = np.vstack([V, sz["v"]]); lo, hi = AV.min(0), AV.max(0); c = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
cam = rv.cam_at(c, half, -20, 0, 1400, 2400)
eye, fw, s_, u_ = (np.array(x, float) for x in (cam.eye, cam.f, cam.s, cam.u)); H, Wd = 2400, 1400; fpx = (H / 2) / np.tan(cam.fov / 2)
def proj(P):
    r = P - eye; zc = r @ fw; return np.c_[Wd / 2 + fpx * (r @ s_) / zc, H / 2 - fpx * (r @ u_) / zc]
dl = (P2 - P1) / np.linalg.norm(P2 - P1); nl = np.array([dl[1], -dl[0]])        # nl points right (+x) = nose side
if nl[0] < 0: nl = -nl
side = lambda P: (proj(P) - P1) @ nl                                          # > 0 nose side (px)  # noqa: E731
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
e = json.load(open("a3b_eyes.json"))["eyes"]["eye_L"]; ic = np.array(e["iris_c_ab"]); Ri = float(e["iris_r"])
def lower(Cf, lb_):
    rl = Cf - o; a, b = rl @ eu, rl @ ev; r = np.hypot(a - ic[0], b - ic[1])
    return (lb_ == BK) & (a < 0) & (r > Ri + 0.05) & (r < 8.0) & (b < ic[1] - LOWF * Ri) & (rl @ en > -8)
Cf = V[F].mean(1); cand = lower(Cf, lb)
vs = np.unique(F[cand].ravel()); sv = np.full(len(V), np.nan); sv[vs] = side(V[vs])
V, F, arrs, ncut = CC.split(V, F, sv, [lb] + ARR); lb, ARR = arrs[0], list(arrs[1:]); ORIG = ARR[-1]; ARR = ARR[:-1]
Cf = V[F].mean(1); t = lower(Cf, lb) & cand[ORIG] & (side(Cf) > 0)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
lb[t] = int(os.environ.get("A18J_TO", "0")); ch = lb != lb0[ORIG]
rl = Cf - o; a, b = rl @ eu, rl @ ev; r = np.hypot(a - ic[0], b - ic[1])
INFO = dict(lowf=LOWF, cut_faces=int(ncut), black_to_target_mm2=round(float(ar[t].sum()), 3), faces=int(t.sum()),
            DIFF_non_black=int((ch & (lb0[ORIG] != BK)).sum()), DIFF_iris=int((ch & (r < Ri + 0.05)).sum()), DIFF_eye_R=int((ch & (a > 0)).sum()),
            DIFF_above_lowline=int((ch & (b >= ic[1] - LOWF * Ri)).sum()), DIFF_outer_side=int((ch & (side(Cf) <= 0)).sum()))
print(INFO, flush=True)
d = dict(v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16)); d.update({k: x for k, x in zip(EXTRA, ARR)}); np.savez(sys.argv[2], **d)
json.dump(INFO, open(os.environ.get("A18J_JSON", "a18j_cut.json"), "w"), indent=1)

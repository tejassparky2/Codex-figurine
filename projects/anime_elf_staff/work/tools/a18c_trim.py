"""A18c: white-only trim of eye_L's outer-corner tongue. eye_R's outer white crescent ENDS at outward angle PHI_END (its own frame,
outer = +a, measured: highest outward angle of eye_R white outside the iris, phi < 120). On eye_L (outer = -a, the same angle
mirrored), white faces beyond PHI_END (and below 120 deg, r < 7.5 mm, outside the iris disc) -> BLACK lash, along one conforming
cut on the ray phi = PHI_END. Upper-lash black, iris, catchlight, eye_R: untouched (diffed). Spike-tip scan on the eye_L
accepted lash (figure_a10 skeleton end points outside the ring must be black).   python tools/a18c_trim.py IN OUT"""
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools")); sys.path.insert(0, "tools")
import hmap
from pipeline import conforming_cut as CC
SK, BK, WH = 0, 1, 2; PPM = 60
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
EXTRA = [k for k in z.files if k not in ("v", "f", "l")]; ARR = [z[k] for k in EXTRA] + [np.arange(len(F))]; lb0 = lb.copy()
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; INFO = {}
def grid(V, F, lb, nm, half=7.5):
    ic = np.array(EJ[nm]["iris_c_ab"]); out = -1.0 if nm == "eye_L" else 1.0; ctr = (ic[0] + out * 1.5, ic[1])
    rl = V[F].mean(1) - o; keep = (np.abs(rl @ eu - ctr[0]) < half + 1.5) & (np.abs(rl @ ev - ctr[1]) < half + 1.5) & (rl @ en > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0; W = g["W"]
    jj, ii = np.meshgrid(np.arange(W), np.arange(W)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
    LB = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1); rr = np.hypot(AA - ic[0], BB - ic[1])
    phi = np.degrees(np.arctan2(BB - ic[1], out * (AA - ic[0]))); return g, hit, LB, rr, phi, ic
Ri = float(EJ["eye_L"]["iris_r"])
gR, hR, LBR, rrR, phR, icR = grid(V, F, lb, "eye_R")
wR = (LBR == WH) & (rrR > Ri + 0.1) & (rrR < 7.5) & (phR < 120) & (phR > -60)
lab, _ = ndi.label(wR); sz = ndi.sum(wR, lab, range(1, lab.max() + 1)); wR = lab == (1 + int(np.argmax(sz)))     # the outer crescent
PHI_END = float(np.percentile(phR[wR], 99.5)); INFO["eye_R_outer_white_end_deg"] = round(PHI_END, 1)
g, hit, LB, rr, ph, ic = grid(V, F, lb, "eye_L")
wL = (LB == WH) & (rr > Ri + 0.1) & (rr < 7.5) & (ph < 120) & (ph > -60)
INFO["eye_L_outer_white_end_before_deg"] = round(float(np.percentile(ph[wL], 99.5)), 1)
hfi = np.where(hit, g["h"], -99.0)
win = ((ph > PHI_END - 15) & (ph < 125) & (rr < 7.6) & hit).astype(np.float32); win = ndi.binary_dilation(win > 0, iterations=12).astype(np.float32)
vis = lambda P: ((P - o) @ en > hmap.sample(hfi, g, P, -99.0) - 0.8) & (hmap.sample(win, g, P, 0.0) > 0.5)  # noqa: E731
def phv(P): return np.degrees(np.arctan2((P - o) @ ev - ic[1], -((P - o) @ eu - ic[0])))
vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = phv(V[vm]) - PHI_END
V, F, arrs, _ = CC.split(V, F, sv, [lb] + ARR); lb, ARR = arrs[0], arrs[1:]; ORIG = ARR[-1]; ARR = ARR[:-1]
Cf = V[F].mean(1); vf = vis(V)[F].all(1); pF = phv(Cf); aF, bF = (Cf - o) @ eu, (Cf - o) @ ev; rF = np.hypot(aF - ic[0], bF - ic[1])
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
t = vf & (lb == WH) & (pF > PHI_END) & (pF < 120) & (rF > Ri + 0.05) & (rF < 7.5) & (aF < 0)
lb[t] = BK; INFO["tongue_white_to_black_mm2"] = round(float(ar[t].sum()), 3)
ch = lb != lb0[ORIG]
INFO["DIFF_upper_lash_black_changed"] = int((ch & (lb0[ORIG] == BK)).sum())
INFO["DIFF_iris_catchlight_changed"] = int((ch & (rF < Ri + 0.05)).sum()); INFO["DIFF_eye_R_changed"] = int((ch & (aF > 0)).sum())
INFO["DIFF_non_white_changed"] = int((ch & (lb0[ORIG] != WH)).sum())
# spike-tip scan: skeleton end points of the accepted eye_L lash (figure_a10 black outside the iris, r < 8) must be black now
za = np.load("figure_a10.npz"); gA, hA, LBA, rrA, phA, _ = grid(za["v"].astype(float), za["f"].astype(np.int64), za["l"].astype(np.int64), "eye_L")
lash = (LBA == BK) & (rrA > Ri + 0.3) & (rrA < 8.0); sk = skeletonize(lash)
nb = ndi.convolve(sk.astype(int), np.ones((3, 3), int), mode="constant") - 1; tips = sk & (nb == 1)
ty, tx = np.nonzero(tips); P_ = np.c_[gA["P"][ty, tx]] if "P" in gA else None
gN, hN, LBN, *_ = grid(V, F, lb, "eye_L")
bad = [(int(y), int(x)) for y, x in zip(ty, tx) if LBN[y, x] != BK and not (ndi.binary_dilation(LBN == BK, iterations=2)[y, x])]
INFO["spike_tips"] = int(len(ty)); INFO["spike_tips_not_black"] = len(bad)
print(INFO, flush=True)
d = dict(v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16)); d.update({k: a for k, a in zip(EXTRA, ARR)})
np.savez(sys.argv[2], **d); json.dump(INFO, open("a18c_trim.json", "w"), indent=1)

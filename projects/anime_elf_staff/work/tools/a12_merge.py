"""A12 = merge A10 + A11 (owner circles on a11: skin between/under the outer spikes).  Per eye in the face-frame view:
LASH10 = A10 black outside the iris disc (lash outline the owner accepted: spikes, wings, pockets down to the eyeball);
A11 white (eyeball/ring) stays white; inside LASH10 every A11 SKIN face -> black (one smooth cut on the LASH10 SDF);
lower lashes below ic_b - 1.5 mm as in A11.  Then enclosed skin/white islands in black -> black (a10_islands).
usage (cwd work/): python a12_merge.py  (IN figure_a11.npz, REF figure_a10.npz, OUT figure_a12.npz)"""
import sys, json, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
from pipeline import conforming_cut as CC
SK, BK, WH = 0, 1, 2; PPM = 60; TOL = 0.8; INFO = {}
z = np.load(os.environ.get("IN", "figure_a11.npz")); r = np.load("figure_a10.npz")
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
V0 = r["v"].astype(np.float64); F0 = r["f"].astype(np.int64); L0 = r["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]
area = lambda V, F: np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2  # noqa: E731
sd = lambda m: ndi.gaussian_filter((ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM, 0.04 * PPM)  # noqa: E731


def grid(V, F, ctr, half):
    rl = V[F].mean(1) - o; A_, B_, H_ = rl @ eu, rl @ ev, rl @ en
    keep = (np.abs(A_ - ctr[0]) < half + 1.5) & (np.abs(B_ - ctr[1]) < half + 1.5) & (H_ > -8)
    return hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM)


for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
    ctr = (ic[0] + out * 0.8, ic[1] + 0.3); half = 8.0
    g0 = grid(V0, F0, ctr, half); h0 = g0["fid"] >= 0; LB0 = np.where(h0, L0[np.clip(g0["fid"], 0, None)], -1)
    g = grid(V, F, ctr, half); hit = g["fid"] >= 0; LB = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1); W = g["W"]
    jj, ii = np.meshgrid(np.arange(W), np.arange(W)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
    rr = np.hypot(AA - ic[0], BB - ic[1]); iris = rr < Ri + 0.1
    LASH10 = h0 & (LB0 == BK) & ~iris & (rr < 8.0)
    LASH10 = ndi.binary_opening(LASH10, iterations=1)
    APPLY = LASH10 & (BB > ic[1] - float(os.environ.get("LOWB", "1.5")))   # A13: LOWB=99 = whole outline
    SL = sd(APPLY); hfi = np.where(hit, g["h"], -99.0)
    nearf = ndi.binary_dilation(APPLY, iterations=int(0.3 * PPM)).astype(np.float32)

    def vis(P):
        return ((P - o) @ en > hmap.sample(hfi, g, P, -99.0) - TOL) & (hmap.sample(nearf, g, P, 0.0) > 0.5)
    vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(SL, g, V[vm], 9.0)
    V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    vm = vis(V); fz = vm[F].all(1); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(SL, g, V[vm], 9.0); fL = s_[F].mean(1)
    ar = area(V, F); tob = fz & (fL < 0) & (lb == SK)
    lb[tob] = BK; PROT[tob] = True
    INFO[nm] = dict(skin_to_black_mm2=round(float(ar[tob].sum()), 3))
    print(nm, INFO[nm], flush=True)
np.savez(os.environ.get("OUT", "figure_a12.npz"), v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB, parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
json.dump(INFO, open(os.environ.get("OUT", "figure_a12.npz").replace("figure_", "").replace(".npz", "_merge.json"), "w"), indent=1)

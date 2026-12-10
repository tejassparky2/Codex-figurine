"""A12 checks per eye (faces seen by the face-frame view, within 0.8 mm of the surface):
1 skin inside the A11 ring (eyeball white + iris, holes filled), 2 skin+white inside the lash (A12 black outline outside
the ring), 3 black inside the ring that is not iris, 4 skin inside the A10 lash outline (upper part, b > ic_b - 1.5)."""
import sys, json, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
SK, BK, WH = 0, 1, 2; PPM = 60; TOL = 0.8; OUT = {}
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]
M = {k: np.load(f) for k, f in (("a10", "figure_a10.npz"), ("a11", "figure_a11.npz"), ("a12", os.environ.get("CHK", "figure_a12.npz")))}
V = M["a12"]["v"].astype(float); F = M["a12"]["f"].astype(np.int64); lb = M["a12"]["l"].astype(int)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2


def grid(z, ctr, half=8.0):
    V_, F_ = z["v"].astype(float), z["f"].astype(np.int64); rl = V_[F_].mean(1) - o
    keep = (np.abs(rl @ eu - ctr[0]) < half + 1.5) & (np.abs(rl @ ev - ctr[1]) < half + 1.5) & (rl @ en > -8)
    g = hmap.grid(V_, F_, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); h = g["fid"] >= 0
    return g, np.where(h, z["l"].astype(int)[np.clip(g["fid"], 0, None)], -1)


for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"]); Ri = e["iris_r"]; ctr = (ic[0] + out * 0.8, ic[1] + 0.3)
    g10, L10 = grid(M["a10"], ctr); g11, L11 = grid(M["a11"], ctr); g, L12 = grid(M["a12"], ctr); W = L12.shape[0]
    jj, ii = np.meshgrid(np.arange(W), np.arange(W)); AA = ctr[0] - 8 + (jj + .5) / PPM; BB = ctr[1] + 8 - (ii + .5) / PPM
    rr = np.hypot(AA - ic[0], BB - ic[1]); iris = rr < Ri + 0.1
    wl, _ = ndi.label((L11 == WH) & (rr < 7.5) & ~iris); t = np.unique(wl[ndi.binary_dilation(iris, iterations=3)]); white11 = np.isin(wl, t[t > 0])
    RING = ndi.binary_fill_holes(white11 | iris) & ~iris
    LASH10 = (L10 == BK) & ~iris & (rr < 8.0) & (BB > ic[1] - float(os.environ.get("LOWB", "1.5")))
    LASH12 = (L12 == BK) & ~iris & (rr < 8.0) & ~RING
    hfi = np.where(g["fid"] >= 0, g["h"], -99.0); cF = V[F].mean(1)
    vis = ((cF - o) @ en > hmap.sample(hfi, g, cF, -99.0) - TOL)
    def inside(m, er=0.03):
        mm = ndi.binary_erosion(m, iterations=max(int(er * PPM), 1)) if er > 0 else m
        return vis & (hmap.sample(mm.astype(np.float32), g, cF, 0.0) > 0.99)
    irF = np.hypot((cF - o) @ eu - ic[0], (cF - o) @ ev - ic[1]) < Ri + 0.1
    OUT[nm] = dict(CHECK1_skin_in_ring=round(float(ar[inside(RING) & ~irF & (lb == SK)].sum()), 4),
                   CHECK2_skin_white_in_lash=round(float(ar[inside(LASH12) & ~irF & np.isin(lb, [SK, WH])].sum()), 4),
                   CHECK3_black_in_ring_not_iris=round(float(ar[inside(RING) & ~irF & (lb == BK)].sum()), 4),
                   CHECK4_skin_in_A10_lash_outline=round(float(ar[inside(LASH10) & ~irF & (lb == SK)].sum()), 4))
    if len(sys.argv) > 1 and sys.argv[1] == "--fix":   # boundary leftovers (smoothed cut vs raw mask) -> black
        fx = (inside(LASH10) & ~irF & (lb == SK)) | (inside(LASH12) & ~irF & np.isin(lb, [SK, WH]))
        OUT[nm]["fixed_to_black_mm2"] = round(float(ar[fx].sum()), 4); lb[fx] = BK
    B10all = (L10 == BK) & ~iris & (rr < 8.0)
    side = (AA - ic[0]) * out
    for reg, m in (("upper", BB >= ic[1]), ("lower", BB < ic[1])):
        for sd_, ms in (("inner", side < -1.5), ("mid", np.abs(side) <= 1.5), ("outer", side > 1.5)):
            OUT[nm][f"A10black_now_skin_{reg}_{sd_}"] = round(float(ar[inside(B10all & m & ms) & ~irF & (lb == SK)].sum()), 4)
    print(nm, OUT[nm], flush=True)
json.dump(OUT, open(os.environ.get("CHK", "figure_a12.npz").replace("figure_", "").replace(".npz", "_checks.json"), "w"), indent=1)
if len(sys.argv) > 1 and sys.argv[1] == "--fix":
    d = dict(M["a12"]); d["l"] = lb.astype(np.int16); np.savez(os.environ.get("CHK", "figure_a12.npz"), **d); print("fixed saved")

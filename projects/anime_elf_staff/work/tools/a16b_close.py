"""A16b: outer-corner liner by morphological closing of the lash black (upper wing + lower bumps + A16 band) in the
front-view eye window, skin only -> black; R = smallest of RS leaving no skin pocket > 0.2 mm deep (both eyes same R);
SDF + gaussian smoothing of the outer boundary, union with the original black (tips kept); thin white slivers in the
lower band end -> black.  IN OUT"""
import sys, json, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
from pipeline import conforming_cut as CC
SK, BK, WH = 0, 1, 2; PPM = 60
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; INFO = {}
def disk(r):
    k = int(round(r * PPM)); y, x = np.mgrid[-k:k + 1, -k:k + 1]; return x * x + y * y <= k * k
G = {}
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
    ctr = (ic[0] + out * 2.0, ic[1] - 0.5); half = 6.0
    rl = V[F].mean(1) - o; keep = (np.abs(rl @ eu - ctr[0]) < half + 1.5) & (np.abs(rl @ ev - ctr[1]) < half + 1.5) & (rl @ en > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0; Wg = g["W"]
    hf = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))); hfi = np.where(hit, hf, -99.0)
    jj, ii = np.meshgrid(np.arange(Wg), np.arange(Wg)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
    rr = np.hypot(AA - ic[0], BB - ic[1]); LB = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1)
    phi = np.degrees(np.arctan2(BB - ic[1], (AA - ic[0]) * out))
    zone = hit & (rr > Ri + 0.15) & (rr < 7.5) & (phi > -75) & (phi < 70)
    K = (LB == BK) & zone; Kb = np.pad(K, 50)
    G[nm] = dict(g=g, hfi=hfi, LB=LB, zone=zone, K=K, Kb=Kb, phi=phi, rr=rr, hit=hit, ic=ic, Ri=Ri, out=out, AA=AA, BB=BB)
    hull = ndi.binary_closing(Kb, structure=disk(1.6))[50:-50, 50:-50] & zone & (LB == SK)
    for R in (0.7, 0.9, 1.1):
        Kc = ndi.binary_closing(Kb, structure=disk(R))[50:-50, 50:-50] & zone
        resid = hull & ~Kc; depth = float(ndi.distance_transform_edt(resid).max() * 2 / PPM) if resid.any() else 0.0
        G[nm][R] = (Kc, depth); print(nm, "R", R, "pocket depth", round(depth, 3), flush=True)
RS = [R for R in (0.7, 0.9, 1.1) if all(G[nm][R][1] <= 0.2 for nm in G)]; R = RS[0] if RS else 1.1
INFO["R"] = R
for nm, d in G.items():
    g, hfi, LB, zone, K, phi, rr = d["g"], d["hfi"], d["LB"], d["zone"], d["K"], d["phi"], d["rr"]
    Kc = d[R][0]
    Sd = ndi.gaussian_filter((ndi.distance_transform_edt(~Kc) - ndi.distance_transform_edt(Kc)) / PPM, 0.06 * PPM)
    Nb = ((Sd < 0) | K) & zone
    Nb = ndi.binary_fill_holes(Nb | ((LB == WH) & zone) | (rr <= d["Ri"] + 0.15)) & zone & ~(LB == WH) | Nb
    T = Nb & (LB == SK)
    # thin white slivers at the lower band end
    Wm = (LB == WH); sl = Wm & zone & ~ndi.binary_opening(Wm, iterations=3) & (phi < -35) & ndi.binary_dilation(K, iterations=4)
    T |= sl; np.savez(f"a6/a16b_dbg_{nm}.npz", T=T, LB=LB, zone=zone, Kc=Kc)
    if os.environ.get("DBGONLY"): continue
    INFO[nm] = dict(skin_to_black_px_mm2=round(float((T & (LB == SK)).sum() / PPM ** 2), 3), sliver_px_mm2=round(float(sl.sum() / PPM ** 2), 4))
    # corner width along phi = 0 and -30 (front-view mm): black run from the white edge outward
    for ang in (0, -30):
        t = np.radians(ang); w = 0; started = False
        for s in np.arange(d["Ri"], 7.5, 1 / PPM):
            a = d["ic"][0] + d["out"] * s * np.cos(t); b = d["ic"][1] + s * np.sin(t)
            j = int((a - (g_ := g)["ab"][0] + 6.0) * PPM) if "ab" in g else int((a - (d["AA"][0, 0] - .5 / PPM)) * PPM); i = int(((d["BB"][0, 0] + .5 / PPM) - b) * PPM)
            if not (0 <= i < LB.shape[0] and 0 <= j < LB.shape[1]): break
            isb = Nb[i, j] or (LB[i, j] == BK)
            if isb and (started or LB[i - 0, j] != WH): started = True; w += 1
            elif started: break
        INFO[nm][f"width_phi{ang}_mm"] = round(w / PPM, 2)
    S = ndi.gaussian_filter((ndi.distance_transform_edt(~T) - ndi.distance_transform_edt(T)) / PPM, 0.03 * PPM)
    near = ndi.binary_dilation(T, iterations=12).astype(np.float32)
    vis = lambda P: ((P - o) @ en > hmap.sample(hfi, g, P, -99.0) - 0.8) & (hmap.sample(near, g, P, 0.0) > 0.5)  # noqa: E731
    vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0)
    V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(S, g, V[vm], 9.0); fS = s_[F].mean(1)
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    tb = vm[F].all(1) & (fS < 0) & np.isin(lb, [SK, WH]) & (lb != 3) & (lb != 5)
    lb[tb] = BK; PROT[tb] = True; INFO[nm]["to_black_mm2"] = round(float(ar[tb].sum()), 3)
    print(nm, INFO[nm], flush=True)
np.savez(sys.argv[2], v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB, parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
json.dump(INFO, open("a16b_close.json", "w"), indent=1)

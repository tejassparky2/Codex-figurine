"""A5 circle 3 (eyes): the sculpted LOWER lash tips and the OUTER-corner lash spikes are skin in A4; the art has thin
black lower lashes and lashes at the outer corners. Black ONLY on the sculpted ridges (relief = band-pass height,
couple_green_saree relief.py) - conforming cut on the vertex relief iso-line THR, so the black follows the clay.
Region per eye: ellipse round the iris centre (face frame a3_color.json + a3b_eyes.json), skin faces only, lower half
(b < BMAX) or outer side; eye whites / iris / catchlight / liner never relabelled (only label 0 -> 1).
usage (cwd work/): a5_lash.py in.npz out.npz [THR ITERS] [STAGE=debug|apply]"""
import os, sys, json, numpy as np
from pathlib import Path
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "projects/couple_green_saree/color_r1/work")); import relief as RL
from pipeline import conforming_cut as CC
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
IN, OUT = sys.argv[1], sys.argv[2]
THR = float(sys.argv[3]) if len(sys.argv) > 3 else 0.06; IT = int(sys.argv[4]) if len(sys.argv) > 4 else 20
STG = os.environ.get("STAGE", "apply")
z = dict(np.load(IN)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
J = json.load(open("a3_color.json"))["face_frame"]; o = np.array(J["o"]); eu, ev, en = (np.array(J[k]) for k in ("right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]
c = V[F].mean(1); rel = c - o; ra, rb, rn = rel @ eu, rel @ ev, rel @ en
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
reg = np.zeros(len(F), bool); side = np.zeros(len(F), np.int8)
for nm, e in EJ.items():
    ia, ib = e["iris_c_ab"]; hw = e["opening_width"] / 2 + 3.0; hh = e["opening_height_at_iris"] / 2 + 2.6
    outer = np.sign(ia)                       # outer corner is away from the nose
    da, db = ra - ia, rb - ib
    ell = (da / hw) ** 2 + (db / hh) ** 2 < 1
    lower = db < -0.25 * hh
    outer_side = (da * outer) > 0.55 * (e["opening_width"] / 2)
    m = ell & (lower | outer_side) & (rn > -6)
    reg |= m; side[m] = 1 if nm == "eye_L" else 2
fz = reg | ((np.abs(ra) < 16) & (np.abs(rb) < 9) & (rn > -6))
r = RL.relief(V, F, fz, IT)
with np.errstate(all="ignore"):
    fr = np.nanmean(r[F], 1)
cand = reg & (L == 0) & (fr > THR)
# components of candidates; keep >= AMIN mm2 (sculpted tips), drop dust
ids = np.flatnonzero(cand); n = len(ids)
vf = coo_matrix((np.ones(3 * n), (F[ids].ravel(), np.repeat(np.arange(n), 3))), shape=(len(V), n)).tocsr()
_, cl = connected_components(vf.T @ vf, directed=False)
a = np.bincount(cl, ar[ids])
AMIN, AMAX = 0.04, 1.5                      # sculpted tips; the big low-relief cheek patches (coarse mesh) are dropped
okc = (a >= AMIN) & (a <= AMAX)
cand = np.zeros(len(F), bool); cand[ids[okc[cl]]] = True
print("THR", THR, "kept comps", int(okc.sum()), "kept mm2", round(float(a[okc].sum()), 2), "areas", np.sort(a)[::-1][:30].round(2).tolist())
if STG == "debug":
    DL = L.copy().astype(np.int16); DL[DL == 5] = 3; DL[cand] = 8; DL[reg & ~cand & (L == 0)] = 9
    lk = rv.Look(V, F, DL); t = []
    for nm, e in EJ.items():
        p = o + e["iris_c_ab"][0] * eu + e["iris_c_ab"][1] * ev
        for y in (-14, 21, -49 if nm == "eye_L" else 49):
            t.append(rv.label(lk.shot(p, 6, yaw=y, W=420, mode="flat")[0], f"{nm} y{y} thr{THR}"))
    rv.grid(t, 3).save(f"renders/a5dbg_lash_{THR}.png"); sys.exit()
# conforming cut at relief == THR on vertices of the region (only where a candidate face touches)
cv = np.unique(F[ids[okc[cl]]])
near = np.zeros(len(V), bool); near[cv] = True
# grow one ring so the iso-line can close around each tip
ring = np.unique(F[np.flatnonzero(reg & np.any(near[F], 1))])
sv = np.full(len(V), np.nan); sv[ring] = r[ring] - THR
pid = np.arange(len(F))
V2, F2, arrs, ncut = CC.split(V, F, sv, [L, pid]); L2, pid = arrs
r2 = np.full(len(V2), np.nan); r2[:len(V)] = r; r2[len(V):] = THR
with np.errstate(all="ignore"):
    fr2 = np.nanmean(r2[F2], 1)
c2 = V2[F2].mean(1); rel2 = c2 - o
ar2 = np.linalg.norm(np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]), axis=1) / 2
src_ok = np.isin(pid, ids[okc[cl]]) | (np.isin(pid, np.flatnonzero(reg)) & np.any(np.isin(F2, np.arange(len(V), len(V2))), 1))
tob = reg[pid] & (L2 == 0) & (fr2 > THR) & src_ok
L2[tob] = 1
E = np.sort(np.r_[F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
info = dict(thr=THR, iters=IT, cut_faces=int(ncut), skin_to_black_mm2=round(float(ar2[tob].sum()), 2),
            per_eye={nm: round(float(ar2[tob & (side[pid] == k)].sum()), 2) for nm, k in (("eye_L", 1), ("eye_R", 2))},
            edges_not2=int((cnt != 2).sum()), faces=int(len(F2)))
print(json.dumps(info))
out = {k: z[k] for k in z}
for k in ("rgb", "parent", "kind", "protect"):
    if k in z and len(z[k]) == len(F):
        out[k] = z[k][pid]
if "protect" in out:
    out["protect"] = out["protect"] | tob
out.update(v=V2.astype(np.float32), f=F2.astype(np.int32), l=L2.astype(np.int16))
np.savez(OUT, **out); json.dump(info, open("a5_lash.json", "w"), indent=1)

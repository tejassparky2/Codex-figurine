"""t19_fixes.py IN.npz OUT.npz : r8e small items.
 (2) her LEFT eye outer corner, lash end seen as a black tab at L20 e7: the band end is SQUARED - conforming cut along the line a = A_END
     (face frame, env A_END, default 8.99 = 0.05 inside the sculpted corner 9.04) within 1.0 mm of the corner, any depth to 1.5 mm; black past it -> skin.
 (3) the ~0.3 mm black chip under the hair edge seen at yaw -35 (her right temple): raster of the region seen from yaw -35 (25 px/mm ... 80 px/mm),
     black teeth = black minus its opening by a 0.2 mm disc, pieces < 0.12 mm2 that touch skin -> skin (the clay there is forehead skin)."""
import sys, os, json
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
os.environ.setdefault("IRIS_DA", "0.46")
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
fk = [k for k in extra if len(extra[k]) == len(F)]; arrs = [L] + [extra[k] for k in fk]; rep = {}
o, eu, ev, en = fgrid.frame(); A_END = float(os.environ.get("A_END", 8.99)); ao, bo = f3.EYES["r"]["outer"]
qv = V - o; aV, bV, hV = qv @ eu, qv @ ev, qv @ en; C = V[F].mean(1); q = C - o
keep = (np.abs(q @ eu - ao) < 3) & (np.abs(q @ ev - bo) < 3) & (np.linalg.norm(q, axis=1) < 16)
g = fgrid.grid(V, F, keep, o, eu, ev, en, ao - 2, ao + 2, bo - 2, bo + 2, 50); hm = fgrid.sample(np.where(np.isfinite(g["h"]), g["h"], -99.0), g, V, -99)
vm = np.flatnonzero((np.hypot(aV - ao, bV - bo) < 1.1) & (hV > hm - 1.6)); sv = np.full(len(V), np.nan); sv[vm] = A_END - aV[vm]
V, F, arrs, ncut = f3.cut_split(V, F, sv, arrs, tmin=0.06); L = arrs[0]
C = V[F].mean(1); q = C - o; ac, bc, hc = q @ eu, q @ ev, q @ en; hm = fgrid.sample(np.where(np.isfinite(g["h"]), g["h"], -99.0), g, C, -99); A1 = f3.areas(V, F)
m = (np.hypot(ac - ao, bc - bo) < 1.0) & (hc > hm - 1.5) & (ac > A_END) & (L == 1)
L[m] = 0; rep["lash_end_squared"] = {"cuts": int(ncut), "black->skin_mm2": round(float(A1[m].sum()), 4)}
# the black tab at the lash end sits on a thin clay blade: black faces near the corner whose inward ray leaves the clay within THIN mm -> skin
from qa_az import render as RD
THIN = float(os.environ.get("THIN", 0.15)); Nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); Nf /= np.maximum(np.linalg.norm(Nf, axis=1, keepdims=True), 1e-30)
near = np.flatnonzero((np.hypot(ac - ao, bc - bo) < 1.2) & (hc > hm - 2.0)); em = RD.EmbreeIds(V, F[near])
cand = near[L[near] == 1]; pr, di = em.cast(C[cand] - 0.003 * Nf[cand], -Nf[cand]); thin = cand[np.where(pr >= 0, di, np.inf) < THIN]
L[thin] = 0; rep["lash_end_blade_black->skin_mm2"] = round(float(A1[thin].sum()), 4)
# (3) chip at yaw -35
th = np.radians(35); nrm = np.array([-np.sin(th), -np.cos(th), 0.0]); rgt = np.array([np.cos(th), -np.sin(th), 0.0]); up = np.array([0, 0, 1.0])
cen = np.array([float(x) for x in os.environ.get("CHIP_C", "-39.0,-41.0,132.5").split(",")]); RB = float(os.environ.get("CHIP_R", 3.0))
kp = np.linalg.norm(C - cen, axis=1) < RB + 2
gg = fgrid.grid(V, F, kp, cen, rgt, up, nrm, -RB, RB, -RB, RB, 80); fid = gg["fid"]; lab = np.where(fid >= 0, L[np.clip(fid, 0, None)], -1)
Bk = lab == 1; Sk = lab == 0; rr = int(round(0.2 * 80)); yy, xx = np.mgrid[-rr:rr + 1, -rr:rr + 1]; disk = xx * xx + yy * yy <= rr * rr
teeth = Bk & ~ndi.binary_opening(Bk, structure=disk); lb, n = ndi.label(teeth); fix = np.zeros(len(F), bool); pieces = []
for i in range(1, n + 1):
    pc = lb == i; area = pc.sum() / 80 / 80
    if area < float(os.environ.get("CHIP_MAX", 0.12)) and (ndi.binary_dilation(pc, iterations=2) & Sk).sum() > 0.3 * ndi.binary_dilation(pc, iterations=2).sum() - pc.sum() * 0 and area > 0.004:
        ids = np.unique(fid[pc]); ids = ids[ids >= 0]; fix[ids] = True; pieces.append(round(float(area), 4))
fix &= (L == 1); L[fix] = 0
rep["hair_edge_chips"] = {"pieces_mm2": pieces, "faces": int(fix.sum()), "black->skin_mm2": round(float(A1[fix].sum()), 4)}
print(json.dumps(rep))
out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
for k, arr in zip(fk, arrs[1:]): out[k] = arr
for k in extra:
    if k not in out: out[k] = extra[k]
np.savez(sys.argv[2], **out)

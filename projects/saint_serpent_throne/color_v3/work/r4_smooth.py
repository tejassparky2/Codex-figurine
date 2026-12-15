"""r4 edge clean-up by a surface ball-majority filter (owner r3 review): white flakes on the V stem side walls (seen at
yaw +-35) and the ~0.5 mm orange teeth on the robe fold next to the lap fingers (yaw +35). For each face of the two
labels inside the box and within R of their boundary: label = the area-weighted majority of the faces within R (3D).
Teeth / flakes narrower than ~R flip; straight edges stay. usage: r4_smooth.py SRC DST"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
sys.path[:0] = ["../../../../scripts"]
import meshops, pal
z = np.load(sys.argv[1]); V, F, L, cap = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64).copy(), z["cap"].astype(bool)
c = V[F].mean(1); fn, ar = meshops.face_normals_areas(V, F)
fa, fb, _ = meshops.face_adjacency(F, len(V))
rep = {}
def smooth(name, box, A, B, R, steep=None, iters=2):
    tot = 0.0
    for _ in range(iters):
        m = box & np.isin(L, [A, B]) & ~cap
        if steep is not None: m &= steep
        bd = np.zeros(len(F), bool); e = (L[fa] != L[fb]) & np.isin(L[fa], [A, B]) & np.isin(L[fb], [A, B]); bd[fa[e]] = True; bd[fb[e]] = True
        cand = np.flatnonzero(m & (cKDTree(c[bd]).query(c, workers=-1, distance_upper_bound=R)[0] < R)) if bd.any() else np.array([], int)
        if not len(cand): break
        pool = np.flatnonzero(box & np.isin(L, [A, B]) & ~cap); T = cKDTree(c[pool])
        nb = T.query_ball_point(c[cand], R, workers=-1)
        fracA = np.array([ar[pool[n]][L[pool[n]] == A].sum() / max(ar[pool[n]].sum(), 1e-12) for n in nb])
        new = np.where(fracA > 0.5, A, B); chg = new != L[cand]
        L[cand[chg]] = new[chg]; tot += float(ar[cand[chg]].sum())
    rep[name] = {"changed_mm2": round(tot, 3)}
# 1 V stem side walls / eye zone: steep faces only (the walls the front projection labels badly)
boxV = (np.abs(c[:, 0]) < 9.5) & (c[:, 2] > 113.5) & (c[:, 2] < 123) & (c[:, 1] < 2)
if len(sys.argv) <= 4 or sys.argv[4] not in ("lap-only", "face"): smooth("V_walls_white_skin", boxV, pal.WHITE, pal.SKIN, 0.15, steep=np.abs(fn[:, 1]) < 0.6)
# v3 face mode (the clay eye trace found no lid-rim crescents on the new sculpt -> texture eyes kept, edges smoothed):
# white|skin on the namam V + eye almonds and black|white on the pupils, all faces, ball radius RF
if len(sys.argv) > 4 and sys.argv[4] == "face":
    RF = float(sys.argv[5]) if len(sys.argv) > 5 else 0.25
    boxF = (np.abs(c[:, 0]) < 12) & (c[:, 2] > 106) & (c[:, 2] < 134) & (c[:, 1] < 0)
    smooth("face_white_skin", boxF, pal.WHITE, pal.SKIN, RF, iters=3)
    boxE = (np.abs(c[:, 0]) < 9.5) & (c[:, 2] > 112) & (c[:, 2] < 122) & (c[:, 1] < -4)
    smooth("pupil_black_white", boxE, pal.BLACK, pal.WHITE, 0.8 * RF, iters=3)
    smooth("namam_orange_skin", boxF, pal.ORANGE, pal.SKIN, RF, iters=2)
# 2 lap: robe fold next to the left-end fingers
boxL = (np.abs(c[:, 0]) < 16) & (c[:, 2] > 46) & (c[:, 2] < 66) & (c[:, 1] < -6)   # v3: whole lap box
RL = float(sys.argv[3]) if len(sys.argv) > 3 else 0.35
smooth("lap_orange_skin", boxL, pal.ORANGE, pal.SKIN, RL, iters=3)
print(json.dumps(rep)); json.dump(rep, open("r4_smooth.json", "w"), indent=1)
out = {k: z[k] for k in z.files}; out["l"] = L.astype(np.int8)
np.savez(sys.argv[2], **out)

"""A3e fix 2 (image pass): black specks around the L eye that render DETACHED from the lash band (small black image
components, iris faces excluded) at yaws -74..46 / elev -20..20 and never part of the band in any view -> SKIN.
Edits figure_a3e.npz in place (one round)."""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from scipy import ndimage as ndi
z = dict(np.load("figure_a3e.npz")); V, F = z["v"], z["f"]; lb = z["l"].astype(np.int16)
J = json.load(open("a3_color.json")); o = np.array(J["face_frame"]["o"]); eu = np.array(J["face_frame"]["right"]); ev = np.array(J["face_frame"]["up"])
EJ = json.load(open("a3b_eyes.json")); Ri = EJ["eyes"]["eye_L"]["iris_r"]
cF = V[F].mean(1).astype(float); rel = cF - o; A = rel @ eu; B = rel @ ev
ic = np.array(EJ["eyes"]["eye_L"]["iris_c_ab"]); p = o + ic[0] * eu + ic[1] * ev
iris = np.hypot(A - ic[0], B - ic[1]) < Ri + 0.05
okF = (np.hypot(A - ic[0], B - ic[1]) < 11.0) & (A < 0) & ~iris
HALF, W = 6.5, 900; ppm = W / (2 * HALF); AMAX = float(sys.argv[1]) if len(sys.argv) > 1 else 0.25
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]).astype(float), axis=1) / 2
tot = np.zeros(len(F), bool); log = []
seen_big = np.zeros(len(F), bool)
for rnd in range(1):
    lk = rv.Look(V, F, lb); flag = np.zeros(len(F), bool)
    for el in (-20, 0, 20):
        for yw in range(-74, 47, 15):
            ids, _ = lk.ids(p, HALF, yaw=yw, elev=el, W=W)
            ids = np.asarray(ids).astype(np.int64); hitm = (ids >= 0) & (ids < len(F))
            lab = np.full(ids.shape, -1, np.int16); lab[hitm] = lb[ids[hitm]]
            blk = (lab == 1); blk[hitm] &= ~iris[ids[hitm]]
            cc, nc = ndi.label(blk, structure=np.ones((3, 3)))
            if nc == 0:
                continue
            sz = ndi.sum(np.ones_like(cc), cc, np.arange(1, nc + 1)) / ppm ** 2
            small = np.flatnonzero(sz < AMAX) + 1
            big = np.isin(cc, np.flatnonzero(sz >= AMAX) + 1) & hitm; seen_big[np.unique(ids[big])] = True
            m = np.isin(cc, small) & hitm
            f_ = np.unique(ids[m]); f_ = f_[okF[f_] & (lb[f_] == 1)]
            if len(f_):
                flag[f_] = True; log.append(dict(rnd=rnd, yaw=yw, elev=el, comps=int(len(small)), faces=int(len(f_)), mm2=round(float(ar[f_].sum()), 4)))
    flag &= ~seen_big            # a face that is part of the lash band in ANY view (spikes seen from the front) stays
    lb[flag] = 0; tot |= flag
print(json.dumps(log)); print("fleck faces", int(tot.sum()), "mm2", round(float(ar[tot].sum()), 4))
z["l"] = lb; np.savez("figure_a3e.npz", **z)
Jx = json.load(open("a3e_fix.json")); Jx["fix2b_L_detached_specks_black_to_skin_mm2"] = round(float(ar[tot].sum()), 4)
Jx["fix2b_faces"] = int(tot.sum()); Jx["fix2b_log"] = log
Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
Jx["figure"]["edges_not2"] = int((cnt != 2).sum())
Jx["figure"]["area_mm2"] = {nm: round(float(ar[lb == k].sum()), 1) for k, nm in ((0, "skin"), (1, "black"), (2, "white"), (3, "gold"), (5, "gem"))}
json.dump(Jx, open("a3e_fix.json", "w"), indent=1, default=float)

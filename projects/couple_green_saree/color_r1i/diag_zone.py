import json, numpy as np
from scipy.spatial import cKDTree
import r1i_lib as RL
from r1i_lib import hc, r6
seed = json.load(open(RL.WORK / "seed.json"))
for who in ("groom","bride"):
    z = hc.load(who, RL.WORK / f"{who}_i2a.npz")
    eye = np.load(RL.WORK / f"{who}_i1_eye.npy"); frame = np.load(RL.WORK / f"{who}_i1_frame.npy")
    V, F, L = z["V"], z["f"].astype(np.int64), z["l"].astype(np.int64)
    cen = V[F].mean(1); _, ar = r6.normals(V, F)
    fx_eye = r6.design_fixed(V, F, eye, 0.4, cen); cap = z["cap"].astype(bool)
    ei, ej = RL.face_adj(F); Lc = np.where(frame, 9, L); _, cc0 = RL.label_cc(Lc, ei, ej)
    targets = [np.array(seed[f"{who}_targets"][s]) for s in ("R", "L")]
    cids = RL.brow_component_ids(cen, Lc, cc0, targets)
    isb = np.isin(cc0, cids); oth = (L == 1) & ~isb
    d_oth = cKDTree(cen[oth]).query(cen, workers=-1, distance_upper_bound=3)[0]
    d_b = cKDTree(cen[isb]).query(cen, workers=-1, distance_upper_bound=3)[0]
    h = (d_b < 1.35) & np.isin(L, [0, 1])
    print(who, "halo", h.sum(), round(ar[h].sum(),2), "| d_oth>0.8", (h & (d_oth > 0.8)).sum(), "| ~eyefix", (h & (d_oth > 0.8) & ~fx_eye).sum(),
          "| ~cap", (h & (d_oth > 0.8) & ~fx_eye & ~cap).sum(), "| ~frame", (h & (d_oth > 0.8) & ~fx_eye & ~cap & ~frame).sum(),
          "brow faces", isb.sum(), round(ar[isb].sum(),2), "eye-fixed brow faces", (isb & fx_eye).sum(), "cap in halo", (h & cap).sum())
    # what other black is near
    near = oth & (d_b < 1.5)
    print("  other black within 1.5 mm of brow:", near.sum(), round(ar[near].sum(),3), "frame part", (near & frame).sum())

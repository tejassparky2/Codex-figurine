"""f10_arms.py IN OUT : camera man glasses ARMS thicker on the INNER side only (toward the head, hidden from the front), the family-4 boy
method (projects/family_four_heart/ready/s6_glasses.py, itself a copy of birthday_dad_three_men/ready/s1_glasses.py) with this model's boxes.
Rays along x from outside: first hit = the arm's outer side, t2 = arm thickness, t3 = gap to the head behind it; the arm grows inward to TH,
and where the head is within want + 0.5 mm it is joined to the head (+0.3 mm into it).  Only the free arm (y -19.6 .. hair), 0.12 mm inside its
own side outline.  New faces = frame grey (label 3).  Owner 2026-12-21: "See how we made previously all glass frames strong follow that"."""
import sys, numpy as np
from scipy import ndimage
R = "C:/Users/tejas/Documents/figurines"; sys.path[:0] = [R + "/scripts", R + "/projects/couple_green_saree/color_v8/ready/glasses"]
import raycam, fragile_fix as FX
z = np.load(sys.argv[1]); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64).copy()
GREY = 3; TH = 1.65; VX = .06
def cast(s, p, d):
    r = s.run(p.astype(np.float32), np.repeat(np.float32([d]), len(p), 0), output=1); return r["geomID"] >= 0, r["tfar"].astype(float), r["primID"].astype(np.int64)
sc = raycam.scene_of(V, F)
#            name   x0   sg   y0     y1    z0     z1     xa      xb
for nm, x0, sg, y0, y1, z0_, z1_, xa, xb in (("left", -30, 1, -19.6, -6.2, 121.2, 126.0, -16.6, -13.4),
                                             ("right", 30, -1, -19.8, -9.5, 118.8, 122.8, 13.4, 17.2)):
    TH = 1.65   # v6 tried left 2.0 + box down to z 118.6: grey block inside the left lens from the front -> REJECTED
    Y = np.arange(y0, y1, VX); Z = np.arange(z0_, z1_, VX); yy, zz = np.meshgrid(Y, Z, indexing="ij")
    P = np.c_[np.full(yy.size, float(x0)), yy.ravel(), zz.ravel()]; d = [sg, 0, 0]
    h1, t1, p1 = cast(sc, P, d); Q = P.copy(); Q[:, 0] += sg * (t1 + 1e-3); h2, t2, _ = cast(sc, Q, d); Q[:, 0] += sg * (t2 + 1e-3); h3, t3, _ = cast(sc, Q, d)
    x1 = P[:, 0] + sg * t1
    arm = h1 & h2 & (L[np.clip(p1, 0, None)] == GREY) & (x1 > xa) & (x1 < xb) & (t2 < 1.55)
    arm = ndimage.binary_erosion(ndimage.binary_opening(arm.reshape(yy.shape), iterations=3), iterations=1).ravel()   # arms only ~1.3 mm tall here
    if not arm.any(): print(nm, "no arm found"); continue
    gap = np.where(h3, t3, 9.); want = np.maximum(TH - t2, 0); joins = gap < want + .5; add = np.where(joins, gap + .3, want)
    add = np.where(arm, add, 0); G = lambda q: ndimage.gaussian_filter(q.reshape(yy.shape), 4).ravel()
    add = np.where(arm, G(add) / np.maximum(G(arm.astype(float)), 1e-6), 0)
    a0 = t1 + t2 - .2; a1 = t1 + t2 + add; lo, hi = a0[arm].min() - 4 * VX, a1[arm].max() + 4 * VX; X = np.arange(lo, hi, VX)
    fill = (arm[:, None] & (X[None] >= a0[:, None]) & (X[None] <= a1[:, None])).reshape(*yy.shape, len(X)); fill = np.pad(fill, ((3, 3), (3, 3), (0, 0)))
    Wv, ff = FX._mesh_fill(fill, np.array([x0 + sg * lo, y0 - 3 * VX, z0_ - 3 * VX]), (np.array([0, 1., 0]), np.array([0, 0, 1.]), np.array([sg * 1., 0, 0])))
    print(nm, "arm mm2", round(arm.sum() * VX ** 2, 1), "thick", round(float(np.median(t2[arm])), 2), "->", round(float(np.median((t2 + add)[arm])), 2),
          "joined", round(float((joins & arm).sum() / arm.sum()), 2))
    V, F, L, _ = FX._union(V, F, L, {}, Wv, ff, GREY, print); sc = raycam.scene_of(V, F); V = np.asarray(V); F = np.asarray(F).astype(np.int64); L = np.asarray(L)
np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L.astype(np.int16), protect=np.zeros(len(F), bool))

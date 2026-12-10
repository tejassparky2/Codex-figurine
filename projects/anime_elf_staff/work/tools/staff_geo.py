"""Staff geometry on raw150.npz in the axis frame: refined axis, orb, crescent medial line, ribbon."""
import sys, json, numpy as np, scipy.sparse as sp, scipy.sparse.csgraph as cg
z = np.load("raw150.npz"); v = z["v"].astype(np.float64); f = z["f"].astype(np.int64); L = z["l"]
ax = json.load(open("staff_axis.json")); m = np.array(ax["centre"]); d = np.array(ax["dir"])
# refine: line through rod-bin centres (red, r<3.5, t in [-60,37] excluding hands)
fc = v[f].mean(1); w = fc - m; t = w @ d; perp = w - np.outer(t, d); r = np.linalg.norm(perp, axis=1)
cen = []
for t0 in np.arange(-60, 38, 2.0):
    if -27 <= t0 <= 13: continue          # hands / ribbon top
    s = (L == 5) & (r < 3.0) & (t >= t0) & (t < t0 + 2)
    if s.sum() > 100: cen.append(m + (t0 + 1) * d + perp[s].mean(0))
cen = np.array(cen); mc = cen.mean(0); _, _, vt = np.linalg.svd(cen - mc, full_matrices=False); d2 = vt[0] * np.sign(vt[0][2])
res = np.linalg.norm((cen - mc) - np.outer((cen - mc) @ d2, d2), axis=1)
print("refined axis", d2.round(4), "centre", mc.round(2), "bin-centre residual max %.2f mean %.2f" % (res.max(), res.mean()))
m, d = mc, d2
w = v - m; tv = w @ d; pv = w - np.outer(tv, d); rv = np.linalg.norm(pv, axis=1)
# bodies
nv = len(v); A = sp.coo_matrix((np.ones(len(f) * 3), (np.r_[f[:, 0], f[:, 1], f[:, 2]], np.r_[f[:, 1], f[:, 2], f[:, 0]])), shape=(nv, nv))
nc, lab = cg.connected_components(A, directed=False); small = lab != np.bincount(lab).argmax()
orb = v[small]; oc = (orb.min(0) + orb.max(0)) / 2; orad = np.linalg.norm(orb - oc, axis=1)
print("orb centre", oc.round(2), "radius %.2f..%.2f" % (orad.min(), orad.max()), "t", round(float((oc - m) @ d), 2), "off axis", round(float(np.linalg.norm((oc - m) - ((oc - m) @ d) * d)), 2))
# rod extent: lowest point near axis (finial tip), collar
near = rv < 4
print("staff t min (tip) %.2f" % tv[near].min(), "point", v[near][tv[near].argmin()].round(2))
# crescent = gold faces with t > 50 (outside the orb)
gold_v = np.zeros(nv, bool); gold_v[f[L == 3].ravel()] = True
cres = gold_v & (tv > 52) & ~small
P = v[cres]; print("crescent verts", len(P), "t range %.1f..%.1f" % (tv[cres].min(), tv[cres].max()))
# plane of crescent: PCA
pc = P.mean(0); _, s, vt = np.linalg.svd(P - pc, full_matrices=False); nrm = vt[2]
print("crescent plane normal", nrm.round(3), "sv", s.round(1))
# fit circle in plane
e1, e2 = vt[0], vt[1]; X = np.c_[(P - pc) @ e1, (P - pc) @ e2]
Am = np.c_[2 * X, np.ones(len(X))]; b = (X ** 2).sum(1); sol = np.linalg.lstsq(Am, b, rcond=None)[0]
c2 = sol[:2]; R = np.sqrt(sol[2] + c2 @ c2); C = pc + c2[0] * e1 + c2[1] * e2
ang = np.arctan2(X[:, 1] - c2[1], X[:, 0] - c2[0]); rad = np.linalg.norm(X - c2, axis=1); hgt = (P - pc) @ nrm
print("circle centre", C.round(2), "R %.2f" % R, "dist orb-centre->circle centre %.2f" % np.linalg.norm(C - oc))
med = []
for a0 in np.arange(-np.pi, np.pi, np.radians(6)):
    s = (ang >= a0) & (ang < a0 + np.radians(6))
    if s.sum() < 30: continue
    rr = rad[s]; hh = hgt[s]
    med.append(dict(a=float(a0 + np.radians(3)), r_in=float(np.percentile(rr, 2)), r_out=float(np.percentile(rr, 98)),
                    h_lo=float(np.percentile(hh, 2)), h_hi=float(np.percentile(hh, 98)), n=int(s.sum())))
for q in med: print("  a %6.1f  r %.2f..%.2f (w %.2f)  depth %.2f  n %d" % (np.degrees(q["a"]), q["r_in"], q["r_out"], q["r_out"] - q["r_in"], q["h_hi"] - q["h_lo"], q["n"]))
# ribbon: red verts r > 2.6, t in [8, 40], not small
rib = (rv > 2.6) & (tv > 8) & (tv < 40) & ~small
red_v = np.zeros(nv, bool); red_v[f[L == 5].ravel()] = True
rib &= red_v
print("ribbon verts", rib.sum(), "t %.1f..%.1f r %.1f..%.1f" % (tv[rib].min(), tv[rib].max(), rv[rib].min(), rv[rib].max()))
for t0 in range(8, 40, 3):
    s = rib & (tv >= t0) & (tv < t0 + 3)
    if s.sum(): 
        dirs = pv[s] / rv[s, None]; print("  rib t %d: n %d r %.1f..%.1f  dir %s" % (t0, s.sum(), rv[s].min(), rv[s].max(), dirs.mean(0).round(2)))
json.dump(dict(m=m.tolist(), d=d.tolist(), orb_c=oc.tolist(), orb_r=float(orad.max()), circ_c=C.tolist(), circ_R=float(R), e1=e1.tolist(), e2=e2.tolist(),
               nrm=nrm.tolist(), pc=pc.tolist(), med=med, tip_t=float(tv[near].min())), open("staff_geo.json", "w"), indent=1)
np.save("ribbon_vmask.npy", rib)

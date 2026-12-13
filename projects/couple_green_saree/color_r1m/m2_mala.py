"""B / C6: groom mala + collar gold by SHAPE.  Corridor = li gold (+0.4 mm) on the shirt (white/gold), off the stole
(> STOLE mm from green).  Field = relief150 > T (bead geometry), Laplacian-smoothed ITERS (closes the gaps between beads
along a strand, rounds the outline), cut at level LV (conforming).  Collar patches (flat) -> white.
usage: m2_mala.py IN_TAG OUT_TAG"""
import sys, os, json, time
import numpy as np
import m_common as mc
import m_cut as mk
from m_common import rv
T = float(os.environ.get("T", 0.12)); ITERS = int(os.environ.get("IT", 25)); LV = float(os.environ.get("LV", 0.45))
GROW = float(os.environ.get("GROW", 0.4)); STOLE = float(os.environ.get("STOLE", 1.2))
tin, tout = sys.argv[1], sys.argv[2]
t0 = time.time()
z, m = mc.load_li("groom") if tin == "li" else mc.load_m("groom", tin)
V, F, L = z["V"], z["f"], z["l"]
C = V[F].mean(1)
zone = (C[:, 2] > 112) & (C[:, 2] < 178) & np.isin(L, [mc.WHITE, mc.GOLD, mc.GREEN]) & ~m["frame"]
r = mc.RL.relief(V, F, zone, iters=int(os.environ.get("RIT", 150)), lam=0.5)
zw = zone & np.isin(L, [mc.WHITE, mc.GOLD])
dg = mk.face_dist(C, C[zw & (L == mc.GOLD)], GROW + 0.01)
dgr = mk.face_dist(C, C[zone & (L == mc.GREEN)], STOLE + 0.01)
rf = np.nanmean(r[F], 1)
BT = float(os.environ.get("BT", 0.2)); BD = float(os.environ.get("BD", 1.5))
db = mk.face_dist(C, C[zw & (np.nan_to_num(rf) > BT)], BD + 0.01)
XLO = float(os.environ.get("XLO", -24)); XHI = float(os.environ.get("XHI", 8))
corr = zw & (C[:, 0] > XLO) & (C[:, 0] < XHI) & (dg <= GROW) & ~(dgr <= STOLE) & ~m["protect"] & (db <= BD)
g = np.where(np.isfinite(r), (r > T).astype(float), np.nan)
inv = np.zeros(len(V), bool); inv[np.unique(F[corr])] = True
# vertices on the corridor rim (also used by faces outside it) keep their li side: gold if all their faces are gold
gs = mk.vsmooth(F, corr, np.nan_to_num(g), ITERS)
s = np.full(len(V), np.nan); s[inv] = gs[inv] - LV
# rim vertices: shared with non-corridor faces -> pin to the outside label (white outside -> negative)
out_v = np.zeros(len(V), bool); out_v[np.unique(F[~corr])] = True
rim = inv & out_v
s[rim] = np.where(np.isin(np.arange(len(V))[rim], np.unique(F[~corr & (L == mc.GOLD)])), 0.5, -0.5)
z2, m2, info = mk.field_cut(z, m, s, corr, mc.GOLD, mc.WHITE, speck=0.08, name="mala")
HOLE = float(os.environ.get("HOLE", 0.3))
Lh = mk.r6.clean_specks(z2["V"], z2["f"], z2["l"], info["region"], [mc.WHITE], HOLE, keep=z2["cap"], log=lambda *a: None)
_, ar2 = mk.r6.normals(z2["V"], z2["f"])
info["holes_filled_mm2"] = round(float(ar2[(Lh != z2["l"])].sum()), 3); z2["l"] = Lh
op, nm = mk.topo_check(z2["f"])
print(f"corridor {corr.sum()} faces, open {op} nonman {nm}, {time.time()-t0:.0f}s")
mc.save_m("groom", tout, z2, m2)
json.dump(dict(T=T, ITERS=ITERS, LV=LV, GROW=GROW, STOLE=STOLE, open=op, nonman=nm, **{k: v for k, v in info.items() if k != "region"}),
          open(mc.CHK / f"m2_mala_{tout}.json", "w"), indent=1)
lk = rv.Look(z["V"], z["f"], z["l"], mc.HEX); lk2 = rv.Look(z2["V"], z2["f"], z2["l"], mc.HEX)
tiles = []
for (p, h, y) in [((-5, -5, 158), 16, -16), ((-5, -5, 158), 16, -50), ((-5, -5, 165), 7, -16), ((-12, -3, 150), 6, -40), ((-5, 5, 168), 14, 160)]:
    for lab, l_ in (("grey", lk), ("li", lk), ("m", lk2)):
        im, _ = l_.shot(p, h, y, 0, 560, mode="grey" if lab == "grey" else "flat"); tiles.append(rv.label(im, f"{lab} y{y}"))
rv.grid(tiles, 6).save(mc.REN / f"m2_mala_{tout}.jpg", quality=85)
print("done", f"{time.time()-t0:.0f}s")

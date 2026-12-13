"""C (groom hairline): hair clay by SURFACE TEXTURE.  Tripo's hair carries strand grooves; forehead / temple skin is
smooth.  rough = |relief over RIT iterations| smoothed over SM iterations; in the hairline zone (face frame: b 1.2..13,
|a| < 11.5, h > -9; skin|black; not frame / eye / brows) target black = rough > TR, then Laplacian-smoothed field cut.
usage: m7_hair.py IN OUT [--look]"""
import sys, os, json, time
import numpy as np
import m_common as mc
import m_cut as mk
from m_common import rv, hc
RIT = int(os.environ.get("RIT", 6)); SM = int(os.environ.get("SM", 30)); TR = float(os.environ.get("TR", 0.010))
FS = int(os.environ.get("FS", 30)); LV = float(os.environ.get("LV", 0.5))
tin, tout = sys.argv[1], sys.argv[2]
z, m = mc.load_li("groom") if tin == "li" else mc.load_m("groom", tin)
V, F, L = z["V"], z["f"], z["l"]
C = V[F].mean(1)
a, b, h = hc.abh("groom", C)
head = (b > -2) & (np.abs(a) < 14) & (h > -16)
brow = (L == mc.BLACK) & (np.abs(a) < 9.0) & (b > 0.6) & (b < 5.0) & (h > -4.0)
zone = (b > 1.2) & (b < 13) & (np.abs(a) < 11.5) & (h > -9) & np.isin(L, [mc.SKIN, mc.BLACK]) & ~m["frame"] & ~m["eye"] & ~m["protect"] & ~brow
r = mc.RL.relief(V, F, head & ~m["frame"], iters=RIT, lam=0.5)
rough = mk.vsmooth(F, head & ~m["frame"], np.abs(np.nan_to_num(r)), SM)
np.save(mc.WORK / "groom_rough.npy", rough)
rf = rough[F].mean(1)
for nm, sel in (("skin", zone & (L == mc.SKIN)), ("black", zone & (L == mc.BLACK))):
    print(nm, np.percentile(rf[sel], [10, 25, 50, 75, 90]).round(4))
g = (rough > TR).astype(float)
gs = mk.vsmooth(F, zone, g, FS)
inz = np.zeros(len(V), bool); inz[np.unique(F[zone])] = True
outz = np.zeros(len(V), bool); outz[np.unique(F[~zone])] = True
s = np.full(len(V), np.nan); s[inz] = gs[inz] - LV
rim = inz & outz
blk_out = np.zeros(len(V), bool); blk_out[np.unique(F[~zone & (L == mc.BLACK)])] = True
s[rim] = np.where(blk_out[rim], 0.5, -0.5)
if "--look" in sys.argv:
    Lt = L.copy(); Lt[zone] = np.where(gs[F[zone]].mean(1) > LV, mc.BLACK, mc.SKIN)
    lk = rv.Look(V, F, L, mc.HEX); tiles = []
    for p, hh, y, e in [((-4.5, -5, 192), 5, -16, 0), ((-4.5, -5, 192), 5, -16, 25), ((-0.5, -1.5, 186), 4, -55, 0), ((-6.5, -4.4, 190), 11, -16, 0)]:
        im, _ = lk.shot(p, hh, y, e, 520, mode="grey"); tiles.append(rv.label(im, "grey"))
        lk.set_labels(L); im, _ = lk.shot(p, hh, y, e, 520, mode="flat"); tiles.append(rv.label(im, "li"))
        lk.set_labels(Lt); im, _ = lk.shot(p, hh, y, e, 520, mode="flat"); tiles.append(rv.label(im, f"rough>{TR}"))
        lk.set_labels(L)
    rv.grid(tiles, 6).save(mc.REN / f"m7_hair_look_{TR}.jpg", quality=86); print("look done"); sys.exit()
z2, m2, info = mk.field_cut(z, m, s, zone, mc.BLACK, mc.SKIN, speck=0.06, name="hairline")
op, nm = mk.topo_check(z2["f"])
info = {k: v for k, v in info.items() if k != "region"}; info.update(RIT=RIT, SM=SM, TR=TR, FS=FS, LV=LV, open=op, nonman=nm)
print(json.dumps(info)); mc.save_m("groom", tout, z2, m2)
json.dump(info, open(mc.CHK / f"m7_hair_{tout}.json", "w"), indent=1)

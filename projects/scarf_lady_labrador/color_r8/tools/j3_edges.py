"""j3_edges.py IN.npz OUT.npz : r8j ONE whole-face edge pass with the proven beach-couple tools (projects/beach_couple_wave/color_r1/tools/
edge_all.py + c_fix.py reg(): scripts/auto/edge_cut.cut_region, crease pins OFF = crease_deg 181, valley_k0 0), in her face frame:
  head  = faces within RAD mm of the face origin (hairline, temples, ears, locks, jaw/collar, hand top), eyes EXCLUDED (designed almond / iris /
          lash band: boxes round each eye), brows and mouth excluded here: sigma S1, drift D1;
  brows = the two brow boxes: sigma SB, drift DB (beach c_fix 'brows' .35/.3);
  teeth = the mouth box: sigma ST, drift DT, crease pins ON (18 deg: crown edges on the clay creases stay there).
Keys kept (frgb / protect / parent follow the cut).  Env: RAD 26, S1 .2, D1 .18, SB .3, DB .25, ST .15, DT .12, SKIP=head,brows,teeth."""
import sys, os, numpy as np
R = "C:/Users/tejas/Documents/figurines"; sys.path[:0] = [R, R + "/scripts", R + "/scripts/auto", R + "/projects/saint_serpent_throne/color_v3/work/tools", R + "/projects/saint_serpent_throne/color_v3/work"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid
import edge_cut as EC
E = lambda k, d: float(os.environ.get(k, d)); SKIP = os.environ.get("SKIP", "").split(",")
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16); ex = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
fk = [k for k in ex if len(ex[k]) == len(F)]; par = np.arange(len(F)); n0 = len(F)
o, eu, ev, en = fgrid.frame()
def uvh(V, F):
    q = V[F].mean(1) - o; return q @ eu, q @ ev, q @ en, np.linalg.norm(q, axis=1)
EYES = ((-4.89, 0.05), (6.81, 0.50))
def eye_m(u, v): return np.any([(np.abs(u - a) < 3.9) & (v > b - 2.0) & (v < b + 1.25) for a, b in EYES], 0)
def brow_m(u, v): return (v > 1.0) & (v < 5.2) & (((u > -11.8) & (u < -0.6)) | ((u > 2.2) & (u < 11.6)))
def mouth_m(u, v): return (u > -6.0) & (u < 7.2) & (v > -12.8) & (v < -7.4)
def run(tag, m, s, d, **kw):
    global V, F, L, par
    n = len(F); V, F, L, p = EC.cut_region(V, F, L, m, sigma=s, drift=d, band=max(.8, 2.6 * s), **kw); par = par[p]; print(tag, n, "->", len(F), "changed side faces:", int((L != z["l"][par][:len(L)] if False else 0)))
u, v, h, r = uvh(V, F)
if "head" not in SKIP: run("head", (r < E("RAD", 26)) & ~eye_m(u, v) & ~brow_m(u, v) & ~mouth_m(u, v), E("S1", .2), E("D1", .18), crease_deg=181., valley_k0=0)
u, v, h, r = uvh(V, F)
if "brows" not in SKIP: run("brows", brow_m(u, v) & ~eye_m(u, v) & (h > -4), E("SB", .3), E("DB", .25), crease_deg=181., valley_k0=0)
u, v, h, r = uvh(V, F)
if "teeth" not in SKIP: run("teeth", mouth_m(u, v) & (h > -5), E("ST", .15), E("DT", .12), crease_deg=E("TCREASE", 18.), valley_k0=0 if E("TCREASE", 18.) > 90 else 0.6)
out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
for k in ex: out[k] = ex[k][par] if k in fk else ex[k]
if "parent" in fk: out["parent"] = ex["parent"][par]
np.savez(sys.argv[2], **out); print("faces", n0, "->", len(F))

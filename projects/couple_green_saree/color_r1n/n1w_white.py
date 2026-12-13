"""r1n 1b (O3): white on the sculpted lid (l1_clay: white > TOL outside the eye opening, ~0.55 mm2 per eye) ->
upper part (above the eye centre line b > c_b, the corner wings) BLACK = lash reaches into both corners;
lower part -> SKIN.  Sub-triangle route as n1_eyes.py: the white faces of the eye window refined 2 levels
(decal_refine), conforming cut along the opening + TOL (gaussian 0.03 mm), labels by the mean vertex field.
Only WHITE faces change.  usage: n1w_white.py IN OUT"""
import sys, os, json, time
import numpy as np
from scipy import ndimage as ndi
import m_common as mc
import m_cut as mk
from m_common import hc
sys.path.insert(0, str(mc.JOBD / "color_r1k")); sys.path.insert(0, str(hc.ROOT / "scripts"))
import l1_clay as l1  # noqa
import decal_refine  # noqa
tin, tout = sys.argv[1:3]; t0 = time.time()
z, m = mc.load_m("bride", tin)
L = z["l"]; eg = l1.eye_geo("bride"); Dsh = l1.shared_depth(z, m, "bride", L, eg)
PPM = l1.PPM; tol = max(1, int(round(l1.TOL * PPM)))
disk = lambda r: (lambda k: np.add.outer(np.arange(-k, k + 1) ** 2, np.arange(-k, k + 1) ** 2) <= k * k)(max(1, int(round(r * PPM))))
sd = lambda M_: (ndi.distance_transform_edt(~M_) - ndi.distance_transform_edt(M_)) / PPM
designs = {}; info = {}
for side in ("R", "L"):
    pr, d, inf = l1.eye_open(z, m, "bride", side, L, eg, D_force=Dsh)
    ok = pr.ids >= 0; Lim = d["Lim"]
    if os.environ.get("VALLEY") == "1":       # fill the lash valleys (= m9 detect: closing(lash, 0.25 mm) - lash, outside the opening)
        W = d["open"]; blk = ok & (Lim == mc.BLACK) & ~W
        lb, k = ndi.label(blk); touch = np.unique(lb[ndi.binary_dilation(W, iterations=7) & (lb > 0)])
        lash = lb == int(touch[int(np.argmax(ndi.sum(blk, lb, touch)))])
        T = ndi.binary_closing(np.pad(lash, 20), structure=disk(0.25))[20:-20, 20:-20] & ok
        val = T & ~lash & ~W
        T = (ndi.gaussian_filter((T | lash).astype(float), 0.02 * PPM) > 0.5) & ~W
        zone = ndi.binary_dilation(val, structure=disk(0.08)) & ok
        designs[side] = dict(pr=pr, S=-sd(T), zone=zone, a0=0.5 * (eg[side]["corners"][0] + eg[side]["corners"][1]), b0=eg[side]["c"][1] + 0.2,
                             cb=-1e9, valley=True)
        info[side] = dict(valley_px_mm2=round(float(val.sum()) / PPM ** 2, 4)); continue
    Wt = ndi.binary_dilation(d["open"], iterations=tol)
    Wt = ndi.gaussian_filter(Wt.astype(float), 0.03 * PPM) > 0.5
    wl = ok & (Lim == mc.WHITE) & ~Wt
    zone = ndi.binary_dilation(wl, structure=disk(0.15)) & ok
    designs[side] = dict(pr=pr, S=sd(Wt), zone=zone, a0=0.5 * (eg[side]["corners"][0] + eg[side]["corners"][1]), b0=eg[side]["c"][1] + 0.2,
                         cb=float(eg[side]["c"][1]))
    info[side] = dict(white_on_lid_px_mm2=round(float(wl.sum()) / PPM ** 2, 3))


def vfield(pr, V, F, sdf, allow, tol):
    vid = np.unique(F[allow]); px, py, zz = pr.pix(V[vid])
    inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 3)
    Dm = np.full(len(vid), np.nan); Dm[inb] = ndi.map_coordinates(Dmin, [py[inb], px[inb]], order=0)
    okv = inb & (zz <= Dm + tol)
    s = np.full(len(V), np.nan); s[vid[okv]] = ndi.map_coordinates(sdf, [py[okv], px[okv]], order=1, mode="nearest")
    return s


def zone_faces(pr, V, F, zone, tol):
    C = V[F].mean(1); px, py, zz = pr.pix(C)
    inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 3)
    out = np.zeros(len(F), bool); i = np.flatnonzero(inb)
    out[i] = (ndi.map_coordinates(zone.astype(float), [py[i], px[i]], order=0) > 0.5) & (zz[i] <= ndi.map_coordinates(Dmin, [py[i], px[i]], order=0) + tol)
    return out


V, F = z["V"], z["f"].astype(np.int64); Lf = z["l"].copy(); cap = np.asarray(z["cap"]).astype(bool); nf0 = len(F)
sel = np.zeros(len(F), bool)
for dz in designs.values():
    sel |= zone_faces(dz["pr"], V, F, dz["zone"], 0.3)
sel &= np.isin(Lf, [mc.WHITE, mc.SKIN])
par = np.arange(len(F))
for lev in range(2):
    idx = np.arange(len(F)); V, F, _, idx = decal_refine.refine(V, F, idx, idx, sel)
    Lf, cap, par, sel = Lf[idx], cap[idx], par[idx], sel[idx]
m = {k: v[par] for k, v in m.items()}
info["refine_faces"] = [nf0, int(len(F))]
z1 = dict(z); z1.update(V=V, f=F, l=Lf, cap=cap, v=np.zeros_like(V))
DT = 0.3
for side, dz in designs.items():
    pr = l1.proj(z1, "bride", dz["a0"], dz["b0"], 2.6, PPM, sel=~m["frame"])
    allow = np.isin(z1["l"], [mc.WHITE, mc.SKIN] if dz.get("valley") else [mc.WHITE]) & zone_faces(pr, z1["V"], z1["f"], dz["zone"], 0.3)
    s = vfield(pr, z1["V"], z1["f"], dz["S"], allow, DT)
    V2, F2, arrs, n = mc.CC.split(z1["V"], z1["f"], s, [z1["l"], z1["cap"], allow] + [m[k] for k in m])
    z1.update(V=V2, f=F2, l=arrs[0], cap=arrs[1], v=np.zeros_like(V2)); allow = arrs[2]; m = {k: a for k, a in zip(m.keys(), arrs[3:])}
    pr = l1.proj(z1, "bride", dz["a0"], dz["b0"], 2.6, PPM, sel=~m["frame"])
    s = vfield(pr, z1["V"], z1["f"], dz["S"], allow, DT); Fz = z1["f"]
    fin = allow & np.isfinite(s[Fz]).all(1); ms = np.where(fin, np.nan_to_num(s[Fz]).mean(1), 0)
    out = fin & (ms > 0)
    a_, b_, h_ = hc.abh("bride", z1["V"][Fz].mean(1))
    LO = os.environ.get("LOWER_ONLY"); BOFF = float(os.environ.get("BOFF", 0.25))
    up_m = out & (b_ > dz["cb"]) if not LO else np.zeros_like(out)
    lo_m = out & (b_ <= dz["cb"] - (BOFF if LO else 0.0))
    if dz.get("valley"):
        up_m = out; lo_m = np.zeros_like(out)      # S = -sd(T): inside the closed lash -> black
    Ln = z1["l"].copy(); Ln[up_m] = mc.BLACK; Ln[lo_m] = mc.SKIN
    _, ar = mc.r6.normals(z1["V"], Fz)
    info[side].update(cut=int(n), to_black=round(float(ar[up_m].sum()), 4), to_skin=round(float(ar[lo_m].sum()), 4))
    z1["l"] = Ln
# specks of white left outside (tiny) -> neighbours
op, nm = mk.topo_check(z1["f"]); info.update(open=op, nonman=nm, faces=int(len(z1["f"])), s=round(time.time() - t0, 1))
mc.save_m("bride", tout, z1, m)
print(json.dumps(info)); json.dump(info, open(mc.CHK / f"n1w_{tout}.json", "w"), indent=1)

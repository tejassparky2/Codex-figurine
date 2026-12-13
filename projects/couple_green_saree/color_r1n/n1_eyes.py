"""r1n 1 (O3, bride eyes): white on the sculpted lid -> lash (upper) / skin (lower); lash top edge smoothed (no teeth);
lash band along the whole upper lid edge into both corners.  PROVEN sub-triangle route (SCRIPT_REGISTRY row 78,
seated_sweatshirt_mala/color_r1b/b1_fix.py): designs in the l1_clay eye map (60 px/mm, face frame), the eye window
refined 2 levels with scripts/decal_refine.refine BEFORE cutting, conforming cuts along the opening field S_W and the
lash field S_T, faces labelled by the MEAN of their vertex fields.  Iris and the white inside the opening: li as is.
usage: n1_eyes.py IN OUT   env: TB (lash band mm, 0.09), CL (lash closing mm, 0.25), GS (gaussian mm, 0.05)"""
import sys, os, json, time
import numpy as np
from scipy import ndimage as ndi
import m_common as mc
import m_cut as mk
from m_common import hc
sys.path.insert(0, str(mc.JOBD / "color_r1k")); sys.path.insert(0, str(hc.ROOT / "scripts"))
import l1_clay as l1  # noqa
import decal_refine  # noqa
TB = float(os.environ.get("TB", 0.09)); CL = float(os.environ.get("CL", 0.25)); GS = float(os.environ.get("GS", 0.05))
tin, tout = sys.argv[1:3]; t0 = time.time()
z, m = mc.load_m("bride", tin)
L = z["l"]; eg = l1.eye_geo("bride"); Dsh = l1.shared_depth(z, m, "bride", L, eg)
PPM = l1.PPM; tol = max(1, int(round(l1.TOL * PPM)))
disk = lambda r: (lambda k: np.add.outer(np.arange(-k, k + 1) ** 2, np.arange(-k, k + 1) ** 2) <= k * k)(max(1, int(round(r * PPM))))
designs = {}; info = {}
for side in ("R", "L"):
    pr, d, inf = l1.eye_open(z, m, "bride", side, L, eg, D_force=Dsh)
    ok = pr.ids >= 0; Lim = d["Lim"]
    W = ndi.gaussian_filter(d["open"].astype(float), 0.03 * PPM) > 0.5          # sculpted opening, de-pixelled
    Wt = ndi.binary_dilation(W, iterations=tol)
    blk = ok & (Lim == mc.BLACK) & ~W
    lb, k = ndi.label(blk)
    touch = np.unique(lb[ndi.binary_dilation(W, iterations=int(0.12 * PPM)) & (lb > 0)])
    lash = lb == int(touch[int(np.argmax(ndi.sum(blk, lb, touch)))]) if len(touch) else np.zeros_like(W)
    # upper lid contour from corner to corner: per column, pixels within TB above the opening's top
    top = np.full(W.shape[1], -1)
    cols = np.flatnonzero(W.any(0))
    for x in cols:
        top[x] = np.flatnonzero(W[:, x]).min()
    yy, xx = np.mgrid[:W.shape[0], :W.shape[1]]
    up_small = np.nanmean(d["B"][: W.shape[0] // 4]) > np.nanmean(d["B"][-W.shape[0] // 4:])   # image row 0 = up?
    band = np.zeros_like(W)
    if up_small:
        band = (top[xx] >= 0) & (yy < top[xx]) & (yy >= top[xx] - TB * PPM)
    else:
        bot = np.full(W.shape[1], -1)
        for x in cols:
            bot[x] = np.flatnonzero(W[:, x]).max()
        band = (bot[xx] >= 0) & (yy > bot[xx]) & (yy <= bot[xx] + TB * PPM)
    if os.environ.get("MODE", "lash") == "lash":
        Wli = ndi.binary_dilation(ok & (Lim == mc.WHITE), iterations=max(1, int(round(0.05 * PPM))))
        rows_c = np.nanargmin(np.abs(np.nan_to_num(d["B"], nan=99) - eg[side]["c"][1]), axis=0)   # eye centre row per column
        above = (yy < rows_c[xx]) if up_small else (yy > rows_c[xx])
        blkall = ok & (Lim == mc.BLACK)
        T = ndi.binary_closing(np.pad(blkall, 30), structure=disk(CL))[30:-30, 30:-30]
        T = (ndi.gaussian_filter(T.astype(float), GS * PPM) > 0.5)
        W = Wli | ~above                 # never touched: the white (+0.05 mm) and everything below the eye centre line
        S_W, S_T = (ndi.distance_transform_edt(~W) - ndi.distance_transform_edt(W)) / PPM, (ndi.distance_transform_edt(~T) - ndi.distance_transform_edt(T)) / PPM
        zone = ndi.binary_dilation(blkall & above, structure=disk(0.3)) & ok & ~Wli
        designs[side] = dict(pr=pr, S_W=S_W, S_T=S_T, zone=zone, W=W, T=T, mode="lash",
                             a0=0.5 * (eg[side]["corners"][0] + eg[side]["corners"][1]), b0=eg[side]["c"][1] + 0.2)
        info[side] = dict(lash_valley_fill_px_mm2=round(float((T & ~blkall & above & ok & ~Wli).sum()) / PPM ** 2, 4),
                          lash_trim_px_mm2=round(float((blkall & ~T & above & ~Wli).sum()) / PPM ** 2, 4))
        continue
    T = (lash | band) & ok
    T = ndi.binary_closing(np.pad(T, 30), structure=disk(CL))[30:-30, 30:-30]
    T = ndi.binary_fill_holes(T)
    T = (ndi.gaussian_filter(T.astype(float), GS * PPM) > 0.5) & ~W
    # signed distance images (mm, negative inside)
    sd = lambda M_: (ndi.distance_transform_edt(~M_) - ndi.distance_transform_edt(M_)) / PPM
    S_W, S_T = sd(W), sd(T)
    zone = ndi.binary_dilation(W | T, structure=disk(0.35)) & ok
    designs[side] = dict(pr=pr, S_W=S_W, S_T=S_T, zone=zone, W=W, T=T,
                         a0=0.5 * (eg[side]["corners"][0] + eg[side]["corners"][1]), b0=eg[side]["c"][1] + 0.2)
    info[side] = dict(lash_mm2=round(float(lash.sum()) / PPM ** 2, 3), target_mm2=round(float(T.sum()) / PPM ** 2, 3),
                      white_on_lid_px_mm2=round(float((ok & (Lim == mc.WHITE) & ~Wt).sum()) / PPM ** 2, 3))
# refine the eye windows 2 levels (zone faces + their depth band)
V, F = z["V"], z["f"].astype(np.int64); Lf = z["l"].copy(); cap = np.asarray(z["cap"]).astype(bool)
nf0 = len(F)
sel = np.zeros(len(F), bool)
for dz in designs.values():
    sel[np.unique(dz["pr"].ids[dz["zone"]])] = True
sel &= np.isin(Lf, [mc.SKIN, mc.BLACK, mc.WHITE])
par = np.arange(len(F))
for lev in range(2):
    idx = np.arange(len(F))
    V, F, _, idx = decal_refine.refine(V, F, idx, idx, sel)
    Lf, cap, par = Lf[idx], cap[idx], par[idx]
    sel = sel[idx]
m = {k: v[par] for k, v in m.items()}
info["refine_faces"] = [nf0, int(len(F))]
z1 = dict(z); z1.update(V=V, f=F, l=Lf, cap=cap, v=np.zeros_like(V))
def vfield(pr, V, F, sdf, allow, tol):
    """per-vertex sdf for the vertices of allowed faces (own version of hmap.Proj.vfield: after 2 refine levels many
    faces are smaller than a pixel and never appear in the id buffer, so no 'visible face' gate)"""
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
    zi = ndi.map_coordinates(zone.astype(float), [py[i], px[i]], order=0) > 0.5
    Di = ndi.map_coordinates(Dmin, [py[i], px[i]], order=0)
    out[i] = zi & (zz[i] <= Di + tol)
    return out


# fields on the refined mesh (same cameras: l1.proj with the eye_open parameters)
for side, dz in designs.items():
    pr = l1.proj(z1, "bride", dz["a0"], dz["b0"], 2.6, PPM, sel=~m["frame"])
    allow = np.isin(z1["l"], [mc.SKIN, mc.BLACK] if dz.get("mode") == "lash" else [mc.SKIN, mc.BLACK, mc.WHITE])
    allow &= zone_faces(pr, z1["V"], z1["f"], dz["zone"], 0.3)
    for nm in (("S_T",) if dz.get("mode") == "lash" else ("S_W", "S_T")):
        s = vfield(pr, z1["V"], z1["f"], dz[nm], allow, float(os.environ.get("DT", 0.3)))
        V2, F2, arrs, n = mc.CC.split(z1["V"], z1["f"], s, [z1["l"], z1["cap"], allow] + [m[k] for k in m])
        z1.update(V=V2, f=F2, l=arrs[0], cap=arrs[1], v=np.zeros_like(V2)); allow = arrs[2]
        m = {k: a for k, a in zip(m.keys(), arrs[3:])}
        info[side][f"cut_{nm}"] = int(n)
    pr = l1.proj(z1, "bride", dz["a0"], dz["b0"], 2.6, PPM, sel=~m["frame"])
    DT = float(os.environ.get("DT", 0.3))
    sW = vfield(pr, z1["V"], z1["f"], dz["S_W"], allow, DT); sT = vfield(pr, z1["V"], z1["f"], dz["S_T"], allow, DT)
    Fz = z1["f"]; fin = allow & np.isfinite(sW[Fz]).all(1) & np.isfinite(sT[Fz]).all(1)
    mW = np.where(fin, np.nan_to_num(sW[Fz]).mean(1), 0); mT = np.where(fin, np.nan_to_num(sT[Fz]).mean(1), 0)
    Ln = z1["l"].copy(); old = Ln.copy()
    out = fin & (mW > 0)            # lash mode: S_W > 0 = above the centre line and off the white
    Ln[out] = np.where(mT[out] < 0, mc.BLACK, mc.SKIN)
    _, ar = mc.r6.normals(z1["V"], Fz)
    ch = Ln != old
    info[side].update({f"{mk.mc_name(a)}->{mk.mc_name(b)}": round(float(ar[ch & (old == a) & (Ln == b)].sum()), 4)
                       for a in (0, 1, 2) for b in (0, 1, 2) if a != b and (ch & (old == a) & (Ln == b)).any()})
    z1["l"] = Ln
op, nm = mk.topo_check(z1["f"])
info.update(open=op, nonman=nm, faces=int(len(z1["f"])), s=round(time.time() - t0, 1))
mc.save_m("bride", tout, z1, m)
print(json.dumps(info)); json.dump(info, open(mc.CHK / f"n1_eyes_{tout}.json", "w"), indent=1)

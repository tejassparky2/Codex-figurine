"""r1j step 3: cut each brow along its designed outline (work/B_<name>.npy, j2) into the r1h mesh, then csmooth.
  cut  = relief.paint_h with the s_brows2 constants (t0 = max(0.05, 0.12 x plateau), m_out 0.03, m_in 0.25, ring 0.5,
         deep 0.8): the foot ring follows the sculpt on the steep pad walls; B is grown GROW mm first so the height
         term (not the projected outline) decides at the foot.  The r1h brow paint outside -> skin.
  then = csmooth (couple_gown_sherwani color_r8/csmooth.smooth_line, sigma SIG) on the skin|black chain of this brow
         only (faces that project into the brow zone), ends pinned (groom: where the brow meets the frame);
  specks < 0.3 mm2 (skin/black) in the brow ball, keep = eye protect + 0.4 mm + frame.
The eye protect and the glasses frame never change (fixed).  Face parents are tracked through every cut
(work/<who>_j_parent.npy -> r1h face id) for the outside / protect checks.
usage: j3_cut.py [who ...] [--sig 0.35] [--grow 0.08] [--tag j]"""
import sys, json, argparse
import numpy as np
from scipy import ndimage as ndi
import j_common as jc
from j_common import r6, hmap, relief, h1, SB

ap = argparse.ArgumentParser()
ap.add_argument("who", nargs="*", default=["groom", "bride"])
ap.add_argument("--sig", type=float, default=0.35)
ap.add_argument("--grow", type=float, default=0.08)
ap.add_argument("--tag", default="j")
ap.add_argument("--no-cs", action="store_true")
args = ap.parse_args()
P = jc.PPM
CLIP = 0.25


def brow_side(who, z, m, side, log):
    name = f"{who}_{side}"
    mp = np.load(jc.WORK / f"maps_{name}.npz")
    B = np.load(jc.WORK / f"B_{name}.npy")
    c, n, pl, base = mp["c"], mp["n"], float(mp["pl"]), mp["base"]
    V, F, L = z["V"], z["f"], z["l"]
    cen = V[F].mean(1)
    rb, half = jc.SIZES[who]
    old = h1.centres(who, z, m)[side]["old"]                    # this brow's r1h paint on the current mesh
    fixed = r6.design_fixed(V, F, m["eye"], 0.4, cen) | m["frame"]
    pr, sel = jc.proj(z, m, who, c, n)
    assert np.allclose(pr.H[np.isfinite(pr.H)].mean(), mp["H"][np.isfinite(mp["H"])].mean(), atol=1e-3), "map moved"
    ok = pr.ids >= 0
    prot_img = ok & fixed[np.maximum(pr.ids, 0)]
    Bc = ndi.binary_dilation(B, iterations=max(1, int(round(args.grow * P)))) & ~prot_img if args.grow > 0 else B
    # plus every other black face that projects into the brow zone (B + 0.5 mm), in front, below the hair height:
    # the groom L inner-end knob / wedge (r1e paint, |a| < 1 so not in the r1h brow box) went past the pad
    zone = ndi.binary_dilation(B, iterations=int(0.5 * P))
    Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
    bf = np.flatnonzero(sel & (L == jc.BLACK) & ~fixed & ~z["cap"].astype(bool))
    px, py, zz = pr.pix(cen[bf]); inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    bf, px, py, zz = bf[inb], px[inb], py[inb], zz[inb]
    zn = ndi.map_coordinates(zone.astype(np.float32), [py, px], order=0) > 0.5
    relf = (cen[bf] - pr.c) @ pr.n - ndi.map_coordinates(relief.fill_nan(base), [py, px], order=1)
    dz = zz - ndi.map_coordinates(Dmin, [py, px], order=0)
    hair_img = mp["hair"]
    hr = ndi.map_coordinates(hair_img.astype(np.float32), [py, px], order=0) > 0.5
    extra = np.zeros(len(F), bool); extra[bf[zn & (relf < pl + 0.4) & (dz < 0.8) & ~hr]] = True
    info_extra = round(float(r6.normals(V, F)[1][extra & ~old].sum()), 4)
    old = old | extra
    d = dict(v=V, f=F, l=L, cap=z["cap"].astype(bool), src=z["par"], protect=(m["eye"].astype(np.int8) | (2 * m["frame"].astype(np.int8))))
    may = sel & ~fixed & ~d["cap"] & ((L == jc.SKIN) | old)
    t0 = max(0.05, SB.T0_FRAC * pl)
    L_before = L.copy()
    d, added = relief.paint_h(d, pr, Bc, base, jc.BLACK, jc.SKIN, may, P, t0=t0, m_out=SB.M_OUT, m_in=SB.M_IN,
                              ring_mm=0.5, deep=0.8, out_faces=old, log=log)
    info = dict(t0=round(t0, 3), plateau=round(pl, 3), paint_faces_added=int(added), extra_old_mm2=info_extra)
    # csmooth on this brow's chain: faces that project into the brow zone (B grown 0.6 mm), in front, not fixed
    V, F, L = d["v"], d["f"], d["l"]
    cen = V[F].mean(1)
    fixed2 = r6.design_fixed(V, F, (d["protect"] & 1) > 0, 0.4, cen) | ((d["protect"] & 2) > 0)
    zone = ndi.binary_dilation(B, iterations=int(0.6 * P))
    px, py, zz = pr.pix(cen)
    inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
    zf = np.zeros(len(F), bool); ii = np.flatnonzero(inb & r6.ball(V, F, c, half * 2.2, cen))
    zf[ii] = (ndi.map_coordinates(zone.astype(np.float32), [py[ii], px[ii]], order=0) > 0.5) & \
             (zz[ii] <= ndi.map_coordinates(Dmin, [py[ii], px[ii]], order=0) + 0.8)
    if not args.no_cs and args.sig > 0:
        mayc = zf & ~fixed2 & np.isin(L, [jc.SKIN, jc.BLACK])
        d, ci = jc.csmooth.smooth_line(d, mayc, jc.SKIN, jc.BLACK, sigma=args.sig, band=0.45, min_len=1.0,
                                       select=jc.csmooth.near_anchors([c], tol=3.5, min_len=1.0), fixed=fixed2 | d["cap"],
                                       name=name, log=log, artefact=0.05)
        info["csmooth"] = {k: v for k, v in ci.items() if k != "chains"}
        info["csmooth_chains"] = ci.get("chains", [])
    V, F, L = d["v"], d["f"], d["l"]
    cen = V[F].mean(1)
    # clip: csmooth's band field past an OPEN chain's end (groom: the brow chain ends on the frame) takes the black
    # side's sign and re-blackened the inner-end wedge; black more than CLIP mm outside B (projected, in front,
    # below the hair height, in the brow zone) goes to skin
    fx = r6.design_fixed(V, F, (d["protect"] & 1) > 0, 0.4, cen) | ((d["protect"] & 2) > 0) | d["cap"]
    sdf = hmap.sdf_of(B, P, 1.0)
    Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
    bf = np.flatnonzero(r6.ball(V, F, c, half * 2.2, cen) & (L == jc.BLACK) & ~fx)
    px, py, zz = pr.pix(cen[bf]); inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    bf, px, py, zz = bf[inb], px[inb], py[inb], zz[inb]
    sdv = ndi.map_coordinates(sdf, [py, px], order=1)
    relf = (cen[bf] - pr.c) @ pr.n - ndi.map_coordinates(relief.fill_nan(base), [py, px], order=1)
    dz = zz - ndi.map_coordinates(Dmin, [py, px], order=0)
    hr = ndi.map_coordinates(mp["hair"].astype(np.float32), [py, px], order=0) > 0.5
    clip = bf[(sdv > CLIP) & (sdv < 1.0) & (relf < pl + 0.4) & (dz < 0.8) & ~hr]
    L = L.copy(); L[clip] = jc.SKIN
    info["clip_mm2"] = round(float(r6.normals(V, F)[1][clip].sum()), 4)
    fixed3 = r6.design_fixed(V, F, (d["protect"] & 1) > 0, 0.4, cen) | ((d["protect"] & 2) > 0)
    reg = r6.ball(V, F, c, rb + 1.0, cen) & np.isin(L, [jc.SKIN, jc.BLACK])
    L2 = r6.clean_specks(V, F, L, reg, [jc.SKIN, jc.BLACK], 0.3, keep=fixed3, log=log)
    info["speck_faces"] = int((L2 != L).sum())
    z = dict(z); z.update(V=V, f=F, l=L2, cap=d["cap"], par=d["src"])
    m = {"eye": (d["protect"] & 1) > 0, "frame": (d["protect"] & 2) > 0}
    log(f"  {name}: {json.dumps({k: v for k, v in info.items() if k != 'csmooth_chains'})}")
    return z, m, info


if __name__ == "__main__":
    rep = {}
    for who in args.who:
        z, m = jc.load_in(who)
        src0 = z["src"].copy()
        z["par"] = np.arange(len(z["f"]), dtype=np.int64)
        for side in ("R", "L"):
            z, m, rep[f"{who}_{side}"] = brow_side(who, z, m, side, print)
        par = z.pop("par")
        z["src"] = src0[par]
        z["cap"] = z["cap"].astype(bool)
        jc.save_j(who, args.tag, z, m, extra={"parent": par})
        print(who, "faces", len(z["f"]), "edges(open, nonmanifold)", r6.edge_stats(z["f"]), flush=True)
    js = jc.WORK / f"cut_{args.tag}.json"
    old = json.load(open(js)) if js.exists() else {}
    old.update(rep); json.dump(old, open(js, "w"), indent=1, default=float)

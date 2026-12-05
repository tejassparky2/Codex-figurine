"""(f) Hairlines B1 / B3 / B4 / G1 / G2: the skin | black edge snapped to the sculpted hair edge.
Per spot: label watershed on the concavity image of the sculpt (snapview.snap) in a few views round the spot, each
face edited by the view that sees it most squarely; the eye / mouth design (protect) is fixed.  Optional: smooth3d
(indicator diffusion on the mesh, cut along the zero level) where no crease runs.
usage: s_hair.py in_dir out_dir [spot,spot]   (debug maps work/hair_<spot>_<yaw>.jpg)"""
import sys, json
from pathlib import Path
import numpy as np
import r6, snapview, smooth3d

# spot: part, centre, half view (mm), px/mm, view yaws, elev, marker erosion (mm), blur (mm), [smooth3d (centre, r, iters)]
SPOTS = {
    # B1: the hair strand hanging down her right cheek (its edge on the cheek is a sawtooth crease in the mesh) and
    # the lock's lower edge; snapview yaw -40 = camera at her right side (Look yaw +40)
    "B1": dict(part="bride", c=(-19.6, -13.4, 93.0), half=3.2, ppm=80, yaws=(0, -40), elev=0, er=0.2, sm=0.12,
               s3d=((-19.8, -13.2, 92.8), 2.8, 120)),
    # B3: her left temple: the black ran 0.5-1.7 mm left of the hair lock's sculpted edge onto the forehead (a wedge) with
    # teeth under the brow end; the black marker gives up 0.9 mm, the skin marker 0.2 mm -> the line finds the lock edge
    "B3": dict(part="bride", c=(2.0, -12.0, 101.5), half=4.2, ppm=60, yaws=(0, 35), elev=0, er=(0.9, 0.2), sm=0.12,
               vote=0.65, speck=1.5),       # speck 1.5: a 1.1 mm2 strip of the old diagonal paint on the forehead; tried + smooth3d (r 2.5 mm, 60 steps): the line went wavy and ran into the brow end
    # tried B4 (her left cheek between the outer lash spikes and the hair lock, snap from her left at yaw 40 / 65 with a
    # region vote + a mode filter): the black wedge and the slivers there are PROTECTED faces (eye window), so nothing
    # visible changed except a new 0.02 mm2 skin dot in the hair: dropped, left for a coordinator decision
    # G1: his right sideburn in front of the ear (a striated band in the sculpt) and the ear-face crease below it
    "G1": dict(part="groom", c=(15.0, 0.0, 100.5), half=3.5, ppm=60, yaws=(-25, 0), elev=0, er=(0.25, 0.25), sm=0.10,
               vote=0.65, speck=0.6, s3d=((14.8, 1.6, 102.4), 1.0, 40)),   # s3d: a 0.1 mm kink above the ear
    # G2: his left temple hairline (sawtooth teeth along the hair mass's sculpted edge); seen from his left front
    "G2": dict(part="groom", c=(37.0, -12.6, 110.3), half=3.5, ppm=60, yaws=(15, 50), elev=0, er=(0.25, 0.25), sm=0.12,
               vote=0.65, speck=0.6),
    # (g) G3 / G4 moved to s_spots.py (group "beard", run on crops)
    # tried B1b: snap of the black triangles on the temple above her right lash spikes (c (-15.8,-15.8,96.3), views 0 / 30,
    # erosion 0.12 mm): no visible change -- the triangles are 0.3-0.5 mm wide (survive the marker erosion) and most of
    # that temple is inside the eye protect window (protected black and skin): dropped, left for a coordinator decision
}


def mode_filter(d, region, labels, rounds=3, log=print):
    """unprotected faces of `labels` in `region` take the label most of their 3 edge neighbours carry (>= 2 of 3,
    protected neighbours count): removes 1-3 face wide slivers left inside the eye protect window (the snap cannot
    see them: they lie between fixed pixels)."""
    V, F, L = d["v"], d["f"], d["l"].copy()
    sub = np.flatnonzero(region)
    loc = -np.ones(len(F), np.int64); loc[sub] = np.arange(len(sub))
    # neighbours by shared edges, inside a ring around the region (so protected neighbours count)
    ring = np.zeros(len(F), bool); vm = np.zeros(len(V), bool); vm[F[sub].ravel()] = True; ring[vm[F].any(1)] = True
    ri = np.flatnonzero(ring); fa, fb = r6.adjacency(F[ri]); fa, fb = ri[fa], ri[fb]
    ch = 0
    for _ in range(rounds):
        cnt = np.zeros((len(F), 5), np.int16)
        for x, y in ((fa, fb), (fb, fa)):
            np.add.at(cnt, (x, np.clip(L[y], 0, 4)), 1)
        best = np.argmax(cnt, 1); top = cnt[np.arange(len(F)), best]
        m = region & ~d["protect"] & ~d["cap"] & np.isin(L, labels) & np.isin(best, labels) & (top >= 2) & (best != L)
        if not m.any(): break
        L[m] = best[m]; ch += int(m.sum())
    log(f"    mode filter: {ch} faces")
    d = dict(d); d["l"] = L
    return d, ch


def thin_fix(d, c, half, yaw, width, lab_from, lab_to, ppm=80, log=print, by_ids=False):
    """slivers of lab_from narrower than `width` mm (seen from snapview yaw) -> lab_to: the pixels a disc of
    width/2 cannot reach inside lab_from (grey opening), mapped to the visible unprotected faces."""
    import hmap, cv2
    from scipy import ndimage as ndi
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1)
    sel = r6.ball(V, F, c, 1.5 * half, cen)
    pr = hmap.Proj(V, F, c, snapview.view_dir(yaw), [0, 0, 1], half, ppm, sel)
    ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
    m = (lab == lab_from).astype(np.uint8); k = max(1, int(width / 2 * ppm))
    op = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1)))
    thin = (m > 0) & (op == 0)
    fi = np.flatnonzero(sel & (L == lab_from) & ~d["protect"] & ~d["cap"])
    px, py, z = pr.pix(cen[fi]); inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    fi, px, py, z = fi[inb], px[inb], py[inb], z[inb]
    Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
    vis = z - ndi.map_coordinates(Dmin, [py, px], order=0) < 0.15
    hit = ndi.map_coordinates(thin.astype(np.uint8), [py, px], order=0) > 0
    ch = fi[vis & hit]
    if by_ids:      # also every face drawn at a sliver pixel (grazing surfaces fail the 5 px depth test)
        f2 = np.unique(pr.ids[thin & ok]); f2 = f2[(L[f2] == lab_from) & ~d["protect"][f2] & ~d["cap"][f2]]
        ch = np.union1d(ch, f2)
    L = L.copy(); L[ch] = lab_to; d = dict(d); d["l"] = L
    log(f"    thin fix: {len(ch)} faces {lab_from} -> {lab_to} ({thin.sum() / ppm ** 2:.3f} mm2 of slivers in view)")
    return d, int(len(ch))


def run(d, name, sp, dbgdir=None, log=print):
    vds = [snapview.view_dir(y, sp["elev"]) for y in sp["yaws"]]
    rep = {}
    for i, vd in enumerate(vds):
        dbg = f"{dbgdir}/hair_{name}_{sp['yaws'][i]}.jpg" if dbgdir else None
        d, info = snapview.snap(d, sp["c"], vd, sp["half"], sp["ppm"], sp.get("a", r6.BLACK), sp.get("o", [r6.SKIN]),
                                er_mm=sp["er"],
                                smooth_mm=sp["sm"], views=vds, vi=i, dbg=dbg, log=log, vote=sp.get("vote"),
                                seeds=sp.get("seeds"))
        rep[f"view{sp['yaws'][i]}"] = info
    for (ty, tw, tf, tt) in sp.get("thin", []):
        d, rep[f"thin{ty}"] = thin_fix(d, sp["c"], sp["half"], ty, tw, tf, tt, log=log)
    if sp.get("mode"):
        mc, mr = sp["mode"]
        reg = r6.ball(d["v"], d["f"], mc, mr) & np.isin(d["l"], [r6.SKIN, r6.BLACK])
        d, rep["mode_faces"] = mode_filter(d, reg, [r6.SKIN, r6.BLACK], log=log)
    if sp.get("s3d"):
        c3, r3, it = sp["s3d"]
        reg = r6.ball(d["v"], d["f"], c3, r3)
        d, info = smooth3d.smooth(d, reg, sp.get("a", r6.BLACK), sp.get("o", [r6.SKIN])[0], iters=it, log=log)
        rep["smooth3d"] = info
    if sp.get("notch"):
        import notch
        nc, ny, nh, npp, xa, xb = sp["notch"]
        d, rep["notch"] = notch.notch(d, nc, snapview.view_dir(ny), nh, npp, sp.get("a", r6.BLACK), sp.get("o", [r6.SKIN])[0],
                                      xa, xb, dbg=f"{dbgdir}/notch_{name}.jpg" if dbgdir else None, log=log)
    keep_t = np.zeros(len(d["f"]), bool)
    for (tc, th, ty, tw, tf, tt) in sp.get("thin_after", []):
        L0 = d["l"].copy()
        d, rep[f"thin_after{ty}"] = thin_fix(d, tc, th, ty, tw, tf, tt, log=log, by_ids=True)
        keep_t |= d["l"] != L0          # the speck pass must not undo them (front faces of a fin: tiny pieces)
    V, F, L = d["v"], d["f"], d["l"]
    reg = r6.ball(V, F, sp["c"], sp["half"])
    L2 = r6.clean_specks(V, F, L, reg, [sp.get("a", r6.BLACK)] + sp.get("o", [r6.SKIN]), sp.get("speck", 0.15),
                         keep=d["protect"] | d["cap"] | keep_t, log=log)
    rep["speck_faces"] = int((L2 != L).sum()); d = dict(d); d["l"] = L2
    log(f"  {name}: {rep}")
    return d, rep


if __name__ == "__main__":
    a = sys.argv; ind, outd = Path(a[1]), Path(a[2]); outd.mkdir(parents=True, exist_ok=True)
    names = a[3].split(",") if len(a) > 3 else list(SPOTS)
    rep = {}
    for part in ("bride", "groom"):
        d = r6.load(ind / f"{part}.npz")
        for nm in names:
            if SPOTS[nm]["part"] != part: continue
            d, rep[nm] = run(d, nm, SPOTS[nm], str(r6.H / "work"))
        print(part, "edges", r6.edge_stats(d["f"]), "faces", len(d["f"]))
        r6.save(outd / f"{part}.npz", d)
    json.dump(rep, open(outd / "hair.json", "w"), indent=1)

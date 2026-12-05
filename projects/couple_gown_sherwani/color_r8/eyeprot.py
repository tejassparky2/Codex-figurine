"""The bride's protect mask = the DESIGNED EYE only (coordinator decision, round 6): sclera, iris, catchlight, lash band.
r5u's protect was a whole window round each eye (skin, hair-lock edge, cheek slivers at the outer corners included),
so the junk at her outer eye corners (owner circles B1 / B4) could never be fixed.
  eye    = per catchlight (a white piece enclosed by black): the sclera pieces near it; a front projection along the
           catchlight normal; opening O = convex hull of that white (r5 designed the openings as convex almonds);
  black  = black faces seen in that view within LASH_D of O, joined (same label) to the iris (black inside O);
  teeth  = the old protect piece round the mouth, unchanged.
eye_mask(d) -> bool per face; usage: eyeprot.py part.npz out.npy [LASH_D]"""
import sys, time
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.morphology import convex_hull_image
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import speed, r6, hmap

SPIKE_D = 2.2    # mm: r5 lash comb reached 2.4 mm (scaled) = 2.1 mm at 130 mm
LASH_D = 1.4     # mm: the r5 lash stroke is 1.0 mm (scaled) = 0.87 mm at 130 mm, + margin; the outer flick spikes
                 # beyond it are released (they follow the sculpt with the hairline tools)
PPM = 60
SPLIT_X = -6.0   # mm: between her two eyes (part frame)


def eye_mask(d, lash_d=LASH_D, log=print, dbg=None):
    V, F, L, P = d["v"], d["f"], d["l"], d["protect"]
    cen, nrm, ar = speed.face_geometry(V, F)
    m = P & (L == r6.WHITE) & (cen[:, 2] > 88)
    comp, n = r6.components(F, m); idx = np.flatnonzero(m)
    sz = np.bincount(comp[idx], ar[idx], n)
    big = [k for k in range(n) if sz[k] > 0.5]
    # catchlight = a white piece whose border neighbours are all black
    fa, fb = r6.adjacency(F[idx]) if False else (None, None)
    sub = np.flatnonzero(r6.ball(V, F, cen[idx].mean(0), 25, cen) & (cen[:, 2] > 86))
    sa, sb = r6.adjacency(F[sub]); ga, gb = sub[sa], sub[sb]
    cross = (comp[ga] >= 0) ^ (comp[gb] >= 0)
    inner = np.where(comp[ga[cross]] >= 0, comp[ga[cross]], comp[gb[cross]])
    other = np.where(comp[ga[cross]] >= 0, gb[cross], ga[cross])
    # two eyes: split the white pieces by x (her right eye x < SPLIT_X); the catchlight is the piece of each eye with
    # the most black round it (the iris encloses it)
    info = []
    for k in big:
        nb = L[other[inner == k]]; q = idx[comp[idx] == k]
        bs = float((nb == r6.BLACK).mean()) if len(nb) else 0.0
        info.append((k, cen[q].mean(0), bs))
        log(f"  white piece {k}: {sz[k]:.2f} mm2 at {np.round(cen[q].mean(0), 2).tolist()}, border black {bs:.2f}")
    eyes = []
    for side in (True, False):
        g = [t for t in info if (t[1][0] < SPLIT_X) == side]
        if not g:
            continue
        k = max(g, key=lambda t: t[2])[0]; q = idx[comp[idx] == k]
        nn = (nrm[q] * ar[q, None]).sum(0); nn /= np.linalg.norm(nn)
        eyes.append(dict(catch=k, c=cen[q].mean(0), n=nn, white=[t[0] for t in g]))
    out = np.zeros(len(F), bool); dbgs = []
    for e in eyes:
        wf = np.isin(comp, e["white"]) & m
        sel = r6.ball(V, F, e["c"], 7.0, cen)
        pr = hmap.Proj(V, F, e["c"], e["n"], [0, 0, 1], 5.0, PPM, sel)
        ok = pr.ids >= 0
        O = convex_hull_image(ok & wf[np.maximum(pr.ids, 0)])
        dO = ndi.distance_transform_edt(~O) / PPM
        cand = np.flatnonzero(sel & P & (L == r6.BLACK))
        px, py, z = pr.pix(cen[cand])
        inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
        cand, px, py, z = cand[inb], px[inb], py[inb], z[inb]
        Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
        dz = z - ndi.map_coordinates(Dmin, [py, px], order=0)
        dist = ndi.map_coordinates(dO, [py, px], order=0)
        # the sculpted outer lash spikes (raised: grey top-hat > 0.05 mm with a 0.8 mm disc, black, within SPIKE_D of the
        # opening, joined to the lash band in the image) belong to the designed lash wing (r5 s1_eyes: 'comb')
        H = np.where(ok, pr.H, np.nanmin(pr.H[ok]) - 1).astype(np.float32); k = int(0.8 * PPM) | 1
        th = cv2.morphologyEx(H, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        blkimg = ok & (L[np.maximum(pr.ids, 0)] == r6.BLACK)
        band = blkimg & (dO < lash_d)
        spk = blkimg & (th > 0.05) & (dO < SPIKE_D)
        lb, nl = ndi.label(band | spk); ks = np.unique(lb[band & (dO <= 0)]); ks = ks[ks > 0]
        wing = np.isin(lb, ks)
        keep = ndi.map_coordinates(wing.astype(np.uint8), [py, px], order=0) > 0
        keep &= (dz < 0.3)
        bm = np.zeros(len(F), bool); bm[cand[keep]] = True
        core = np.zeros(len(F), bool); core[cand[keep & (dist <= 0)]] = True
        bc, nb_ = r6.components(F, bm)
        ks = np.unique(bc[core]); ks = ks[ks >= 0]
        blk = np.isin(bc, ks) & bm
        if dbg:
            im = np.dstack([np.where(ok, 160, 0)] * 3).astype(np.uint8); im[blkimg] = (40, 40, 40); im[wing] = (140, 60, 140)
            im[spk & ~band] = (60, 140, 200); im[ok & wf[np.maximum(pr.ids, 0)]] = (255, 255, 255)
            hmap.contour(im, O, (0, 0, 255), 1); cv2.imwrite(f"{dbg}_{len(dbgs)}.jpg", im); dbgs.append(1)
        out |= wf | blk
        log(f"  eye at {np.round(e['c'], 2).tolist()}: white {ar[wf].sum():.2f} mm2 ({len(e['white'])} pieces), "
            f"black {ar[blk].sum():.2f} mm2, opening {O.sum() / PPM ** 2:.2f} mm2")
    # the teeth / mouth piece of the old protect stays as it was
    pc, pn = r6.components(F, P); pi = np.flatnonzero(P)
    for k in np.unique(pc[pi]):
        q = pi[pc[pi] == k]
        if cen[q, 2].max() < 87.0 and ar[q].sum() > 2.0:
            out[q] = True; log(f"  kept mouth piece {ar[q].sum():.2f} mm2")
    log(f"  protect {ar[P].sum():.1f} mm2 -> {ar[out].sum():.1f} mm2 (released {ar[P & ~out].sum():.1f} mm2, "
        f"added {ar[out & ~P].sum():.2f})")
    return out & P


if __name__ == "__main__":
    t = time.time()
    d = r6.load(sys.argv[1]); lash = float(sys.argv[3]) if len(sys.argv) > 3 else LASH_D
    np.save(sys.argv[2], eye_mask(d, lash, dbg='work/eyeprot'))
    print(f"{time.time() - t:.1f} s")

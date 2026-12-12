"""r1j step 1 (T0): per brow height maps of the r1h mesh in the r1h brow frame -> work/maps_<who>_<side>.npz
(H, rel above the thin-plate base, crease, r1h brow paint, protect (eye + 0.4 mm), frame (groom, seen with the frame
drawn), hair) and work/maps_<who>_<side>.png (height | relief | crease with the r1h outline).
usage: j1_maps.py [who ...]"""
import sys, json
import numpy as np, cv2
from scipy import ndimage as ndi
import j_common as jc
from j_common import r6, hmap, relief

for who in sys.argv[1:] or ["groom", "bride"]:
    z, m = jc.load_in(who)
    V, F, L = z["V"], z["f"], z["l"]
    cen = V[F].mean(1)
    bf = jc.brow_frames(who, z, m)
    fixed = r6.design_fixed(V, F, m["eye"], 0.4, cen) | m["frame"]
    meta = {}
    for side, b in bf.items():
        pr, sel = jc.proj(z, m, who, b["c"], b["n"])
        ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
        Lim = np.where(ok, L[fid], -1)
        brow = ok & b["old"][fid] & (Lim == jc.BLACK)
        prot = ok & fixed[fid]
        H = pr.H
        Mk = ndi.binary_dilation(brow, iterations=int(1.0 * jc.PPM)) & np.isfinite(H) & ~prot
        blk = ndi.binary_dilation((Lim == jc.BLACK) & np.isfinite(H), iterations=int(0.3 * jc.PPM))
        base = hmap.biharm(H, (Mk | blk) & np.isfinite(H)); rel = H - base
        core = ndi.binary_erosion(brow, iterations=int(0.25 * jc.PPM))
        pl = float(np.nanpercentile(rel[core], 60))
        hair = (Lim == jc.BLACK) & ~brow & (rel > pl + 0.3)
        hair = ndi.binary_dilation(hair, iterations=int(0.3 * jc.PPM)) & (Lim == jc.BLACK) & ~brow
        cr = hmap.crease(H, jc.PPM, 0.04)
        cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 10).astype(np.float32), (0, 0), 1.5)
        frim = np.zeros(H.shape, bool)
        if m["frame"].any():
            pf, _ = jc.proj(z, m, who, b["c"], b["n"], hide_frame=False)
            okf = pf.ids >= 0
            frim = okf & m["frame"][np.maximum(pf.ids, 0)]
        name = f"{who}_{side}"
        np.savez_compressed(jc.WORK / f"maps_{name}.npz", H=H, rel=rel, base=base, cr=cr, brow=brow, prot=prot, hair=hair,
                            Lim=Lim, frame=frim, c=b["c"], n=b["n"], pl=pl)
        a = hmap.vis(H); bb = hmap.vis(rel, -0.1, max(pl, 0.3) * 1.3); e = hmap.vis(cr, 0, 4)
        for im in (a, bb, e):
            hmap.contour(im, brow, (0, 0, 255)); hmap.contour(im, hair, (0, 200, 0)); hmap.contour(im, prot, (255, 120, 0))
            hmap.contour(im, frim, (0, 200, 200))
        cv2.imwrite(str(jc.WORK / f"maps_{name}.png"), np.concatenate([a, bb, e], 1))
        meta[name] = dict(c=np.round(b["c"], 3).tolist(), n=np.round(b["n"], 4).tolist(), plateau_mm=round(pl, 3),
                          r1h_brow_mm2_img=round(float(brow.sum()) / jc.PPM ** 2, 3))
        print(name, meta[name], flush=True)
    json.dump(meta, open(jc.WORK / f"maps_{who}.json", "w"), indent=1)

"""Stage 2: brows painted exactly on the sculpted brow plateau (outline traced by brow_trace.py)."""
import json, sys, numpy as np
from scipy import ndimage as ndi
import geo, decal, brow_trace as BT
PPM, HALF = BT.PPM, BT.HALF

if __name__ == "__main__":
    z = np.load(sys.argv[1]); V, F, L, par = z["v"], z["f"].astype(np.int64), z["l"].astype(np.int16), z["parent"]
    prot, keep, frm0 = z["prot"], z["frm"], z["frm0"]; per = geo.person_of(par)
    fr = json.load(open("eye_frames.json")); rep = {}
    for nm, _ in geo.EYES:
        if nm.split("_")[0] not in getattr(geo, "BROW_PEOPLE", geo.NAMES): continue
        p = geo.NAMES.index(nm.split("_")[0]); d = np.load(f"maps/brow_{nm}.npz"); B = d["B"]
        c, r_, u_, n_ = BT.frame_of(fr[nm]); fm = decal.Frame(c, r_, u_, n_, HALF, PPM, d["Hall"])
        sd = decal.sdf(B, PPM); ZONE = 1.3

        def vmask(V_, F_, arr):
            L_, par_, per_, prot_, keep_, frm_ = arr
            m = np.zeros(len(V_), bool); m[F_[per_ == p].ravel()] = True; m[F_[frm_].ravel()] = False; return m
        V, F, (L, par, per, prot, keep, frm0) = decal.apply(V, F, [L, par, per, prot, keep, frm0], fm, vmask, lambda a, b: [fm.s(sd, a, b)], 14.0)
        cen = V[F].mean(1); sel = np.flatnonzero((np.linalg.norm(cen - c, axis=1) < 14.0) & (per == p) & ~frm0)
        ok, a, b = fm.on_surface(cen[sel]); dd = np.full(len(sel), 9.0); dd[ok] = fm.s(sd, a[ok], b[ok])
        inside = ok & (dd < 0); ring = ok & ~keep[sel] & (dd >= 0) & ((dd < ZONE) | ((b > -3.0) & (np.abs(a) < 8.5) & (b < 8.5))) & ~prot[sel] & np.isin(L[sel], [geo.BLACK, geo.BROWN, geo.WHITE])
        L[sel[inside]] = geo.BLACK; L[sel[ring]] = geo.SKIN; prot[sel[inside | ring]] = True
        ys, xs = np.nonzero(B)
        rep[nm] = dict(length=float((xs.max() - xs.min() + 1) / PPM), thickness=float(2 * ndi.distance_transform_edt(B).max() / PPM), area=float(B.sum() / PPM ** 2))
        print(nm, {k: round(v, 2) for k, v in rep[nm].items()}, "faces", len(F), flush=True)
    json.dump(rep, open("brows_report.json", "w"), indent=1)
    np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par, prot=prot, frm=keep, frm0=frm0)

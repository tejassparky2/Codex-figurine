"""Round 15, step B: brows. All 12 are repainted inside their traced outline (the eye pass may have touched their
edges); mom's left and the girl's right brow use a new trace made with the hair taken out of the height map, so the
thin tail that runs along the hair lock is included.  usage: python r15_b_brows.py in.npz out.npz"""
import json, sys, numpy as np
import geo, decal, brow_trace as BT
NEW = ("mom_L", "girl_R")
if __name__ == "__main__":
    z = np.load(sys.argv[1]); V, F, L, par = z["v"], z["f"].astype(np.int64), z["l"].astype(np.int16), z["parent"]
    prot, keep, frm0 = z["prot"], z["frm"], z["frm0"]; per = geo.person_of(par); fr = json.load(open("eye_frames.json"))
    brow = np.zeros(len(F), bool)
    for nm, _ in geo.EYES:
        p = geo.NAMES.index(nm.split("_")[0]); d = np.load(f"maps/brow_{nm}.npz"); B = d["B"]
        c, r_, u_, n_ = BT.frame_of(fr[nm]); fm = decal.Frame(c, r_, u_, n_, BT.HALF, BT.PPM, d["Hall"]); sd = decal.sdf(B, BT.PPM)

        def vmask(V_, F_, arr):
            m = np.zeros(len(V_), bool); m[F_[arr[2] == p].ravel()] = True; m[F_[arr[5]].ravel()] = False; return m
        V, F, (L, par, per, prot, keep, frm0, brow) = decal.apply(V, F, [L, par, per, prot, keep, frm0, brow], fm, vmask, lambda a, b: [fm.s(sd, a, b)], 14.0)
        cen = V[F].mean(1); sel = np.flatnonzero((np.linalg.norm(cen - c, axis=1) < 14.0) & (per == p) & ~frm0)
        ok, a, b = fm.on_surface(cen[sel]); dd = np.full(len(sel), 9.0); dd[ok] = fm.s(sd, a[ok], b[ok])
        inside = ok & (dd < 0) & ~(prot[sel] & (L[sel] != geo.SKIN))
        L[sel[inside]] = geo.BLACK; brow[sel[inside]] = True
        if nm in NEW:
            ring = ok & (dd >= 0) & (dd < 2.0) & ~prot[sel] & ~keep[sel] & (L[sel] == geo.BLACK)
            L[sel[ring]] = geo.SKIN
        if nm == "girl_R":
            # a hair strand tip ends ON this brow and joined the two (r15-girl-2): keep a 0.7 mm skin gap round the brow
            from scipy.spatial import cKDTree
            bf = sel[inside]; hf = np.flatnonzero((per == p) & keep & ~frm0 & (L == geo.BLACK) & (np.linalg.norm(cen - c, axis=1) < 14.0) & ~brow)
            dist, _ = cKDTree(cen[bf]).query(cen[hf], distance_upper_bound=0.7)
            L[hf[np.isfinite(dist)]] = geo.SKIN; print("   strand tip faces set to skin:", int(np.isfinite(dist).sum()))
        print(nm, "brow faces", int(inside.sum()), flush=True)
    np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par, prot=prot | brow, frm=keep, frm0=frm0, brow=brow)

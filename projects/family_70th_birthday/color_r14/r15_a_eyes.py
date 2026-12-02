"""Round 15, step A: all 12 eyes redrawn on final_r14b.npz with pointed inner corners, white wrapping the iris and a
solid lash stroke. Brows, hair and frames are kept as they are.  usage: python r15_a_eyes.py in.npz out.npz"""
import json, sys, numpy as np
import geo, frames, decal, s1_eyes as S1, brow_trace as BT

def brow_faces(V, F, L, per, frm0):
    fr = json.load(open("eye_frames.json")); out = np.zeros(len(F), bool); cen = V[F].mean(1)
    for nm, _ in geo.EYES:
        p = geo.NAMES.index(nm.split("_")[0]); d = np.load(f"maps/brow_{nm}.npz")
        c, r_, u_, n_ = BT.frame_of(fr[nm]); fm = decal.Frame(c, r_, u_, n_, BT.HALF, BT.PPM, d["Hall"])
        sel = np.flatnonzero((np.linalg.norm(cen - c, axis=1) < 14.0) & (per == p) & ~frm0 & (L == geo.BLACK))
        ok, a, b = fm.on_surface(cen[sel]); dd = np.full(len(sel), 9.0); dd[ok] = fm.s(decal.sdf(d["B"], BT.PPM), a[ok], b[ok])
        out[sel[ok & (dd < 0.15)]] = True
    return out

if __name__ == "__main__":
    z = np.load(sys.argv[1]); V, F, L, par = z["v"].astype(np.float64), z["f"].astype(np.int64), z["l"].astype(np.int16), z["parent"]
    per = geo.person_of(par); prot = np.zeros(len(F), bool)
    frm = frames.frame_mask(V, F, L, per)
    N, A = geo.normals(V, F); hair = np.zeros(len(F), bool)
    for p in range(6):
        hc = geo.SILVER if p < 2 else geo.BLACK
        comp, n = geo.components(F, (per == p) & (L == hc) & ~frm)
        ar = np.bincount(comp[comp >= 0], weights=A[comp >= 0], minlength=n); hair |= np.isin(comp, np.flatnonzero(ar > 150.0))
    brow = brow_faces(V, F, L, per, frm)
    print("frame faces", int(frm.sum()), "hair", int(hair.sum()), "brow", int(brow.sum()), flush=True)
    keep = frm | hair | brow
    browi = brow.astype(np.int8)
    V, F, L, par, per, prot, keep = S1.run_wrap(V, F, L, par, per, prot, keep, frm)
    frm0 = S1.keep_frm[0]; N, A = geo.normals(V, F); hair = np.zeros(len(F), bool)
    for p in range(6):
        hc = geo.SILVER if p < 2 else geo.BLACK
        comp, n = geo.components(F, (per == p) & (L == hc) & ~frm0 & ~prot)
        ar = np.bincount(comp[comp >= 0], weights=A[comp >= 0], minlength=n); hair |= np.isin(comp, np.flatnonzero(ar > 150.0))
    np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par, prot=prot, frm=frm0 | hair, frm0=frm0)

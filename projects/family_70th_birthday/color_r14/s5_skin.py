"""Stage 5: skin against clothes (hands, fingers, sleeve openings, necklines, hems) re-cut on the contact crease.
usage: python s5_skin.py in.npz out.npz"""
import sys, numpy as np
import geo, snap
from s4_hair import relabel, HAIR, no_new_islands

if __name__ == "__main__":
    z = np.load(sys.argv[1]); V, F, L, par = z["v"], z["f"].astype(np.int64), z["l"].astype(np.int16), z["parent"]
    prot, keep, frm0 = z["prot"], z["frm"], z["frm0"]; per = geo.person_of(par)
    for p in range(6):
        region = (per == p) & (L != HAIR[p])
        fixed = prot | frm0
        A = region & (L == geo.SKIN) & ~fixed
        print(geo.NAMES[p], "skin faces", int(A.sum()), flush=True)
        for it in range(2):
            V, F, L, (region, fixed, par, per, prot, keep, frm0, wasA), A = snap.snap(V, F, L, A, region, fixed, [par, per, prot, keep, frm0, A.copy()], R=2.5, eps=0.25)
            A = no_new_islands(F, A, wasA)
            L = relabel(V, F, L, A, wasA, geo.SKIN, region & ~fixed)
    np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par, prot=prot, frm=keep, frm0=frm0)

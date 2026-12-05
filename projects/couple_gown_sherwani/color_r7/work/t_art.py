"""list the pieces csmooth.cut_artefacts relabels in the r7 chain (centroid, area, label from -> to).
usage: t_art.py bride|groom"""
import sys
sys.path.insert(0, '.')
import numpy as np
import r6, csmooth, s7
orig = csmooth.cut_artefacts
def logged(V, F, L, changed, region, labels, max_mm2, keep, log=print):
    L2, k = orig(V, F, L, changed, region, labels, max_mm2, keep, log=log)
    ch = np.flatnonzero(L2 != L)
    if len(ch):
        _, ar = r6.normals(V, F); cen = V[F].mean(1)
        m = np.zeros(len(F), bool); m[ch] = True
        comp, n = r6.components(F, m)
        for c in np.unique(comp[ch]):
            f = ch[comp[ch] == c]
            print(f"      piece {np.round(cen[f].mean(0), 2).tolist()} {ar[f].sum():.3f} mm2 {int(L[f[0]])}->{int(L2[f[0]])}")
    return L2, k
csmooth.cut_artefacts = logged
p = sys.argv[1]
d = r6.load(f'../color_r6/out/{p}.npz')
(s7.bride_chain if p == 'bride' else s7.groom_chain)(d, log=lambda *a: None)

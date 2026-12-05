"""dev: per spot, the r7 -> r8 changed regions (r8 faces whose label differs from the r7 face at the nearest centroid):
from->to, area, components, the deepest interior point (farthest from unchanged faces) and its depth."""
import sys
sys.path.insert(0, '.')
import numpy as np, r6
from scipy.spatial import cKDTree
import g8_spots as S, g8_moustache as GM
NM = {0: 'skin', 1: 'black', 2: 'white', 3: 'gold', 4: 'purple'}
SP = {'groom': {'G1': (S.G1_C, 4.0), 'G2': (S.G2_C, 3.0), 'G3': (S.G3_C, 3.0), 'G4': (S.G4N_C, 3.0), 'G5': (S.G5_C, 6.0),
                'G6': (GM.C, 9.0)},
      'bride': {'B1': (S.BRIDE_EYES['R'], 6.0), 'B2': (S.BRIDE_EYES['L'], 6.0), 'B5': (S.B5_C, 3.0), 'B4': (S.B4_C, 6.0),
                'B3': (S.B3_C, 4.0)}}
for p, spots in SP.items():
    a = r6.load(f'../color_r7/out/{p}.npz'); b = r6.load(f'out/{p}.npz')
    ca = a['v'][a['f']].mean(1); cb = b['v'][b['f']].mean(1)
    _, arb = r6.normals(b['v'], b['f'])
    for nm, (c, r) in spots.items():
        c = np.asarray(c, float)
        ma = np.linalg.norm(ca - c, axis=1) < r + 1; mb = np.flatnonzero(np.linalg.norm(cb - c, axis=1) < r)
        ia = np.flatnonzero(ma); _, j = cKDTree(ca[ia]).query(cb[mb]); la = a['l'][ia[j]]; lb = b['l'][mb]
        ch = la != lb
        print(f'{p} {nm}: changed {arb[mb[ch]].sum():.3f} mm2 in r {r}')
        un = cKDTree(cb[mb[~ch]])
        for fr, to in sorted(set(zip(la[ch].tolist(), lb[ch].tolist()))):
            m = ch & (la == fr) & (lb == to)
            ar = arb[mb[m]].sum()
            if ar < 0.02: continue
            dep, _ = un.query(cb[mb[m]]); k = np.argmax(dep)
            w = arb[mb[m]]; cen = (cb[mb[m]] * w[:, None]).sum(0) / w.sum()
            print(f'   {NM[fr]:5s}->{NM[to]:5s} {ar:7.3f} mm2  centroid {np.round(cen, 3).tolist()}  deepest {np.round(cb[mb[m]][k], 3).tolist()} depth {dep[k]:.3f}')

"""Couple r5: smooth the face-level r3 teeth outline (gate r5d: wiggle 0.50 rad/mm > 0.475, 1 island 0.03 mm2).
In the objects.json teeth zone (+1 mm), faces labelled skin or white take white when the area-weighted white share of
the faces within R mm (centroids) is > 0.5; repeated N times; then r4/teeth_specks.py merges pieces < 0.1 mm2.
Protected teeth faces (from teeth_r3.py) are re-protected after. usage: teeth_smooth.py in.npz out.npz [R=0.15] [N=2]"""
import json, sys, numpy as np
from scipy.spatial import cKDTree
import geo
zin, zout = sys.argv[1:3]; R = float(sys.argv[3]) if len(sys.argv) > 3 else 0.15; N = int(sys.argv[4]) if len(sys.argv) > 4 else 2
z = dict(np.load(zin)); v = z['v'].astype(float); f = z['f'].astype(np.int64); L = z['l'].astype(np.int64).copy()
x0, x1, y0, y1, z0, z1 = json.load(open(geo.C.parent / 'objects.json'))['boundaries'][0]['zone']
c = v[f].mean(1); n_, A = geo.normals(v, f)
inz = (c[:, 0] > x0 - 1) & (c[:, 0] < x1 + 1) & (c[:, 1] > y0 - 1) & (c[:, 1] < y1 + 1) & (c[:, 2] > z0 - 1) & (c[:, 2] < z1 + 1)
sel = np.flatnonzero(inz & np.isin(L, [geo.SKIN, geo.WHITE])); T = cKDTree(c[sel]); nb = T.query_ball_point(c[sel], R)
for it in range(N):
    w = (L[sel] == geo.WHITE) * A[sel]
    share = np.array([w[j].sum() / A[sel][j].sum() for j in nb])
    new = np.where(share > 0.5, geo.WHITE, geo.SKIN); ch = (new != L[sel]).sum(); L[sel] = new
    print('pass %d: %d faces changed' % (it + 1, ch))
z['l'] = L.astype(z['l'].dtype)
pr = z['protect'].copy(); pr[sel[L[sel] == geo.WHITE]] = True; z['protect'] = pr
np.savez(zout, **z)

"""Collar stand behind the neck: cut the triangles exactly along the sculpted neck/collar crease (shared
pipeline.contact.split_by_field, conforming, surface unchanged), green below, skin above. The label staircase along the
long sliver triangles of the collar top could not be smoothed by contour_split.
Crease = median z of CONCAVE edges with dihedral > 40 deg in 5-deg bins round the neck (printable.npz), theta 35-140.
usage: collar_cut.py in.npz out.npz"""
import sys, numpy as np, trimesh
sys.path.insert(0, r'C:\Users\tejas\Documents\figurines')
from pipeline.contact import split_by_field
p = np.load('printable.npz'); m = trimesh.Trimesh(p['v'], p['f'], process=False)
ang = np.degrees(m.face_adjacency_angles); mid = m.vertices[m.face_adjacency_edges].mean(1)
th_e = np.degrees(np.arctan2(mid[:, 1], mid[:, 0]))
se = (mid[:, 1] > -2) & (mid[:, 2] > 75) & (mid[:, 2] < 84) & (np.abs(mid[:, 0]) < 16) & (ang > 40) & ~m.face_adjacency_convex
bins = np.arange(35, 141, 5.0); cz = np.array([np.median(mid[se & (np.abs(th_e - t) < 5), 2]) if (se & (np.abs(th_e - t) < 5)).sum() >= 8 else np.nan for t in bins])
ok = ~np.isnan(cz); bins, cz = bins[ok], cz[ok]
cz = np.convolve(np.r_[cz[0], cz, cz[-1]], [0.25, 0.5, 0.25], 'valid')       # light smoothing of the crease curve
print('crease z by theta:', ' '.join('%g:%.2f' % (b, c) for b, c in zip(bins, cz)))
z = dict(np.load(sys.argv[1])); V, F, L = z['v'], z['f'], z['l'].astype(np.int64)
thv = np.degrees(np.arctan2(V[:, 1], V[:, 0])); f_v = V[:, 2] - np.interp(thv, bins, cz)
c = V[F].mean(1); thf = np.degrees(np.arctan2(c[:, 1], c[:, 0]))
mask = (thf > bins[0]) & (thf < bins[-1]) & (c[:, 2] > 72) & (c[:, 2] < 84) & np.isin(L, [0, 3])
V2, F2, L2, P2 = split_by_field(V, F, L, f_v, mask, 3, 0, z.get('parent'))
z.update(v=V2, f=F2, l=L2.astype(z['l'].dtype)); z['parent'] = P2
if 'protect' in z: z['protect'] = np.asarray(z['protect'])[...]          # protect is added after this step
np.savez(sys.argv[2], **z)
tm = trimesh.Trimesh(V2, F2, process=False)
print('collar cut: %d -> %d faces, watertight %s, area %.6f -> %.6f' % (len(F), len(F2), tm.is_watertight, trimesh.Trimesh(V, F, process=False).area, tm.area))

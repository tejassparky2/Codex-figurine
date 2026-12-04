"""Smooth a two-colour boundary at SUB-TRIANGLE resolution from any view (the sides of a head: beard edge behind the
jaw, sideburns, ear rims), where whole-triangle relabelling leaves a sawtooth (owner r5m side circles, 2026-12-04).
The part is moved into a view frame (cam_at convention of rt.py: d = (sin yaw cos el, cos yaw cos el, -sin el),
screen right s = d x z, up u = s x d), face ids are rendered orthographically, the a/b boundary is Gaussian-smoothed
in that image (sigma mm), and decal_refine.py splits the visible faces inside the window and repaints them.
'cap', 'src', 'protect' follow decal_refine's parent index.
usage: side_decal.py part_in.npz part_out.npz cx cy cz yaw el X0 X1 Z0 Z1 [sigma=0.35] [levels=1] [a=0] [b=1] [ppm=40]
  (window X0..Z1 in mm in the view plane, relative to the centre; whole 150 mm frame centre)"""
import math, subprocess, sys, numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, __import__('os').path.dirname(__file__))
import rt
from pipeline.camera import Camera
DR = r'C:\Users\tejas\Documents\figurines\projects\white_tee_jeans\color\tools\decal_refine.py'
S = 130 / 150; DZ = -0.8667
a = sys.argv; pin, pout = a[1], a[2]; ctr = np.array([float(x) for x in a[3:6]]); yaw, el = float(a[6]), float(a[7])
X0, X1, Z0, Z1 = map(float, a[8:12]); sg = float(a[12]) if len(a) > 12 else 0.35; lev = a[13] if len(a) > 13 else '1'
A_ = int(a[14]) if len(a) > 14 else 0; B_ = int(a[15]) if len(a) > 15 else 1; PPM = float(a[16]) if len(a) > 16 else 40.0
ya, ea = math.radians(yaw), math.radians(el)
d = np.array([math.sin(ya) * math.cos(ea), math.cos(ya) * math.cos(ea), -math.sin(ea)])
s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s); u = np.cross(s, d); M = np.stack([s, d, u])
z = dict(np.load(pin)); Vw = (z['v'].astype(float) - [0, 0, DZ]) / S; F = z['f'].astype(np.int64); L = z['l'].astype(np.int64)
Q = (Vw - ctr) @ M.T
pad = 1.0; x0, x1, z0, z1 = X0 - pad, X1 + pad, Z0 - pad, Z1 + pad
W, H = int((x1 - x0) * PPM), int((z1 - z0) * PPM); dist = 3000.0
cam = Camera([(x0 + x1) / 2, -dist, (z0 + z1) / 2], [0, 1.0, 0], [1.0, 0, 0], [0, 0, 1.0], 2 * math.atan((z1 - z0) / 2 / dist), W, H,
             near=dist - 200, far=dist + 200)
sc = rt.Scene(V=Q, F=F, L=L); ids = np.asarray(sc.R.ids(cam)).astype(np.int64)
ids[ids >= len(F)] = -1
lab = np.where(ids >= 0, L[np.maximum(ids, 0)], -1); inab = np.isin(lab, [A_, B_])
num = ndi.gaussian_filter(((lab == B_) & inab).astype(float), sg * PPM); den = ndi.gaussian_filter(inab.astype(float), sg * PPM)
cls = np.where(inab, np.where(num / np.maximum(den, 1e-6) > 0.5, B_, A_), -1)
print('view %dx%d px, a/b px %d, design changes %d px (%.2f mm2 view)' % (W, H, inab.sum(), (inab & (cls != lab)).sum(), (inab & (cls != lab)).sum() / PPM ** 2))
def edges(im):
    e = np.zeros(im.shape, bool); e[:, 1:] |= im[:, 1:] != im[:, :-1]; e[1:, :] |= im[1:, :] != im[:-1, :]; return e & inab
band = ndi.distance_transform_edt(~(edges(cls) | edges(lab))) < max(0.5, 1.2 * sg) * PPM
lock = np.ones(len(F), bool); lock[np.unique(ids[band & (ids >= 0)])] = False
np.save(pout + '.lock.npy', lock); print('faces near the boundary (refined): %d' % (~lock).sum())
tmp = pout + '.tmp_in.npz'; np.savez(tmp, v=Q, f=F, l=L, parent=np.arange(len(F)))
np.save(pout + '.cls.npy', cls); np.save(pout + '.ids.npy', ids)
subprocess.run([sys.executable, DR, tmp, pout + '.cls.npy', pout + '.ids.npy', pout + '.tmp_out.npz', '--cam', str(x0), str(z1), str(PPM),
                '--win', str(X0), str(X1), str(Z0), str(Z1), '--levels', lev, '--min-mm2', '0.05', '--lock', pout + '.lock.npy'], check=True)
r = dict(np.load(pout + '.tmp_out.npz')); par = r['parent']; V2 = (r['v'] @ M + ctr) * S + [0, 0, DZ]
out = dict(v=V2.astype(z['v'].dtype), f=r['f'].astype(z['f'].dtype), l=r['l'].astype(z['l'].dtype))
for k in z:
    if k not in out and len(z[k]) == len(F): out[k] = z[k][par]
np.savez(pout, **out)
import os
for t in (tmp, pout + '.tmp_out.npz', pout + '.cls.npy', pout + '.ids.npy', pout + '.lock.npy'): os.remove(t)
print('%d -> %d faces' % (len(F), len(r['f'])))

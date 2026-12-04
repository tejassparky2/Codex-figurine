"""Relief (height above a smoothed surface) on printable.npz in the face box, saved as relief.npy (per vertex, NaN outside)
and an image on the front camera r2/relief.png (red = raised, blue = sunk), black outline = current labels' black."""
import numpy as np
from scipy.sparse import coo_matrix, diags
from PIL import Image
z = np.load('printable.npz'); V, F = z['v'], z['f']; n = len(V)
c = V[F].mean(1)
box = (V[:, 0] > -16) & (V[:, 0] < 16) & (V[:, 2] > 72) & (V[:, 2] < 99) & (V[:, 1] < 2)
fsel = box[F].all(1); Fs = F[fsel]; used = np.unique(Fs); idx = -np.ones(n, int); idx[used] = np.arange(len(used))
Vs = V[used]; Fl = idx[Fs]; m = len(Vs)
e = np.r_[Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]]
A = coo_matrix((np.ones(2*len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(m, m)).tocsr(); A.data[:] = 1
Dinv = diags(1/np.asarray(A.sum(1)).ravel()); Wm = Dinv @ A
S = Vs.copy()
for _ in range(400): S = 0.5*S + 0.5*(Wm @ S)
N = np.zeros_like(Vs); fn = np.cross(Vs[Fl[:, 1]] - Vs[Fl[:, 0]], Vs[Fl[:, 2]] - Vs[Fl[:, 0]])
for k in range(3): np.add.at(N, Fl[:, k], fn)
N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
r = ((Vs - S)*N).sum(1)
rel = np.full(n, np.nan); rel[used] = r; np.save('relief.npy', rel)
print('relief: %d verts, p5 %.2f p50 %.2f p95 %.2f p99 %.2f mm' % (m, *np.percentile(r, [5, 50, 95, 99])))
ids = np.load('r2/face_id.npy'); fr = np.nanmean(rel[F], 1)
lab = np.load('materials.npy')
img = np.full(ids.shape + (3,), 255, 'u1'); ok = ids >= 0
v = np.clip(np.nan_to_num(fr[np.clip(ids, 0, None)]) / 0.6, -1, 1)
img[..., 0] = np.where(ok, 255*np.clip(1 + np.minimum(v, 0), 0, 1), 255); img[..., 1] = np.where(ok, 255*(1 - np.abs(v)), 255)
img[..., 2] = np.where(ok, 255*np.clip(1 - np.maximum(v, 0), 0, 1), 255)
blk = ok & (lab[np.clip(ids, 0, None)] == 1)
edge = blk ^ np.roll(blk, 1, 0) | blk ^ np.roll(blk, 1, 1); img[edge] = 0
Image.fromarray(img).save('r2/relief.png'); print('ok')

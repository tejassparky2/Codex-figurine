"""Flat-shaded front close-up of a labelled bust (orthographic along +Y), for checking face paint.
python face_view.py <print_dir> out.png labels_a.npy [labels_b.npy ...]   (z range from the top 35% of the mesh)"""
import sys, json, numpy as np
from PIL import Image
D, out, labs = sys.argv[1], sys.argv[2], sys.argv[3:]
d = np.load(f'{D}/bust_r.npz'); v, f = d['v'], d['f']; pal = json.load(open(f'{D}/color.json'))['palette']
P = np.array([[int(h[i:i+2], 16) for i in (1, 3, 5)] for h in pal], float)
fn = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]); fn /= np.linalg.norm(fn, axis=1)[:,None]+1e-12
sh = np.clip(0.35 + 0.65*np.clip(-fn[:,1]*0.8 + fn[:,2]*0.4 - fn[:,0]*0.2, 0, 1), 0, 1)
z1 = v[:,2].max(); z0 = z1 - 0.38*np.ptp(v[:,2]); top = v[v[:,2] > z0]; x0, x1 = top[:,0].min(), top[:,0].max()
PX = 0.06; W = int((x1-x0)/PX)+1; H = int((z1-z0)/PX)+1
# dense barycentric samples per front-facing face
sel = np.nonzero((fn[:,1] < 0) & (v[f].max(1)[:,2] > z0))[0]
r = np.random.default_rng(0); k = 12
u = r.random((k, 2)); m = u.sum(1) > 1; u[m] = 1-u[m]
A, B, C = v[f[sel,0]], v[f[sel,1]], v[f[sel,2]]
pts = A[None] + u[:,0,None,None]*(B-A)[None] + u[:,1,None,None]*(C-A)[None]          # k x n x 3
gx = ((pts[...,0]-x0)/PX).astype(int); gz = ((z1-pts[...,2])/PX).astype(int); dep = pts[...,1]
ok = (gx>=0)&(gx<W)&(gz>=0)&(gz<H)
fid = np.broadcast_to(sel[None], gx.shape)
gx, gz, dep, fid = gx[ok], gz[ok], dep[ok], fid[ok]
o = np.lexsort((dep, gz*W+gx)); key = (gz*W+gx)[o]; first = np.r_[True, key[1:] != key[:-1]]
pix, face = key[first], fid[o][first]
tiles = []
for L in labs:
    lab = np.load(f'{D}/{L}'); img = np.full((H*W, 3), 235.0)
    img[pix] = P[lab[face]] * sh[face][:,None]
    tiles.append(Image.fromarray(img.reshape(H, W, 3).astype(np.uint8)))
s = Image.new('RGB', (sum(t.width for t in tiles)+10*(len(tiles)-1), H), 'white'); x = 0
for t in tiles: s.paste(t, (x, 0)); x += t.width+10
s.save(out); print(out, s.size)

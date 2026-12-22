"""hand_flat.py : dad's sculpted resting hand (on the boy's shoulder) unrolled from the shoulder onto a plane -> hand_flat.npz
volume U[s, z, h]: s = along the shoulder's arc (towards the finger tips), z = up (thumb side), h = height above the shirt, 0.1 mm"""
import numpy as np, arm_pieces as A
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
from PIL import Image
G = A.G; V, F, L = A.PARTS['boy']; C = V[F].mean(1)
B = (-60, -30, -20, 20, 60, 92); g = A.Grid(B); o = g.inside(V, F); P = g.pts()
near_ = cKDTree(C).query(P[o], workers=-1)[1]; od = np.zeros_like(o); od[o] = L[near_] == 0
lab, n = nd.label(od)
fa = C[(L == 0) & (C[:, 0] < -46) & (C[:, 2] > 70) & (C[:, 2] < 84) & (C[:, 1] > -8) & (C[:, 1] < 10)]; q = ((fa - [B[0], B[2], B[4]]) / G).astype(int); ids = lab[tuple(q.T)]; k = np.bincount(ids[ids > 0]).argmax(); od = lab == k; print('hand voxels mm3 %.0f' % (od.sum() * G ** 3))
hf = cKDTree(P[od][::50]); sh = C[(L == 4)]; sh = sh[(hf.query(sh, workers=-1)[0] < 5) & (sh[:, 2] > 62)]; cx, cy = -38., -4.
ang = lambda x, y: np.arctan2(-(y - cy), -(x - cx))                 # 0 = straight out (-x), + = towards the front (-y)
th = ang(sh[:, 0], sh[:, 1]); r = np.hypot(sh[:, 0] - cx, sh[:, 1] - cy); print('shirt pts', len(sh), 'th', np.degrees(np.percentile(th, [1, 50, 99])).round(), 'r', np.percentile(r, [1, 50, 99]).round(1), 'z', sh[:, 2].min().round(1), sh[:, 2].max().round(1))
R0 = 11.; rng = np.random.default_rng(0); m = rng.permutation(len(sh))[:2500]; f = RBFInterpolator(np.c_[th[m] * R0, sh[m, 2]], r[m], neighbors=120, smoothing=20., kernel='thin_plate_spline')
s = np.arange(-24, 20, G); z = np.arange(62, 90, G); h = np.arange(-1.5, 11, G); S, Z = np.meshgrid(s[::5], z[::5], indexing='ij'); rs = f(np.c_[S.ravel(), Z.ravel()]).reshape(S.shape); rs = np.clip(rs, 4, 14); rs = nd.zoom(rs, (len(s) / rs.shape[0], len(z) / rs.shape[1]), order=1)
U = np.zeros((len(s), len(z), len(h)), np.float32); ds = nd.gaussian_filter(A.sdf(od), .8); t = s / R0
for i, hh in enumerate(h):
    rr = rs + hh; x = cx - np.cos(t)[:, None] * rr; y = cy - np.sin(t)[:, None] * rr; U[:, :, i] = nd.map_coordinates(ds, [(x - B[0]) / G, (y - B[2]) / G, np.broadcast_to((z - B[4]) / G, x.shape)], order=1, mode='nearest')
np.savez('hand_flat.npz', U=U, s=s, z=z, h=h)
top = np.where((U < 0).any(2), h[len(h) - 1 - np.argmax(U[:, :, ::-1] < 0, 2)], np.nan); low = np.where((U < 0).any(2), h[np.argmax(U < 0, 2)], np.nan)
def pic(H):
    H = H[:, ::-1].T; gx = np.gradient(np.nan_to_num(nd.gaussian_filter(np.nan_to_num(H, nan=-2), .7)), G); nn = np.stack([-gx[1], gx[0], np.ones_like(H)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True); c = np.clip(nn @ np.array([-.5, .5, .7]), 0, 1); c[np.isnan(H)] = 1; return (c * 255).astype(np.uint8)
im = np.vstack([pic(top), pic(-low)]); Image.fromarray(im).resize((im.shape[1] * 3, im.shape[0] * 3), 3).save('../renders/arms/hand_flat.png')

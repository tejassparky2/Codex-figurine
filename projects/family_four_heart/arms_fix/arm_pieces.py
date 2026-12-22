"""Add-on pieces for the printed family of 4: the boy's inner forearm + hand (mirrored from his own sculpted arm) and mom's elbow.
Both push on from behind (+y): material that would have to pass through a printed part is removed, so the way in is always free.
python arm_pieces.py   -> boy_arm.npz, mom_elbow.npz (v, f, l=0) in the model's own frame"""
import sys, numpy as np
from scipy import ndimage as nd0
try: import cupy as cp; from cupyx.scipy import ndimage as cnd
except Exception: cp = None
class nd:                                                              # scipy.ndimage on the graphics card, on the processor if it does not fit
    @staticmethod
    def _run(name, args, kw):
        if cp is not None and not kw.get('return_indices'):
            try:
                a = [cp.asarray(np.ascontiguousarray(x)) if isinstance(x, np.ndarray) else (cp.stack([cp.asarray(np.ascontiguousarray(y), cp.float32) for y in x]) if name == 'map_coordinates' and isinstance(x, (list, tuple)) else x) for x in args]; r = getattr(cnd, name)(*a, **kw); r = tuple(cp.asnumpy(q) if isinstance(q, cp.ndarray) else q for q in r) if isinstance(r, tuple) else cp.asnumpy(r); del a; cp.get_default_memory_pool().free_all_blocks(); return r
            except Exception as e: cp.get_default_memory_pool().free_all_blocks(); print('cpu', name, type(e).__name__)
        return getattr(nd0, name)(*args, **kw)
for _n in ('distance_transform_edt', 'gaussian_filter', 'map_coordinates', 'label'): setattr(nd, _n, staticmethod(lambda *a, _n=_n, **k: nd._run(_n, a, k)))
nd.sum = staticmethod(lambda o, l, i: np.bincount(np.asarray(l).ravel(), np.asarray(o).ravel().astype(float), minlength=max(i) + 1)[list(i)]); nd.zoom = nd0.zoom; nd.binary_erosion = nd0.binary_erosion
from scipy.interpolate import CubicSpline
from skimage.measure import marching_cubes
from pathlib import Path
R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R / 'scripts')]
from joint_minwall import column_crossings
J = R / 'projects/family_four_heart/ready'; O = Path(__file__).resolve().parent; G = .1; GAP = .2
def load(n, d): z = np.load(J / d / f'{n}.npz'); return z['v'].astype(float), z['f'].astype(np.int64), z['l']
PARTS = {n: load(n, d) for n, d in (('boy', 'parts5'), ('mom', 'parts5'), ('dad', 'parts6'), ('girl', 'parts6'))}
class Grid:
    def __init__(s, box): s.ax = [np.arange(box[2*i], box[2*i+1], G) for i in range(3)]; s.shape = tuple(map(len, s.ax))
    def inside(s, V, F):
        i, k, y, sg = column_crossings(V, F, s.ax[0], s.ax[2]); jb = np.clip(np.ceil((y - s.ax[1][0]) / G).astype(int), 0, s.shape[1])
        d = np.zeros((s.shape[0], s.shape[1] + 1, s.shape[2]), np.int16); np.add.at(d, (i, jb, k), sg); return np.cumsum(d, 1)[:, :-1] > 0
    def pts(s): return np.stack(np.meshgrid(*s.ax, indexing='ij'), -1).astype(np.float32)
def sdf(o): return (nd.distance_transform_edt(~o) - nd.distance_transform_edt(o)).astype(np.float32) * G
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def tube(P, pts, rad, n=40):
    x = cp if cp is not None else np; Q = x.asarray(P); t = np.linspace(0, 1, len(pts)); s = np.linspace(0, 1, n); C = CubicSpline(t, np.array(pts, float))(s).astype('f4'); r = np.interp(s, t, rad).astype('f4'); d = x.full(P.shape[:3], 99, x.float32)
    for a, b, ra, rb in zip(C[:-1], C[1:], r[:-1], r[1:]):
        u = b - a; q = Q - x.asarray(a); w = x.clip((q @ x.asarray(u)) / float(u @ u), 0, 1); q -= w[..., None] * x.asarray(u); d = x.minimum(d, x.sqrt((q * q).sum(-1)) - (float(ra) + float(rb - ra) * w))
    if x is np: return d
    d = cp.asnumpy(d); del Q, q, w; cp.get_default_memory_pool().free_all_blocks(); return d
def soften(D, Q, c, R=2.6, sig=7):
    """blend the join at point c smooth (wrist)"""
    w = np.clip(1.5 - np.linalg.norm(Q - np.array(c, 'f4'), axis=-1) / R, 0, 1); w = w * w * (3 - 2 * w); return D * (1 - w) + nd.gaussian_filter(D, sig) * w
def finish(D, solid, name, g, open_r=.42):
    """cut the printed parts (+ gap) and their shadow behind them, drop flakes, keep one body, write the mesh"""
    S = sdf(solid) - GAP; block = S < 0; ahead = np.flip(np.maximum.accumulate(np.flip(block, 1), 1), 1)      # printed material further back = in the way
    D = np.maximum(D, -S); D[ahead] = np.maximum(D[ahead], .5)
    o = D < 0; e = nd.distance_transform_edt(o) * G > open_r; o2 = o & (nd.distance_transform_edt(~e) * G <= open_r + .05)
    lab, n = nd.label(o2); k = 1 + np.argmax(nd.sum(o2, lab, range(1, n + 1))); o2 = lab == k
    D = np.where(o2, D, np.maximum(D, .05)); D = nd.gaussian_filter(D, .8)
    v, f, _, _ = marching_cubes(np.pad(D, 1, constant_values=5.), 0.); v = (v - 1) * G + [a[0] for a in g.ax]; f = f[:, ::-1]
    vol = np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6
    if vol < 0: f = f[:, ::-1]
    np.savez(O / f'{name}.npz', v=v.astype(np.float32), f=f.astype(np.int32), l=np.zeros(len(f), np.uint8)); print(name, 'mm3 %.0f' % abs(vol), 'size', np.ptp(v, 0).round(1), 'faces', len(f), 'thickest %.1f' % (2 * G * nd.distance_transform_edt(o2).max()))
def boy():
    """his forearm: a hollow end that grips the stub like a connector (open only where dad's body is), a smooth arm, and his OWN other hand mirrored
    (owner 2026-12-22: the open hand copied from dad's was "worst", reverted to this one)"""
    V, F, L = PARTS['boy']; dg = Grid((-56, -42, -16, -3, 35.5, 60)); o = dg.inside(V, F)
    C = V[F].mean(1); m = ((C > [-58, -18, 33]) & (C < [-40, 0, 62])).all(1); arm = (L == 0) | ((L == 1) & (C[:, 0] < -43))
    from scipy.spatial import cKDTree
    P = dg.pts(); q = P[o]; near = cKDTree(C[m]).query(q, workers=-1)[1]; keep = arm[m][near]; od = np.zeros_like(o); od[o] = keep
    lab, n = nd.label(od); od = lab == 1 + np.argmax(nd.sum(od, lab, range(1, n + 1))); ds = nd.gaussian_filter(sdf(od), 1.)
    g = Grid((-37, -3, 3, 27, 55, 79)); Q = g.pts()
    E = np.array(PRM['E']); c0 = np.array([-50.1, -9.7, 55.]); a, b = np.radians(PRM['yaw']), np.radians(PRM['pitch'])
    # new -> donor: x' = z0 - z, y' = y0 - y, z' = x - x0 (mirrored left hand, palm on dad's back, thumb up); yaw turns the hand onto the back
    q = Q - E; x = q[..., 0] * np.cos(a) + q[..., 1] * np.sin(a); y = -q[..., 0] * np.sin(a) + q[..., 1] * np.cos(a); z = q[..., 2]
    x, z = x * np.cos(b) + z * np.sin(b), -x * np.sin(b) + z * np.cos(b)
    q = np.stack([c0[0] + z, c0[1] - y, c0[2] - x]); idx = [(q[i] - dg.ax[i][0]) / G for i in range(3)]
    D = nd.map_coordinates(ds, idx, order=1, mode='nearest'); D = np.where(x < c0[2] - PRM['wz'], c0[2] - PRM['wz'] - x, D)      # the hand only: below the wristband
    def back(zz):                                                       # donor slice centre -> new frame, and its mean radius
        k = int((zz - dg.ax[2][0]) / G); i, j = np.nonzero(od[:, :, k]); c = np.array([dg.ax[0][i].mean(), dg.ax[1][j].mean()]); r = np.sqrt(len(i) * G * G / np.pi)
        X, Y, Z = c0[2] - zz, c0[1] - c[1], c[0] - c0[0]; X, Z = X * np.cos(b) - Z * np.sin(b), X * np.sin(b) + Z * np.cos(b)
        return E + [X * np.cos(a) - Y * np.sin(a), X * np.sin(a) + Y * np.cos(a), Z], r
    w1, r1 = back(PRM['wz'] - .3); w2, r2 = back(PRM['wz'] - 1.6); print('wrist', w1.round(1), round(r1, 2), w2.round(1), round(r2, 2))
    D = smin(D, tube(Q, PRM['path'] + [tuple(w1), tuple(w2)], PRM['rad'] + [r1 * .98, r2 * .9]), PRM['k']); D = np.maximum(D, PRM['yend'] - Q[..., 1])
    solid = np.zeros(g.shape, bool)
    for n in ('boy', 'dad'): solid |= g.inside(*PARTS[n][:2])
    finish(D, solid, 'boy_arm', g)
def mom():
    g = Grid((-2, 24, 8, 34, 62, 90)); Q = g.pts(); solid = np.zeros(g.shape, bool)
    for n in ('mom', 'dad'): solid |= g.inside(*PARTS[n][:2])
    finish(tube(Q, PRM['mpath'], PRM['mrad']), solid, 'mom_elbow', g)
PRM = dict(E=[-24.5, 18.2, 64.5], yaw=-6., pitch=6., wz=46.6, yend=6.2, path=[(-31.0, 7.6, 67.1), (-30.0, 12.1, 65.8), (-26.8, 16.8, 64.4), (-22.0, 18.4, 64.6)], rad=[4.35, 4.25, 3.6, 3.2], k=.8,
           mpath=[(7.2, 23.5, 80.), (10.8, 25., 76.8), (15.5, 23.9, 73.2), (14.7, 19.8, 70.6)], mrad=[4.8, 4.85, 4.95, 4.2])
if __name__ == '__main__':
    w = sys.argv[1:] or ['boy', 'mom']; [globals()[k]() for k in w]

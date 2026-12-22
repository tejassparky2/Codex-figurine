"""strong_arms.py mom|boy : hidden strength + glue room for the two new arms (owner 2026-12-22: "glues perfectly and strong enough to survive shipping")
 1 the air between the wrist and dad's back is filled from behind the wrist (inside its silhouette, INSET mm in, so nobody sees it): thicker wrist + more glue surface
 2 room to the printed parts: super glue gel (rated to .25 mm): .22 mm over dad's back, .30 only on his support marks; .22-.30 on the boy's stub (scarred)
 3 boy: the lip of the hollow end thinner than .5 mm is cut off (the stub behind it has the same skin colour)
 Way in from behind stays free: whatever would have to pass through a printed part is cut.   mom4.npz -> mom5.npz, boy_arm.npz -> boy_arm2.npz"""
import sys, numpy as np, manifold3d as m3, arm_pieces as A
from scipy import ndimage as ni
from scipy.spatial import cKDTree
nd, G, O = A.nd, A.G, A.O; who = sys.argv[1]
CF = dict(mom=dict(src='mom4', out='mom5', box=(-22, 5, 6, 27, 70, 92), x=(-19, 1.2), deep=3.2, ramp=5.0, inset=.55, on=('dad',)),
          boy=dict(src='boy_arm', out='boy_arm2', box=(-38, -4, 0, 25, 55, 79), x=(-23.5, -5), deep=2.4, ramp=4.0, inset=.55, on=('dad', 'boy')))[who]
z = np.load(O / f"{CF['src']}.npz"); V = z['v'].astype(float); F = z['f'].astype(np.int64); L = z['l']; g = A.Grid(CF['box']); X, Y, Z = np.meshgrid(*g.ax, indexing='ij', sparse=True); X, Y, Z = [q.astype('f4') for q in (X, Y, Z)]
o = g.inside(V, F); P = {n: g.inside(*A.PARTS[n][:2]) for n in CF['on']}; D = {n: nd.gaussian_filter(A.sdf(P[n]), .7) for n in P}
lab, n = ni.label(o); s = np.bincount(lab.ravel()); s[0] = 0
def mesh(f):                                     # field < 0 -> closed manifold
    v, t, _, _ = A.marching_cubes(np.pad(f, 1, constant_values=5.).astype('f4'), 0.); v = (v - 1) * G + [a[0] for a in g.ax]
    m = m3.Manifold(m3.Mesh(v.astype('f4'), t[:, ::-1].astype('u4'))); return m if m.volume() > 0 else m3.Manifold(m3.Mesh(v.astype('f4'), t.astype('u4')))
# 1 fill behind the wrist: only the arm itself (the piece of o behind dad, y above his back)
dtop = np.where(P['dad'].any(1), g.ax[1][-1] - np.argmax(P['dad'][:, ::-1], 1) * G, -99.).astype('f4'); arm = o & (Y > dtop[:, None, :] - .5) & (X > CF['x'][0] - 2) & (X < CF['x'][1] + 3)
if who == 'mom': arm &= (Y > 12)
sil = arm.any(1); ylo = np.where(sil, g.ax[1][np.argmax(arm, 1)], 99.).astype('f4'); yhi = np.where(sil, g.ax[1][-1] - np.argmax(arm[:, ::-1], 1) * G, -99.).astype('f4')
ins = (nd.distance_transform_edt(sil) * G).astype('f4'); gap = ylo - dtop; ok = sil & (gap < CF['deep']) & (gap > .2)
xx = g.ax[0][:, None]; w = np.clip((CF['x'][1] - xx) / CF['ramp'], 0, 1) if who == 'mom' else np.clip((xx - CF['x'][0]) / CF['ramp'], 0, 1); w = (w * w * (3 - 2 * w)).astype('f4')      # fades out towards the elbow
low = np.maximum(dtop + .2, np.where(ylo < 90, ylo, 0) - CF['deep'] * w); idx = ni.distance_transform_edt(~sil, return_distances=False, return_indices=True); low = low[tuple(idx)]; low = nd.gaussian_filter(low, 4).astype('f4'); low = np.maximum(low, nd.gaussian_filter(np.where(dtop > 0, dtop, 0) + .2, 1.5))
mid = np.where(sil, (np.where(ylo < 90, ylo, 0) + np.where(yhi > 0, yhi, 0)) / 2, 0)[tuple(idx)]; mid = nd.gaussian_filter(mid.astype('f4'), 3)
side = nd.gaussian_filter((CF['inset'] - ins).astype('f4'), 1.5); xr = np.maximum(CF['x'][0] - xx, xx - CF['x'][1]).astype('f4')
Ff = np.maximum(np.maximum(low[:, None, :] - Y, Y - mid[:, None, :]), np.maximum(side, xr)[:, None, :]); Ff = nd.gaussian_filter(Ff.astype('f4'), 1.2)
fill = Ff < 0; print('fill new volume %.1f mm3'%((fill & ~o).sum() * G ** 3))
# 2 room
ds = np.load(A.J / 'hit_dad.npy'); dc = A.PARTS['dad'][0][A.PARTS['dad'][1][ds]].mean(1); q = g.pts(); near = D['dad'] < 1; sc = np.full(near.shape, 9., 'f4'); sc[near] = cKDTree(dc).query(q[near], workers=-1)[0]; del q
CL = (.18 + .08 * np.clip(1.6 - sc, 0, 1)).astype('f4'); CL = nd.gaussian_filter(CL, 3)      # + .04 of the voxel step = .22 / .30 real
room = (D['dad'] - CL).astype('f4')
if who == 'mom': room = np.where((X < CF['x'][1] + 1) & (Y > 11.5), room, .5)       # only under the hand and wrist: her glue faces with dad stay as printed and fitted
if who == 'boy':
    vis = nd.distance_transform_edt(o | P['boy'] | P['dad']) * G; c = .22 + .08 * np.clip((vis - .5) / .8, 0, 1); room = np.minimum(room, D['boy'] - c)
    blk = room < 0; ahead = np.flip(np.maximum.accumulate(np.flip(blk, 1), 1), 1); room = np.minimum(room, np.where(ahead, -.3, .3)); room = nd.gaussian_filter(room.astype('f4'), .7)
new = (o | fill) & ~(room < 0)
cut = room
if who == 'boy':                                 # 3 thin lip
    e = nd.distance_transform_edt(new) * G > .25; op = new & (nd.distance_transform_edt(~e) * G <= .30); near = (nd.distance_transform_edt(~P['boy']) * G < 1.6); th = new & ~op & near; th = ni.binary_opening(th, iterations=1)
    T = nd.gaussian_filter((nd.distance_transform_edt(~th) * G - .16).astype('f4'), 1.0); cut = np.minimum(cut, T); print('thin lip cut %.1f mm3'%(th.sum() * G ** 3))
a = m3.Manifold(m3.Mesh(V.astype('f4'), F.astype('u4'))); assert a.status() == m3.Error.NoError, a.status(); v0 = a.volume()
r = (a + mesh(Ff)) - mesh(cut.astype('f4')); parts = sorted(r.decompose(), key=lambda q: -q.volume()); print('bodies', len(parts), [round(q.volume(), 2) for q in parts[:5]]); r = parts[0]; q = r.to_mesh(); v = np.asarray(q.vert_properties)[:, :3].astype(float); f = np.asarray(q.tri_verts).astype(np.int64)
t = cKDTree(V[F].mean(1)); dd, i = t.query(v[f].mean(1), workers=-1); l = L[i].copy(); newf = dd > .05; l[newf & (v[f].mean(1)[:, 0] < CF['x'][1] + 1)] = 0
out = dict(v=v.astype('f4'), f=f, l=l)
for k in ('cap', 'protect'):
    if k in z.files: q2 = z[k][i].copy(); q2[newf] = False if k == 'cap' else q2[newf]; out[k] = q2
np.savez(O / f"{CF['out']}.npz", **out); print(who, 'volume %.1f -> %.1f'%(v0, r.volume()), 'faces', len(f))

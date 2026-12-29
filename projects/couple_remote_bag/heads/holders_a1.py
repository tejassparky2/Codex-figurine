"""holders_a1.py : the REAL small parts of order 61 on one A1 plate: 2 necks, 3 plugs (1 spare), 6 lock discs (2 spare), 1 fit block with the three holes they are glued into.  heads/a1/w/p_*.npz ; positions for the G-code measuring in heads/a1/w/where.json"""
import sys, json, os; sys.path[:0] = ['projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, seat
D = 'projects/couple_remote_bag/heads/a1/w/'; os.makedirs(D, exist_ok=True); W = {}
def lay(n, m, x, y, centre=None):
    b = m.bounding_box(); c = centre or ((b[0] + b[3]) / 2, (b[1] + b[4]) / 2); m = m.translate((x - c[0], y - c[1], -b[2])); u = m.to_mesh(); assert len(m.decompose()) == 1; np.savez(D + n + '.npz', v=np.asarray(u.vert_properties)[:, :3].astype(float), f=np.asarray(u.tri_verts).astype(np.int64), l=np.zeros(len(u.tri_verts), int)); print(n, [round(q, 1) for q in m.bounding_box()], round(m.volume() / 1000, 2), 'cm3'); return -b[2]
for k, x in (('w', -14), ('m', -36)):
    X, Y, zt, sink = seat.SEATS[k]; up = lay('p_neck_' + ('her' if k == 'w' else 'him'), seat.neck_part(k), x, 0, (X, Y)); W['neck ' + k] = [x, 0, zt + up]
P = seat.plug().rotate((180, 0, 0)); 
for i, y in enumerate((-17, 0, 17)): up = lay(f'p_plug{i + 1}', P, 12, y, (0, 0)); W[f'plug {i + 1}'] = [12, y, seat.PLUG]
for i in range(6): lay(f'p_disc{i + 1}', seat.disc(), -46 + 15 * i, -24 if i < 4 else 24, None) if i < 4 else lay(f'p_disc{i + 1}', seat.disc(), -46 + 15 * (i - 4), 24, None)
# fit block: her hole, his hole, head hole (all open to the top)
H = 11.; B = seat.cyl; parts = []; bx = 38
def hole(k): X, Y, zt, s = seat.SEATS[k]; z = seat.FOOT[k][0]; return seat.neck_shape(k, .15, 5).translate((-X, -Y, H - 1.2 - z))
pk = seat.pocket(0, 0, 0, 0).rotate((180, 0, 0)).translate((0, 0, seat.FREE + H - .6))       # plug face 0.6 mm below the top
blk = mf.Manifold.batch_hull([B(18.4, H).translate((0, -19, 0)), B(18.4, H).translate((0, 19, 0))])
blk = blk - hole('w').translate((0, -19, 0)) - hole('m') - pk.translate((0, 19, 0)); [parts.append(0)]
for i, y in enumerate((-19, 0, 19)):
    for j in range(i + 1): blk -= B(1.3, 1).translate((8.1, y - 1.2 * i + 2.4 * j, H - .6))
pcs = sorted(blk.decompose(), key=lambda q: -q.volume()); print('block pieces', [round(q.volume(), 3) for q in pcs]); assert sum(q.volume() for q in pcs[1:]) < 2; blk = pcs[0]
lay('p_block', blk, bx, 0); json.dump(W, open(D + 'where.json', 'w'))

"""cut_man.py : his head off.  Neck and collar are widened together (9.6 -> 12.8 mm, paint stays), the neck goes up into the head.  heads/w/man.npz -> m_head.npz, m_body.npz"""
import sys; sys.path[:0] = ['scripts', 'scripts/auto', 'projects/couple_remote_bag/heads']
import numpy as np, npz_store
from paint_bool import Paint, biggest
import seat
D = 'projects/couple_remote_bag/heads/w/'; z = np.load(D + 'man.npz'); v, f, l = z['v'].copy(), z['f'], z['l']; CX, CY, ZT, SINK = seat.SEATS['m']; C0 = (26.45, 4.6)
P = Paint(); m = P.add(v, f, l); q = (m - P.solid(seat.pocket(CX, CY, 91.0, ZT), 1)).decompose(); print('   pieces', [(round(p.volume()), round(p.bounding_box()[2])) for p in q]); head = [p for p in q if p.volume() > 5000 and p.bounding_box()[2] > 85][0] + P.solid(seat.collar(CX, CY, ZT, SINK), 1)
w = v.copy(); d = w[:, :2] - C0; r = np.linalg.norm(d, axis=1); k = np.clip((13.5 - r) / (13.5 - 6.0), 0, 1)**1.2 * np.clip((w[:, 2] - 81) / 5, 0, 1) * (w[:, 2] < 93.4); w[:, :2] += d / np.maximum(r, .2)[:, None] * (1.7 * k * np.clip(r / 3, 0, 1))[:, None] + np.subtract((CX, CY), C0) * k[:, None]
b = P.add(w, f, l); q = (b - P.solid(seat.cyl(17.6, 60, 90.9).translate((CX, CY, 0)), 0)).decompose(); body = min((p for p in q if p.volume() > 5000), key=lambda p: p.bounding_box()[2]); body = body - P.solid(seat.neck_shape('m', .15, 12), 2)
def save(name, m, fix):
    v, f, l, new = P.out(m); l = fix(v[f].mean(1), l, new); np.savez(D + name, v=v, f=f, l=l, new=new); print(name, len(f), 'faces', round(m.volume() / 1000, 2), 'cm3', [round(x, 1) for x in m.bounding_box()], 'pieces', len(m.decompose()))
def fh(c, l, new): l = l.copy(); l[new] = 1; return l
save('m_body.npz', body, lambda c, l, n: l); save('m_neck.npz', P.solid(seat.neck_part('m'), 0), lambda c, l, n: l); save('m_head.npz', head, fh); print('air between head and body', round(head.min_gap(body, 6), 2), 'mm; neck', seat.NECK)

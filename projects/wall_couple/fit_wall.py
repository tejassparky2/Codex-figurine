"""fit_wall.py : the couple made ready for the wall: back cut flat (y BACK), 4 mm holes for a 3 mm cord through fist + forearm (cord.json) and the seat.  color_r1/work/final.npz -> work/wall.npz (v, f, l)"""
import json, numpy as np, manifold3d as m3, trimesh; from scipy.spatial import cKDTree
W = 'projects/wall_couple/color_r1/work/'; BACK, R = 31.5, 2.; C = json.load(open('projects/wall_couple/cord.json')); d = np.load(W + 'final.npz'); v, f, l = d['v'].astype(float), d['f'], d['l']
M = m3.Manifold(m3.Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32))); A = max(M.split_by_plane((0, -1, 0), -BACK)[0].decompose(), key=lambda p: p.volume()); print('cut off behind: %.0f cm3 of %.0f' % ((M.volume() - A.volume()) / 1000, M.volume() / 1000))
def rod(p, q, r):
    p, q = np.array(p, float), np.array(q, float); h = np.linalg.norm(q - p); z = (q - p) / h; x = np.cross(z, [0, 1, 0]); x /= np.linalg.norm(x); y = np.cross(z, x); return m3.Manifold.cylinder(h, r, r, 48).transform(np.c_[x, y, z, p])
H, way = m3.Manifold(), {}
for n, (w, a, b, x, y, mx, my) in C.items():
    at = lambda z: (x + mx * (z - 132), y + my * (z - 132), z); lo, hi = at(a - 3), at(b + 6); H += rod(lo, hi, R); s = (np.clip(lo[0], -69, 69), lo[1]); H += rod((*s, 44), (*s, 70), R); way[n] = dict(arm_low=at(a), arm_top=at(b), seat=[*map(float, s)], wall=w - R)
    print(n, 'hole: fist top (%.1f %.1f %.0f), under the arm (%.1f %.1f %.0f), seat (%.1f %.1f); plastic round the hole at least %.1f mm' % (*at(b), *at(a), *s, w - R))
B = A - H; k = B.decompose(); print('bodies', len(k), [round(p.volume(), 2) for p in k][:5]); B = max(k, key=lambda p: p.volume()); g = B.to_mesh(); V, F = np.asarray(g.vert_properties)[:, :3].astype(float), np.asarray(g.tri_verts); t = trimesh.Trimesh(V, F, process=False)
c = t.triangles_center; D, i = cKDTree(v[f].mean(1)).query(c, workers=-1); L = l[i].copy(); hole = np.zeros(len(F), bool)
for n, q in way.items():
    e = np.array(q['arm_top']) - q['arm_low']; e /= np.linalg.norm(e); r = np.linalg.norm(np.cross(c - q['arm_low'], e), axis=1); m = (r < R + .02) & (c[:, 2] > 100); L[m] = 0; r2 = np.hypot(c[:, 0] - q['seat'][0], c[:, 1] - q['seat'][1]); s = (r2 < R + .02) & (c[:, 2] < 72); L[s] = 6; hole |= m | s
cap = c[:, 1] > BACK - .002; print('closed', t.is_watertight, 'bodies', t.body_count, 'faces', len(F), 'size', (V.max(0) - V.min(0)).round(1), 'flat back cm2 %.1f' % (t.area_faces[cap].sum() / 100), {n: round(t.area_faces[cap & (L == j)].sum() / 100, 1) for j, n in enumerate('skin black white navy blue brown gold'.split())}, 'centre of mass', t.center_mass.round(1))
np.savez(W + 'wall.npz', v=V, f=F, l=L); json.dump(dict(way=way, back=BACK, com=t.center_mass.tolist(), volume=t.volume), open('projects/wall_couple/way.json', 'w'))
# the cord itself (3 mm): does it touch anything on its free way between arm and seat?
for n, q in way.items():
    p = np.array(q['arm_low']) - [0, 0, 1.]; s = np.array([*q['seat'], 66.5]); print(n, 'free cord inside the figure mm3 %.2f' % (rod(s, p, 1.5) ^ B).volume(), 'with 1 mm air %.2f' % (rod(s + [0, 0, 1], p - [0, 0, 6], 2.5) ^ B).volume(), '| cord in the arm hole %.3f' % (rod(q['arm_low'], q['arm_top'], 1.5) ^ B).volume())

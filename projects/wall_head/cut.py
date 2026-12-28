"""cut.py : the owner's head for the Y on the wall: scale to the arm (95 mm: the arm's top edge is 85.4 mm + 2 x 5 mm rim) and cut the back flat (2026-12-28).
Depths from the wall: Y on 20 mm tubes, rim front 26.8, cream top 33.2 mm.  The inner side of the hanging fingers stands at 34.5 mm (1 mm foam tape + 0.3 mm air), so the cut plane = that side + 34.5 mm behind it.
No screw: the old electric box is straight above the arm, cables may run down behind the head -> foam tape on the flat back.  Out: intake/cut.npz (v, f, rgb) in mm, z 0 = lowest finger, y = the wall at +y."""
import numpy as np, manifold3d as m3, trimesh
from scipy.spatial import cKDTree
S, FING, DEEP = .95, -22.5, 34.5
d = np.load('projects/wall_head/intake/mesh.npz'); v, f, rgb = d['v'] * S, d['f'], d['rgb']; Y = FING * S + DEEP; print('rgb', rgb.shape, 'cut plane y', round(Y, 2))
fc = rgb if len(rgb) == len(f) else rgb[f].mean(1)
M = m3.Manifold(m3.Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32))); print(M.status(), 'volume', round(M.volume() / 1000, 1), 'cm3')
front = M.split_by_plane((0, -1, 0), -Y)[0]; parts = front.decompose(); print('bodies', [round(p.volume() / 1000, 2) for p in parts])
front = max(parts, key=lambda p: p.volume()); q = front.to_mesh(); V, F = np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts)
t = trimesh.Trimesh(V, F, process=False); c = t.triangles_center; cap = c[:, 1] > Y - .002; col = fc[cKDTree(v[f].mean(1)).query(c, workers=-1)[1]]; col[cap] = col[~cap][(col[~cap].sum(1)).argmin()]
print('watertight', t.is_watertight, 'faces', len(F), 'size', (V.max(0) - V.min(0)).round(1), 'volume', round(t.volume / 1000, 1), 'cm3', 'flat back cm2', round(t.area_faces[cap].sum() / 100, 1))
np.savez('projects/wall_head/intake/cut.npz', v=V, f=F, rgb=col)

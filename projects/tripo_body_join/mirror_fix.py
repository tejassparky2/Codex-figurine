"""Mirror the model so the bride stands where the client's art puts her.

The 150 mm body model is a reflection of the approved art: viewed from the side
where both faces show, the art has the bride on the left and the model has her
on the right. No rotation can fix that -- only a reflection. Negating x and
reversing the triangle winding is exact and lossless: vertex positions are
preserved to the sign, face-to-slot assignment is untouched, and normals stay
outward because the winding flip cancels the determinant -1.
"""
from pathlib import Path
import sys, numpy as np
sys.path.insert(0, 'scripts')
import mesh3mf, meshutil

src = Path('projects/tripo_body_join/output/couple_tripo_refmatched_150mm.3mf')
dst = Path('projects/tripo_body_join/output/couple_tripo_final_150mm.3mf')
t = mesh3mf.read_3mf(src)
v = np.asarray(t.mesh.vertices, float).copy()
f = np.asarray(t.mesh.triangles, int).copy()
ci = np.asarray(t.mesh.face_color_index, np.int32)
pal = [c[:7] for c in t.colorgroup]
print('in : %d verts %d faces  %s' % (len(v), len(f), meshutil.topology_report(v, f)))

v[:, 0] = -v[:, 0]                 # reflect
f = f[:, [0, 2, 1]]                # un-invert the normals
v[:, :2] -= (v[:, :2].min(0) + v[:, :2].max(0)) / 2
v[:, 2] -= v[:, 2].min()
rep = meshutil.topology_report(v, f)
print('out: %d verts %d faces  %s' % (len(v), len(f), rep))
assert rep['body_count'] == 1 and rep['open_edges'] == 0, 'mirror broke the mesh'

mesh3mf.write_colorgroup_3mf(dst, v, f, ci, pal,
                             name='Tripo heads joined, mirrored to match the art, 150mm')
mesh3mf.write_obj_mtl(dst.with_suffix('.obj'), v, f, ci, pal)
ar = meshutil.face_areas(v, f)
print('\n%s' % dst.name)
print('  W x D x H = %.2f x %.2f x %.2f mm' % tuple(np.ptp(v, axis=0)))
for i, h in enumerate(pal):
    print('  %s  %5.2f%% area' % (h, 100*ar[ci == i].sum()/ar.sum()))

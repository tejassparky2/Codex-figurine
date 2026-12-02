"""Create a new user-requested palette/scale variant without changing face labels."""
from pathlib import Path
import sys, json, hashlib
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
import mesh3mf

JOB = ROOT / 'projects' / 'traditional_couple_150mm'
OUT = JOB / 'models'
OUT.mkdir(parents=True, exist_ok=True)
src = ROOT / 'projects/wedding couple/models/wedding_couple_6col.3mf'
tm = mesh3mf.read_3mf(src)
m = tm.mesh
old = [h[:7].upper() for h in tm.colorgroup]
replacement = {'#E7D5B8': '#FFFFFF', '#6E1F18': '#C82020'}
pal = [replacement.get(h, h) for h in old]
v = np.array(m.vertices, dtype=float)
v *= 150 / np.ptp(v[:, 2])
v[:, :2] -= (v[:, :2].min(0) + v[:, :2].max(0)) / 2
v[:, 2] -= v[:, 2].min()
f = np.array(m.triangles)
idx = np.array(m.face_color_index)
center = v[f].mean(1)
texture = np.load(ROOT/'projects/wedding couple/work/mesh.npz')['vcol'][f].mean(1)
# Only the two isolated red islands on the groom's facial hair; turban and
# bride's lower lip are outside this small anatomical window.
beard = (idx == 0) & (center[:,0] > -6.1) & (center[:,0] < 2.5) & (center[:,1] > 1.5) & (center[:,1] < 9) & (center[:,2] > 120) & (center[:,2] < 131)
idx[beard] = 5
# Cream fabric was clustered with gold. Texture chroma separates it from the
# saturated cuff/trim; spatial scope excludes all other gold clothes/jewelry.
fabric = (idx == 2) & (center[:,0] > 0) & (center[:,0] < 28) & (center[:,2] > 93.5) & (center[:,2] < 110.5)
fabric &= (texture[:,2] / np.maximum(texture[:,0],1) > .47) & (texture[:,1] / np.maximum(texture[:,0],1) > .80)
fabric &= ~((center[:,2] > 107) & (center[:,0] < 14))
idx[fabric] = 3
dest = OUT / 'traditional_couple_150mm_6color.3mf'
mesh3mf.write_colorgroup_3mf(dest, v, f, idx, pal, name='Traditional couple 150mm')
mesh3mf.write_obj_mtl(OUT / 'traditional_couple_150mm_6color.obj', v, f, idx, pal)
check = mesh3mf.read_3mf(dest)
assert np.array_equal(check.mesh.triangles, f)
assert np.array_equal(check.mesh.face_color_index, idx)
assert abs(np.ptp(check.mesh.vertices[:, 2]) - 150) < .001

tri = v[f]
area = np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1)/2
lo, hi = tri[:, :, 2].min(1), tri[:, :, 2].max(1)
heights = np.arange(.1, 150, .2)
active = []
for z in heights:
    mask = (lo <= z) & (hi >= z)
    active.append([i for i in range(len(pal)) if np.count_nonzero(mask & (idx == i)) >= 3])
problem = [float(z) for z, slots in zip(heights, active) if len(slots) > 4]
report = {'height_mm': 150, 'dimensions_mm': np.ptp(v, axis=0).tolist(),
    'palette': pal, 'source_sha256': hashlib.sha256(src.read_bytes()).hexdigest(),
    'geometry_preserved_except_uniform_scale': True,
    'local_color_corrections': {'beard_faces': int(beard.sum()), 'blouse_faces': int(fabric.sum())},
    'surface_layer_audit': {'step_mm': .2, 'method': 'At least 3 surface triangles intersect a sampled layer; conservative, not sliced toolpaths.',
    'layers_with_more_than_4_colors': len(problem),
    'first_conflict_z': min(problem) if problem else None,
    'last_conflict_z': max(problem) if problem else None,
    'maximum_concurrent_colors': max(map(len, active))},
    'colors': [{'slot': i+1, 'hex': h, 'surface_area_percent': float(100*area[idx==i].sum()/area.sum()),
        'z_min': float(lo[idx==i].min()), 'z_max': float(hi[idx==i].max())} for i,h in enumerate(pal)]}
(JOB / 'audit.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))

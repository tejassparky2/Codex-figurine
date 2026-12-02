#!/bin/bash
# bust 3 (garland exchange): weld, 120 mm, repair, orient, 7-spool colour, face passes from the approved art,
# export, verify, slicer render, Blender hero + turnaround in filament colours.
set -e
X=$1; ART=$2; D=print_$X; mkdir -p $D/output; cp ../couple_likeness/print_A/{prep_glb.py,repair.py,orient.py} $D/; cd $D
python -E prep_glb.py ../models/garland_bust3_${X}_h31.glb raw.npz | tail -1
python -E - <<'PY'
import numpy as np
d = dict(np.load('raw.npz')); v = d['v']; v = v*120.0/np.ptp(v[:,2])
v[:,0] -= v[:,0].mean(); v[:,1] -= v[:,1].mean(); v[:,2] -= v[:,2].min(); d['v'] = v
np.savez_compressed('bust_w.npz', **d); print('bbox mm', np.round(np.ptp(v, axis=0), 2))
PY
python -E repair.py | tail -1; python -E orient.py | tail -2
python -E - <<'PY'
import numpy as np, sys, manifold3d as mf
sys.path.insert(0, '../../../scripts'); import meshutil
d = np.load('bust_r.npz'); v, f = d['v'], d['f']
print(meshutil.topology_report(v, f))
m = mf.Manifold(mf.Mesh(vert_properties=v.astype(np.float32), tri_verts=f.astype(np.uint32)))
print('manifold', m.status(), 'volume %.0f mm3' % m.volume(), 'genus', m.genus())
PY
python -E ../filament_color.py
cp labels.npy labels_preface.npy
python -E ../../couple_standing_v2/face_features.py | tail -4
python -E ../../couple_standing_v2/face_from_art.py $ART
cp labels_art.npy labels.npy
python -E - <<PY
import numpy as np, json, sys
sys.path.insert(0, '../../../scripts'); import mesh3mf
d = np.load('bust_r.npz'); lab = np.load('labels.npy'); c = json.load(open('color.json')); pal = c['palette']
a = np.linalg.norm(np.cross(d['v'][d['f'][:,1]]-d['v'][d['f'][:,0]], d['v'][d['f'][:,2]]-d['v'][d['f'][:,0]]), axis=1)
c['area_percent'] = {pal[i]: round(float(100*a[lab==i].sum()/a.sum()), 2) for i in range(len(pal))}; json.dump(c, open('color.json','w'), indent=2); print(c['area_percent'])
mesh3mf.write_colorgroup_3mf('output/garland_bust3_${X}_120mm.3mf', d['v'], d['f'], lab, pal, name='garland_bust3_${X}')
mesh3mf.write_obj_mtl('output/garland_bust3_${X}_120mm.obj', d['v'], d['f'], lab, pal, name='garland_bust3_${X}')
np.savez_compressed('render_mesh.npz', v=d['v'], f=d['f'])
PY
python -E ../../../scripts/verify_3mf.py --expect-height 120 output/garland_bust3_${X}_120mm.3mf
python -E ../../../scripts/render_3mf.py output/garland_bust3_${X}_120mm.3mf -o output/garland_bust3_${X}_120mm_views.png
cd ..
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; D=$(cygpath -m "$PWD")/print_$X
HERO_SAMPLES=192 "$B" -b -P ../barista/hero.py -- $D/render_mesh.npz $D/labels.npy $D/color.json $D/output/garland_bust3_${X}_hero.png 2>&1 | grep -iE "^wrote|error" | head -2
HERO_SAMPLES=128 "$B" -b -P ../barista/sheet.py -- $D/render_mesh.npz $D/labels.npy $D/color.json $D/output/turnaround 2>&1 | grep -ciE "^wrote"

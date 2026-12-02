#!/bin/bash
# Pixar couple: weld, 150 mm, repair, orient, shelf-filament colour from Tripo's texture, export, verify, render.
# Usage (from projects/):  bash pixar_print.sh <job_dir> <glb relative to job_dir> <name>
# Print dir is <job_dir>/print_pixar so the copied scripts' ../../../scripts paths resolve.
set -e
J=$1; G=$2; N=$3; D=$J/print_pixar; mkdir -p $D/output
cp couple_likeness/print_A/{prep_glb.py,repair.py,orient.py} $D/; cd $D
python -E prep_glb.py ../$G raw.npz | tail -2
python -E - <<'PY'
import numpy as np
d = dict(np.load('raw.npz')); v = d['v']; v = v*150.0/np.ptp(v[:,2])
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
python -E ../../pixar_filament_color.py | tail -5
rm -f labels_preface.npy
python -E ../../pixar_face_pass.py | tail -6
# drop palette slots the art does not use (green) so the file carries only real filaments
python -E - <<PY
import numpy as np, json, sys
sys.path.insert(0, '../../../scripts'); import mesh3mf, meshutil
d = np.load('bust_r.npz'); v, f = d['v'], d['f']; lab = np.load('labels.npy'); c = json.load(open('color.json'))
pal, names = c['palette'], c['names']; area = meshutil.face_areas(v, f)
pct = np.array([area[lab == i].sum() for i in range(len(pal))]) / area.sum() * 100
keep = [i for i in range(len(pal)) if pct[i] >= 0.05]
for i in range(len(pal)):
    if i not in keep and (lab == i).any():
        print('slot %s %.3f%% -> merged into neighbours' % (names[i], pct[i]))
        lab[lab == i] = keep[0]       # tiny strays only; reported above
remap = {k: j for j, k in enumerate(keep)}; lab = np.array([remap[x] for x in lab], np.int32)
pal = [pal[k] for k in keep]; names = [names[k] for k in keep]
np.save('labels_final.npy', lab); np.save('labels.npy', lab)
c = {'palette': pal, 'names': names, 'area_percent': {pal[i]: round(float(100*area[lab==i].sum()/area.sum()), 2) for i in range(len(pal))}}
json.dump(c, open('color.json', 'w'), indent=2); print(c['area_percent'])
mesh3mf.write_colorgroup_3mf('output/${N}_150mm.3mf', v, f, lab, pal, name='${N}')
mesh3mf.write_obj_mtl('output/${N}_150mm.obj', v, f, lab, pal, name='${N}')
np.savez_compressed('render_mesh.npz', v=v, f=f)
PY
python -E ../../../scripts/verify_3mf.py --expect-height 150 output/${N}_150mm.3mf
python -E ../../../scripts/render_3mf.py output/${N}_150mm.3mf -o output/${N}_150mm_views.png
cd ../..
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; P=$(cygpath -m "$PWD")/$D
HERO_SAMPLES=192 "$B" -b -P barista/hero.py -- $P/render_mesh.npz $P/labels.npy $P/color.json $P/output/${N}_hero.png 2>&1 | grep -iE "^wrote|error" | head -2
HERO_SAMPLES=128 "$B" -b -P barista/sheet.py -- $P/render_mesh.npz $P/labels.npy $P/color.json $P/output/turnaround 2>&1 | grep -ciE "^wrote"

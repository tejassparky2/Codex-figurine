"""The two 5-filament variants that fit four toolheads. Only skin changes."""
from pathlib import Path
import sys, numpy as np
sys.path.insert(0, 'scripts')
import mesh3mf, meshutil
SRC = Path('projects/tripo_body_join/output/couple_tripo_heads_joined_150mm.3mf')
t = mesh3mf.read_3mf(SRC)
v, f, ci = t.mesh.vertices, t.mesh.triangles, t.mesh.face_color_index
pal = [c[:7] for c in t.colorgroup]
SKIN = 4
for tag, into in (('gold', 2), ('white', 3)):
    lab = ci.copy(); lab[lab == SKIN] = into
    keep = [k for k in range(len(pal)) if k != SKIN]
    remap = {k: i for i, k in enumerate(keep)}
    newlab = np.array([remap[x] for x in lab], np.int32)
    newpal = [pal[k] for k in keep]
    out = SRC.parent/('couple_tripo_5col_skin_as_%s.3mf' % tag)
    mesh3mf.write_colorgroup_3mf(out, v, f, newlab, newpal,
        name='Tripo heads joined, 5 filaments, skin printed as %s' % tag)
    mesh3mf.write_obj_mtl(out.with_suffix('.obj'), v, f, newlab, newpal)
    a = meshutil.face_areas(v, f)
    print('%s: %s' % (out.name, ' '.join('%s %.1f%%' % (newpal[i], 100*a[newlab==i].sum()/a.sum())
                                          for i in range(len(newpal)))))

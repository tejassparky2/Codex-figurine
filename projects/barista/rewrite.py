"""Re-emit both 3MFs from the saved labels with the current palette.

Changing a printing hex does not change which face is in which slot, so there
is no reason to pay for the graph cut again.
"""
from pathlib import Path
import sys, json, importlib.util
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf, meshutil

def palette_of(mod):
    src = (JOB/mod).read_text()
    ns = {}
    for line in src.splitlines():
        if line.startswith('PAL   =') or line.startswith('NAMES ='): exec(line, ns)
    return ns['PAL'], ns['NAMES']

d = np.load(JOB/'mesh_tripo_fixed.npz'); v, f = d['v'], d['f']
area = meshutil.face_areas(v, f)
for labfile, mod, out, cfgf in (('labels.npy','color.py','barista_150mm','color.json'),
                                ('labels_u1.npy','u1.py','barista_150mm_u1','u1.json')):
    lab = np.load(JOB/labfile).astype(np.int32)
    PAL, NAMES = palette_of(mod)
    mesh3mf.write_colorgroup_3mf(JOB/(out+'.3mf'), v, f, lab, PAL,
                                 name='Barista, %d filaments, 150mm' % len(PAL))
    mesh3mf.write_obj_mtl(JOB/(out+'.obj'), v, f, lab, PAL)
    cfg = json.loads((JOB/cfgf).read_text())
    cfg['palette'] = PAL; cfg['names'] = NAMES
    cfg['area_percent'] = {PAL[i]: round(100*area[lab==i].sum()/area.sum(), 2) for i in range(len(PAL))}
    (JOB/cfgf).write_text(json.dumps(cfg, indent=2))
    print('%s  %s' % (out, ' '.join('%s %s %.1f%%' % (NAMES[i], PAL[i],
          100*area[lab==i].sum()/area.sum()) for i in range(len(PAL)))), flush=True)
json.dump({'palette': json.loads((JOB/'u1.json').read_text())['palette']}, open(JOB/'u1pal.json','w'))

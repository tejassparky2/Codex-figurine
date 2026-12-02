"""Clay + textured face render of a groom candidate, for the closed-eye check.
eyecheck.py <name>  (reads join/<name>.npz)"""
import sys, subprocess
import numpy as np
from pathlib import Path
J = Path(__file__).resolve().parent; name = sys.argv[1]
d = dict(np.load(J/(name+'.npz'))); v = d['v']; v = v*(150/np.ptp(v[:,2])); v[:,:2] -= (v[:,:2].min(0)+v[:,:2].max(0))/2; v[:,2] -= v[:,2].min(); d['v'] = v
np.savez_compressed(J/(name+'_mm.npz'), **d); d['c'] = np.full_like(d['c'], 205.0); np.savez_compressed(J/(name+'_clay.npz'), **d)
B = r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'; R = str(J.parents[2]/'barista'/'render_vc.py')
for tag in ('mm', 'clay'):
    subprocess.run([B, '-b', '-P', R, '--', str(J/('%s_%s.npz' % (name, tag))), str(J/('eye_%s_%s.png' % (name, tag))), 'head', '0'], capture_output=True)
from PIL import Image
a = Image.open(J/('eye_%s_mm.png' % name)).convert('RGB').crop((250,300,750,650)); b = Image.open(J/('eye_%s_clay.png' % name)).convert('RGB').crop((250,300,750,650))
o = Image.new('RGB', (1000, 350), (255,255,255)); o.paste(a, (0,0)); o.paste(b, (500,0)); o.save(J/('eye_%s.png' % name)); print('wrote eye_%s.png' % name)

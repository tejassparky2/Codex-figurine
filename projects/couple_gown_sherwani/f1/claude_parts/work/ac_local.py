"""autocheck on a ball crop of a part (relative before/after comparisons, ~1 min):
   ac_local.py part.npz X,Y,Z R tag  -> prints findings by kind, leaks >= 0.5 (island/strand/contact)"""
import sys, json, subprocess, numpy as np
from pathlib import Path
H = Path(__file__).resolve().parent.parent; ROOT = H.parents[3]; J = H.parents[1]
sys.path.insert(0, str(H)); import crop, speed
z = np.load(sys.argv[1]); c = np.array([float(x) for x in sys.argv[2].split(',')]); R = float(sys.argv[3]); tag = sys.argv[4]
V, F, fid, vid = speed.crop(z['v'], z['f'], c, R)
od = H / 'work' / 'acl'; od.mkdir(exist_ok=True)
p = od / f'{tag}.npz'; np.savez(p, v=V, f=F, l=z['l'][fid]); pp = od / f'{tag}_prot.npy'; np.save(pp, np.asarray(z['protect'], bool)[fid])
rep = od / f'{tag}.json'; rep.unlink(missing_ok=True)
subprocess.run([sys.executable, str(ROOT / 'scripts' / 'autocheck.py'), str(p), '--palette', str(J / 'color' / 'palette.json'),
                '--report', str(rep), '--kinds', 'island,strand,jaggy,contact', '--protect', str(pp)], cwd=str(ROOT), capture_output=True)
f = json.loads(rep.read_text())['rounds'][0]
f = [x for x in f if np.linalg.norm(np.array(x['at']) - c) < R - 1.0]
from collections import Counter
big = [x for x in f if x['kind'] in ('island', 'strand', 'contact') and x['area_mm2'] >= 0.5]
print(tag, len(f), dict(Counter(x['kind'] for x in f)), 'area', round(sum(x['area_mm2'] for x in f), 2), 'leaks>=0.5', [(x['kind'], [round(v, 2) for v in x['at']], round(x['area_mm2'], 2)) for x in big])

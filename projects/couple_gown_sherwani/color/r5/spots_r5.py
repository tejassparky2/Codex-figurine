"""r4/spots.py, but findings inside declared.json regions are skipped (r4h cut a skin dot into the groom's brow by
'fixing' a false-positive brow-tip island). usage: spots_r5.py parts_in parts_out check_dir [R=0.6] [MIN=0.5]"""
import json, sys, numpy as np
from pathlib import Path
pin, pout, chk = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
R = float(sys.argv[4]) if len(sys.argv) > 4 else 0.6; MIN = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
DEC = json.load(open(Path(__file__).resolve().parents[2] / 'declared.json'))['designed']
pout.mkdir(exist_ok=True)
for n in ('groom', 'bride'):
    z = dict(np.load(pin / ('%s.npz' % n))); L = z['l'].astype(np.int64).copy(); c = z['v'][z['f']].mean(1)
    prot = np.asarray(z['protect'], bool) if 'protect' in z else np.zeros(len(L), bool)
    f = json.load(open(chk / ('%s_autocheck.json' % n)))['rounds'][0]
    sp = [x for x in f if x['kind'] in ('island', 'strand', 'contact') and x['area_mm2'] >= MIN and not (x['from'] == 3 and x['to'] == 4)]
    tot = 0
    for x in sp:
        dec = [d['id'] for d in DEC if d['id'].startswith(n + '.') and np.linalg.norm(np.array(d['at']) - x['at']) <= d['radius']]
        if dec:
            print('%s %s at %s: declared %s, left as it is' % (n, x['kind'], [round(v, 1) for v in x['at']], dec)); continue
        sel = (np.linalg.norm(c - np.asarray(x['at']), axis=1) < R) & (L == x['from']) & ~prot
        L[sel] = x['to']; tot += sel.sum()
        print('%s %s %d->%d at %s: %d faces' % (n, x['kind'], x['from'], x['to'], [round(v, 1) for v in x['at']], sel.sum()))
    z['l'] = L.astype(z['l'].dtype); np.savez(pout / ('%s.npz' % n), **z)
    print('%s: %d faces changed' % (n, tot))

"""Couple r4: fix autocheck findings in place on the PART npz (colour_cleanup.py 'spots' rule: faces of `from` within
r mm of `at` take `to`). Every finding of the check report >= MIN mm2 except gold->purple (button false positives,
cleanup.json _removed). Rendered first: r4e spots = cheek spike from the sideburn, beard-edge slivers, brow-ridge
sliver, jaw line at the back, outer eye corners wrapping round the head side, gold sliver on the bride's earlobe.
usage: spots.py parts_in parts_out check_dir [R=0.6] [MIN=0.5]"""
import json, sys, numpy as np
from pathlib import Path
pin, pout, chk = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
R = float(sys.argv[4]) if len(sys.argv) > 4 else 0.6; MIN = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
pout.mkdir(exist_ok=True)
for n in ('groom', 'bride'):
    z = dict(np.load(pin / ('%s.npz' % n))); L = z['l'].astype(np.int64).copy()
    c = z['v'][z['f']].mean(1)
    prot = np.asarray(z['protect'], bool) if 'protect' in z else np.zeros(len(L), bool)   # designed eyes/teeth: never
    # (r4f: a catchlight flagged as a 'white island in black' got a black centre = a white ring; colour_cleanup skips prot)
    f = json.load(open(chk / ('%s_autocheck.json' % n)))['rounds'][0]
    sp = [x for x in f if x['kind'] in ('island', 'strand', 'contact') and x['area_mm2'] >= MIN
          and not (x['from'] == 3 and x['to'] == 4)]
    tot = 0
    for x in sp:
        sel = (np.linalg.norm(c - np.asarray(x['at']), axis=1) < R) & (L == x['from']) & ~prot
        L[sel] = x['to']; tot += sel.sum()
        print('%s %s %d->%d at %s: %d faces' % (n, x['kind'], x['from'], x['to'], [round(v, 1) for v in x['at']], sel.sum()))
    z['l'] = L.astype(z['l'].dtype); np.savez(pout / ('%s.npz' % n), **z)
    print('%s: %d spots, %d faces changed' % (n, len(sp), tot))

"""Pause plan on a labelled npz (v, f, l) BEFORE export: tilt about X (deg), colour Z ranges, swap-minimising head plan
(scripts/pause_plan.assign_heads_min_pauses) and printer stops (count_stops).  Also a 5-colour variant where the cream
garments are a separate spool (Ivory) from the eye whites, to show what Ivory would cost.
usage: plan_tilt.py IN.npz OUT.json [--white-split GARMENT_ZMAX]"""
import sys, json, numpy as np
sys.path.insert(0, r'C:\Users\tejas\Documents\figurines\scripts')
import pause_plan as pp
z = np.load(sys.argv[1]); V, F, L = z['v'], z['f'], z['l'].astype(int)
NAMES = {0: 'skin Apricot', 1: 'Black', 2: 'Pure White', 3: 'Dark Brown', 4: 'Ivory (cream garments)'}
out = {}
for variant in ('4 colours (cream = Pure White)', '5 colours (cream = Ivory)'):
    S = L.copy()
    if variant.startswith('5'):
        S[(S == 2) & (V[F].mean(1)[:, 2] < 84)] = 4
    for deg in (-45.0, 0.0):
        Vt = pp.tilt(V, deg)
        rng, lo, hi = pp.slot_ranges(Vt, F, S)
        ranges = rng
        plan = pp.assign_heads_min_pauses(ranges, 4, 0.3)
        if plan is None:
            out['%s @ %g' % (variant, deg)] = {'plan': None}; continue
        n, stops = pp.count_stops(plan)
        heads = [[(NAMES[s[2]], round(s[0], 2), round(s[1], 2)) for s in segs] for segs in plan]
        out['%s @ %g' % (variant, deg)] = {'stops': n, 'stop_windows': [(round(a, 2), round(b, 2)) for a, b, _ in stops],
                                            'heads': heads, 'ranges': {NAMES[k]: r['core_z'] for k, r in rng.items()}}
        print('%-32s tilt %5.1f: stops %d %s' % (variant, deg, n, [(round(a, 2), round(b, 2)) for a, b, _ in stops]))
        for h in heads: print('    head', h)
json.dump(out, open(sys.argv[2], 'w'), indent=1)

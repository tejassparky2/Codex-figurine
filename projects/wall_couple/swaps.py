"""swaps.py T1 T2 .. : stops and swaps for the couple at each lean (minus = face to the sky), 4 heads"""
import sys; sys.path.insert(0, 'scripts'); import numpy as np, pause_plan as pp
z = np.load('projects/wall_couple/color_r1/work/wall.npz'); F = z['f'].astype(np.int64); L = z['l'].astype(np.int64) + 1; V0 = z['v'].astype(float); N = ' skin black white navy blue brown gold'.split(' ')
for t in map(float, sys.argv[1:]):
    V = pp.tilt(V0, t); r, *_ = pp.slot_ranges(V, F, L); pl = pp.assign_heads_min_pauses(r, 4, .3, node_cap=20000); print(t, 'height %.0f' % np.ptp(V[:, 2]), 'NO PLAN' if pl is None else ('stops', pp.count_stops(pl)[0], 'swaps', pp.count_pauses(pl)), flush=True)
    if len(sys.argv) == 2: print({N[k]: [np.round(x, 1).tolist() for x in ([v] if np.ndim(v[0]) == 0 else v)] for k, v in r.items()}); print(pl)

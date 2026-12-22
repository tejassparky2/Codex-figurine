"""one pause plan in detail (heads, swaps, stop windows) at a turn x tilt (p' = p @ Rz(turn), then pp.tilt)."""
import sys
sys.path.insert(0, "scripts")
import numpy as np
import pause_plan as pp

N = ["skin", "black", "white", "blue", "orange"]


def detail(V, F, L, turn, tilt, node_cap=20000):
    cz, sz = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    Vt = pp.tilt(V @ np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]]), tilt)
    r, _, _ = pp.slot_ranges(Vt, F, L)
    pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=node_cap)
    if pl is None:
        return None
    n, stops = pp.count_stops(pl)
    swaps = [(N[a[2]], N[b[2]], round(a[1], 2), round(b[0], 2)) for segs in pl for a, b in zip(segs[:-1], segs[1:])
             if a[2] != b[2]]
    heads = []
    for segs in pl:
        cols = []
        for lo, hi, k in segs:
            if not cols or cols[-1][0] != N[k]:
                cols.append([N[k], round(lo, 1), round(hi, 1)])
            else:
                cols[-1][2] = round(hi, 1)
        heads.append(cols)
    return {"turn": float(turn), "tilt": float(tilt), "stops": n, "windows": [(round(a, 2), round(b, 2)) for a, b, _ in stops],
            "swaps (from, to, last old z, first new z)": swaps, "heads": heads,
            "height_mm": round(float(Vt[:, 2].max() - Vt[:, 2].min()), 1)}

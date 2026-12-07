"""color_r1: one pause plan in detail (heads, swaps, stop windows) for a person at a turn x tilt, on labels.npz
(v, f, l, p).  usage: plan_detail.py labels.npz who(him|her) turn tilt"""
import sys
sys.path.insert(0, "scripts")
import numpy as np
import pause_plan as pp

N = ["skin", "black", "white", "gold", "green", "red"]


def detail(V, F, L, P, who, turn, tilt):
    m = P == who; Fp, Lp = F[m], L[m]
    cz, sz = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    Vt = pp.tilt(V @ np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]]), tilt)
    r, _, _ = pp.slot_ranges(Vt, Fp, Lp)
    pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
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
    return {"turn": turn, "tilt": tilt, "stops": n, "windows": [(round(a, 2), round(b, 2)) for a, b, _ in stops],
            "swaps (from, to, last old z, first new z)": swaps, "heads": heads,
            "height_mm": round(float(Vt[np.unique(Fp)][:, 2].max()), 1)}


if __name__ == "__main__":
    z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int); P = z["p"]
    who = {"him": 0, "her": 1}[sys.argv[2]]
    d = detail(V, F, L, P, who, float(sys.argv[3]), float(sys.argv[4]))
    import json
    print(json.dumps(d, indent=1))

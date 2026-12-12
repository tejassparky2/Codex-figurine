"""r1j phase 2: crop renders around listed spots: grey | before | after, flat filament colours (Apricot skin), at 3 views
facing the spot (yaw from the spot's outward direction, -30 / 0 / +30), W px over 2*half mm.
usage: k5_spots.py BEFORE_TAG AFTER_TAG spots.json OUT_PREFIX [half=2.5] [W=300]
spots.json: {"groom": [[x, y, z, "name"], ...], "bride": [...]} (working frame)"""
import sys, json, math
import numpy as np
from PIL import Image
import j_common as jc
from j_common import hc, rv, r1e

bt, at, sj, pref = sys.argv[1:5]
half = float(sys.argv[5]) if len(sys.argv) > 5 else 2.5
W = int(sys.argv[6]) if len(sys.argv) > 6 else 300
S = json.load(open(sj))
for who, lst in S.items():
    if not lst:
        continue
    z0 = hc.load(who, jc.WORK / f"{who}_{bt}.npz") if bt != "r1h" else jc.load_in(who)[0]
    z1 = hc.load(who, jc.WORK / f"{who}_{at}.npz")
    lk0, lk1 = hc.look(z0), hc.look(z1)
    V, F = z1["V"], z1["f"]
    N, A = jc.r6.normals(V, F)
    C = V[F].mean(1)
    rows = []
    for s in lst:
        p = np.array(s[:3], float); name = s[3] if len(s) > 3 else ""
        k = np.linalg.norm(C - p, axis=1) < 1.0
        n = (N[k] * A[k, None]).sum(0); n /= max(np.linalg.norm(n), 1e-9)
        # rv yaw 0 looks along +y (camera at -y): yaw of the outward normal
        y0 = math.degrees(math.atan2(n[0], -n[1])); e0 = math.degrees(math.asin(np.clip(n[2], -1, 1)))
        t = []
        for dy in (-30, 0, 30):
            y, e = round(y0 + dy), round(max(-60, min(60, e0)))
            t += [rv.label(lk1.shot(p, half, y, e, W, mode="grey")[0], f"{name} grey y{y} e{e}"),
                  rv.label(lk0.shot(p, half, y, e, W, mode="flat")[0], f"{bt}"),
                  rv.label(lk1.shot(p, half, y, e, W, mode="flat")[0], f"{at}")]
        rows.append(r1e.row(t))
    r1e.col(rows).save(jc.REN / f"{pref}_{who}.png")
    print("wrote", jc.REN / f"{pref}_{who}.png", flush=True)
    del lk0, lk1

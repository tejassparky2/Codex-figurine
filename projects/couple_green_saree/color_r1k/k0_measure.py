"""r1k step 0: triangle size in the face region (brows + eyes), masks, front label/grey maps in the face frame."""
import json
import numpy as np
from PIL import Image
import k_common as kc
from k_common import hc, ffcam, rv, r1e

out = {}
for who in ("groom", "bride"):
    z = kc.load_final(who)
    m = kc.masks(who, z)
    a, b, h = kc.fabh(who, z)
    E = kc.edge_len(z["V"], z["f"])
    reg = {"eyes": (np.abs(a) < 7.5) & (b > -2.5) & (b < 1.0) & (h > -3),
           "brows": (np.abs(a) < 8.0) & (b > 0.8) & (b < 4.0) & (h > -3)}
    o = {}
    for k, s in reg.items():
        e = E[s].ravel()
        o[k] = dict(faces=int(s.sum()), median_edge=float(np.median(e)), p90_edge=float(np.percentile(e, 90)),
                    max_edge=float(e.max()))
        for lab in (0, 1, 2):
            ss = s & (z["l"] == lab)
            if ss.any():
                o[k][f"median_edge_l{lab}"] = float(np.median(E[ss]))
    o["mask_faces"] = {k: int(v.sum()) for k, v in m.items()}
    out[who] = o
    print(who, json.dumps(o, indent=1), flush=True)
    lk = hc.look(z)
    of, eu, ev, en, _ = hc.frame(who)
    tiles = []
    for mode in ("grey", "flat"):
        c = ffcam.cam(of, eu, ev, en, (0.0, 0.8), 6.5, 1040, fov_deg=4.0)
        tiles.append(rv.label(ffcam.shot(lk, c, mode=mode), f"{who} {mode} 80px/mm"))
    r1e.row(tiles).save(kc.WORK / f"k0_{who}_front.png")
json.dump(out, open(kc.WORK / "k0_measure.json", "w"), indent=1)

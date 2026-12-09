"""classify view_sawtooth spots (check/saw_*.json) by what they sit on: brow (within 0.15 mm of a brow face), frame,
eye, other.  usage: i6b_classify.py [tag]  (tag = npz tag, default i5)"""
import json, sys, numpy as np
from scipy.spatial import cKDTree
import r1i_lib as RL
from r1i_lib import hc, r6
from h_common import r1d
tag = sys.argv[1] if len(sys.argv) > 1 else "i5"
seed = json.load(open(RL.WORK / "seed.json")); out = {}
for who in ("groom", "bride"):
    z = hc.load(who, RL.WORK / f"{who}_{tag}.npz"); fr = np.load(RL.WORK / f"{who}_{tag}_frame.npy"); ey = np.load(RL.WORK / f"{who}_{tag}_eye.npy")
    V, F, L = z["V"], z["f"].astype(np.int64), z["l"].astype(np.int64); cen = V[F].mean(1)
    ei, ej = RL.face_adj(F); Lc = np.where(fr, 9, L); _, cc = RL.label_cc(Lc, ei, ej)
    cids = RL.brow_component_ids(cen, Lc, cc, [np.array(seed[f"{who}_targets"][s]) for s in "RL"])
    brow = np.isin(cc, cids); T = {k: cKDTree(cen[m]) for k, m in (("brow", brow), ("frame", fr), ("eye", ey)) if m.any()}
    seen = {}
    for side in "RL":
        js = json.load(open(RL.I / "check" / f"saw_{who}_{side}.json"))
        spots = js.get("spots") or js.get("blobs") or js.get("findings") or []
        for s in spots:
            p = s.get("at") or s.get("p") or s.get("xyz")
            w = (np.asarray(p, float)[None] @ r1d.rot(r1d.TURN[who]).T + [0, 0, 1.0])[0]
            d = {k: float(t.query(w)[0]) for k, t in T.items()}
            k = min(d, key=d.get); k = k if d[k] < 0.15 else "other"
            key = tuple(np.round(w, 1))
            if key in seen: continue
            seen[key] = dict(on=k, mm2=s.get("area_mm2", s.get("mm2")), kind=s.get("kind", s.get("change")), at_working=np.round(w, 2).tolist(),
                             ab=[round(float(x), 2) for x in hc.abh(who, w[None])][:2], d=np.round([d[x] for x in d], 3).tolist())
    out[who] = list(seen.values())
    for v in out[who]: print(who, v)
json.dump(out, open(RL.I / "check" / f"saw_classified_{tag}.json", "w"), indent=1)

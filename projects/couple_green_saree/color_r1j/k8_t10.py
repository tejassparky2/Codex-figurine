"""r1j phase 2, T10: label changes of work/<who>_<NEW>.npz against work/<who>_<OLD>.npz (OLD = the phase-1 brows j),
per named fix region (specks patches, crease / smooth spots: within rad + 1 mm of the spot) and the rest ('unnamed':
must be 0 mm2).  NEW faces map to OLD faces through work/<who>_<NEW>_parent_prev.npy (k7) composed down to k4 (same
faces as OLD).  usage: k8_t10.py OLD NEW spots.json   -> check/t10_<NEW>.json"""
import sys, json
import numpy as np
import j_common as jc
from j_common import hc, r6

OLD, NEW, SJ = sys.argv[1:4]
S = json.load(open(SJ))
specks = json.load(open(jc.CHK / "specks_j2s.json"))
out = {}
for who in ("groom", "bride"):
    zo = hc.load(who, jc.WORK / f"{who}_{OLD}.npz"); zn = hc.load(who, jc.WORK / f"{who}_{NEW}.npz")
    pp = jc.WORK / f"{who}_{NEW}_parent_prev.npy"
    q = np.load(pp) if pp.exists() else np.arange(len(zn["f"]))
    Lo = zo["l"][q].astype(int); Ln = zn["l"].astype(int)
    V, F = zn["V"], zn["f"]; C = V[F].mean(1); A = r6.normals(V, F)[1]
    ch = Lo != Ln
    named = np.zeros(len(F), bool); reg = {}
    for p_ in specks[who]["patches"]:
        k = ch & (np.linalg.norm(C - np.array(p_["at"]), axis=1) < 1.0); named |= k
        reg[f"speck {p_['frm']}>{p_['to']} {p_['mm2']}"] = round(float(A[k].sum()), 4)
    for sp in S.get(who, []):
        k = ch & (np.linalg.norm(C - np.array(sp["at"]), axis=1) < float(sp.get("rad", 1.5)) + float(sp.get("band", 0.6)) + 0.6); named |= k
        reg[sp["name"]] = round(float(A[k].sum()), 4)
    out[who] = dict(changed_total_mm2=round(float(A[ch].sum()), 4), unnamed_mm2=round(float(A[ch & ~named].sum()), 4),
                    per_region_mm2=reg, edges=list(map(int, r6.edge_stats(F))),
                    unnamed_at=np.round(C[ch & ~named][:20], 2).tolist())
    print(who, json.dumps(out[who]))
json.dump(out, open(jc.CHK / f"t10_{NEW}.json", "w"), indent=1)

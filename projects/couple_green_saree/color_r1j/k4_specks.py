"""r1j phase 2: speck cleanup with protect masks = scripts/colour_cleanup.py despeck() (the shared step, job settings
from color_r1/work/cleanup.json: patches < 0.5 mm2, < 1.0 mm2 inside the face boxes) with PER-FACE protect masks
instead of boxes: eye designs + glasses frame (carried masks), brows (black in the face-frame brow boxes), bindi /
sindoor (red), nath, earrings, necklaces, mala, bangles (gold above the waist band, both people), so a designed
detail is never 'despecked'.  Every changed patch is listed (from -> to, mm2, where) for review.
usage: k4_specks.py IN_TAG OUT_TAG   (writes work/<who>_<OUT>.npz + masks + parent, check/specks_<OUT>.json)"""
import sys, json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import j_common as jc
from j_common import hc, r6
sys.path.insert(0, str(hc.ROOT / "scripts"))
import meshops, colour_cleanup as CC

IN, OUT = sys.argv[1], sys.argv[2]
cfg = json.load(open(hc.JOBD / "color_r1/work/cleanup.json"))
sp = cfg["specks"]
NAMES = ["skin", "black", "white", "gold", "green", "red"]
JEWEL_Z = {"groom": 118.0, "bride": 100.0}      # gold above this (working frame z) = jewellery / mala / bangles


def protect(who, z, m):
    V, F, L = z["V"], z["f"], z["l"]
    C = V[F].mean(1); a, b, h = hc.abh(who, C)
    brow = (L == 1) & (np.abs(a) < 9.0) & (b > 0.6) & (b < 5.0) & (h > -4.0) & ~m["frame"]
    red_face = (L == 5) & (np.abs(a) < 14) & (b > -14) & (b < 14)
    nath = (L == 3) & (np.abs(a) < 8) & (b > -10) & (b < 0) & (h > -8)
    jewel = (L == 3) & (C[:, 2] > JEWEL_Z[who])
    # face designs grown 0.4 mm (r6.design_fixed): the first run turned skin specks at the eye corner (white) and at the
    # nath (gold) and by the frame (black) -- tiny, but T10: eyes / frame / nath stay exactly as they are
    face = r6.design_fixed(V, F, m["eye"] | m["frame"] | brow | red_face | nath, 0.4, C)
    return face | jewel, dict(brow=brow, red_face=red_face, nath=nath, jewel=jewel, face_grown=face)


rep = {}
for who in ("groom", "bride"):
    z, m = jc.load_j(who, IN)
    par_in = np.load(jc.WORK / f"{who}_{IN}_parent.npy")
    V, F, L = z["V"], z["f"].astype(np.int64), z["l"].astype(np.int64)
    prot, parts = protect(who, z, m)
    nrm, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    EL, _ = CC.crease_weights(V, F, nrm, c, fa, fb, ev)
    face_sel = np.zeros(len(F), bool)
    for bx in sp.get("face_boxes", []):
        face_sel |= CC.in_box(c, bx)
    P = np.zeros(len(F), np.int64)
    L2 = CC.despeck(L.copy(), P, area, fa, fb, EL, sp.get("mm2", 0.5), face_sel, sp.get("face_mm2", 1.0), prot, 6, print)
    ch = L2 != L
    # changed patches
    k = np.flatnonzero(ch); patches = []
    if len(k):
        same = ch[fa] & ch[fb]
        nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))), directed=False)
        for ci in np.unique(comp[k]):
            s = k[comp[k] == ci]
            aa, bb, hh = hc.abh(who, c[s].mean(0)[None])
            patches.append(dict(frm=NAMES[int(np.bincount(L[s]).argmax())], to=NAMES[int(np.bincount(L2[s]).argmax())],
                                mm2=round(float(area[s].sum()), 4), at=np.round(c[s].mean(0), 2).tolist(),
                                face_ab=[round(float(aa[0]), 1), round(float(bb[0]), 1)], faces=int(len(s))))
    patches.sort(key=lambda p: -p["mm2"])
    rep[who] = dict(changed_mm2=round(float(area[ch].sum()), 4), patches=patches,
                    protect_mm2={k_: round(float(area[v].sum()), 2) for k_, v in dict(parts, eye=m["eye"], frame=m["frame"]).items()})
    print(who, rep[who]["changed_mm2"], "mm2 in", len(patches), "patches", flush=True)
    for p_ in patches[:25]:
        print("   ", json.dumps(p_))
    z = dict(z); z["l"] = L2.astype(z["l"].dtype)
    jc.save_j(who, OUT, z, m, extra={"parent": par_in, "protect": prot})
json.dump(rep, open(jc.CHK / f"specks_{OUT}.json", "w"), indent=1)

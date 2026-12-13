"""T10 + geometry: li -> m per region (label change mm2 via nearest li face of each m face), open / non-manifold edges,
bodies, faces; writes work/<who>_n_wf.npz (working frame, for view_sawtooth).  -> check/t10_<who>.json"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import m_common as mc
import m_cut as mk
from m_common import hc
NAMES = ["skin", "black", "white", "gold", "green", "red"]
for who in ("groom", "bride"):
    z0, m0 = mc.load_li(who); z1, m1 = mc.load_m(who, "n")
    np.savez(mc.WORK / f"{who}_n_wf.npz", v=z1["V"].astype(np.float32), f=z1["f"], l=z1["l"])
    C0 = z0["V"][z0["f"]].mean(1); C1 = z1["V"][z1["f"]].mean(1)
    _, j = cKDTree(C0).query(C1); old = z0["l"][j]; new = z1["l"]
    _, ar = mc.r6.normals(z1["V"], z1["f"])
    ch = old != new
    a, b, h = hc.abh(who, C1)
    head = (np.abs(a) < 16) & (b > -12) & (h > -16)
    reg = {}
    if who == "groom":
        reg["glasses_frame"] = m1["frame"]
        reg["eyes_design"] = m1["eye"]
        reg["hands_skin"] = (old == mc.SKIN) & ~head
        reg["face_skin_below_brows"] = head & (b < 0.5) & (old == mc.SKIN) & ~m1["frame"]
    else:
        reg["eyes_design"] = m1["eye"]
        reg["bindi_sindoor_red_face"] = head & (old == mc.RED)
        reg["nath_earrings_gold_head"] = head & (old == mc.GOLD)
        reg["hands_skin"] = (old == mc.SKIN) & ~head & (C1[:, 2] > 90)
        reg["necklace_gold"] = (old == mc.GOLD) & ~head & (C1[:, 2] > 135)
    out = {k: dict(changed_mm2=round(float(ar[ch & v].sum()), 4), region_mm2=round(float(ar[v].sum()), 2)) for k, v in reg.items()}
    trans = {}
    for o_ in range(6):
        for n_ in range(6):
            s = ch & (old == o_) & (new == n_)
            if s.any():
                trans[f"{NAMES[o_]}->{NAMES[n_]}"] = round(float(ar[s].sum()), 3)
    F = z1["f"]; op, nm = mk.topo_check(F)
    nv = int(F.max()) + 1
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    g = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv))
    nb, lab = connected_components(g, directed=False); used = np.unique(F); nb = len(np.unique(lab[used]))
    F0 = z0["f"]; nv0 = int(F0.max()) + 1; e0 = np.concatenate([F0[:, [0, 1]], F0[:, [1, 2]], F0[:, [2, 0]]])
    nb0, lab0 = connected_components(coo_matrix((np.ones(len(e0)), (e0[:, 0], e0[:, 1])), shape=(nv0, nv0)), directed=False); nb0 = len(np.unique(lab0[np.unique(F0)]))
    vid = bool(np.allclose(z0["v"], z1["v"][:len(z0["v"])], atol=1e-6))
    res = dict(faces=[len(z0["f"]), len(F)], open=op, nonmanifold=nm, bodies=[nb0, nb], old_vertices_kept=vid,
               cap_faces=[int(np.asarray(z0["cap"]).sum()), int(np.asarray(z1["cap"]).sum())],
               changed_total_mm2=round(float(ar[ch].sum()), 3), transitions_mm2=trans, regions=out)
    json.dump(res, open(mc.CHK / f"t10_{who}.json", "w"), indent=1)
    print(who, json.dumps(res))

"""r1i final checks: per person final npz vs the input (r1e / r1g): label change mm2 inside / outside the brow boxes and
on the eye / frame masks (through the parent map), open / non-manifold edges, bodies, degenerate faces (area < 1e-6
mm2 or an edge < 2.5e-4 mm, the conforming_cut EPS_EDGE) in the brow boxes before / after.  -> check/final_checks.json"""
import json, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import r1i_lib as RL
from r1i_lib import hc, r6
FIN = {"groom": "i6", "bride": "i5"}
out = {}
for who, tag in FIN.items():
    z0 = hc.load(who); z = hc.load(who, RL.WORK / f"{who}_{tag}.npz")
    V, F, L = z["V"], z["f"].astype(np.int64), z["l"].astype(np.int64)
    par = np.load(RL.WORK / f"{who}_{tag}_parent.npy") if (RL.WORK / f"{who}_{tag}_parent.npy").exists() else np.arange(len(F))
    eye = np.load(RL.WORK / f"{who}_{tag}_eye.npy"); fr = np.load(RL.WORK / f"{who}_{tag}_frame.npy")
    L0 = z0["l"].astype(np.int64); _, A = r6.normals(V, F)
    a, b, h = hc.abh(who, V[F].mean(1)); box = (np.abs(a) < 7.6) & (b > 0.3) & (b < 4.2) & (h > -4.0)
    ch = L != L0[par]
    ei, ej = RL.face_adj(F)
    nb = connected_components(coo_matrix((np.ones(len(ei)), (ei, ej)), shape=(len(F), len(F))), directed=False)[0]
    def degen(VV, FF, bx):
        _, AA = r6.normals(VV, FF)
        E = np.stack([np.linalg.norm(VV[FF[:, i]] - VV[FF[:, (i + 1) % 3]], axis=1) for i in range(3)], 1).min(1)
        return int(((AA < 1e-6) | (E < 2.5e-4))[bx].sum())
    a0, b0, h0 = hc.abh(who, z0["V"][z0["f"]].mean(1)); box0 = (np.abs(a0) < 7.6) & (b0 > 0.3) & (b0 < 4.2) & (h0 > -4.0)
    out[who] = dict(final=f"work/{who}_{tag}.npz", faces=[int(len(L0)), int(len(F))], edges_open_nonmanifold=list(map(int, r6.edge_stats(F))),
                    bodies=int(nb), changed_mm2_inside_box=round(float(A[ch & box].sum()), 4),
                    changed_mm2_outside_box=round(float(A[ch & ~box].sum()), 4),
                    changed_mm2_eye_or_frame=round(float(A[ch & (eye | fr)].sum()), 4),
                    from_to_mm2={f"{i}->{j}": round(float(A[ch & (L0[par] == i) & (L == j)].sum()), 4) for i in range(6) for j in range(6) if (ch & (L0[par] == i) & (L == j)).any()},
                    degenerate_in_box=[degen(z0["V"], z0["f"].astype(np.int64), box0), degen(V, F, box)],
                    black_mm2=[round(float(np.bincount(L0, r6.normals(z0["V"], z0["f"])[1], 6)[1]), 3), round(float(np.bincount(L, A, 6)[1]), 3)])
    print(who, json.dumps(out[who]))
json.dump(out, open(RL.I / "check" / "final_checks.json", "w"), indent=1)

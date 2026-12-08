"""r1b final leak pass (owner 2026-12-08 approved r1b: "Good look for any color leaks uncolored edges and give me").
Gate (no slice) on the r1b export flagged 4 autocheck strands >= 0.5 mm2:
  - boy fringe underside (x 9-29, z 145-151): saw-tooth black/skin bits under the curl tips (seen from below);
  - dad V-collar tip (-32.6,-18.1,123.7): skin wedges between the orange band tip and the blue;
  - dad sideburn edge-on from the front (-36.8,-17.9,158.4): real geometry (raised sideburn seen at yaw 0) -> declared.
Fix = labels only (watertight, same triangles): area-weighted vertex-ring MODE filter, N iterations, inside each zone,
protected faces never change.  usage: b8_leakfix.py in.npz out.npz"""
import sys, json
import numpy as np, scipy.sparse as sp
z = dict(np.load(sys.argv[1]))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
prot = z["protect"].astype(bool) if "protect" in z else np.zeros(len(F), bool)
C = V[F].mean(1)
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
nf = len(F)
FV = sp.csr_matrix((np.ones(3 * nf), (np.repeat(np.arange(nf), 3), F.ravel())), shape=(nf, len(V)))
ZONES = [  # name, kind, params, iterations
    ("boy_fringe_underside", "box", (8, 30, -40, -29, 144, 151), 4),
    ("dad_collar_tip", "ball", (-32.64, -18.06, 123.75, 2.6), 3),
]
rep = {}
for name, kind, p, it in ZONES:
    if kind == "box":
        m = ((C[:, 0] > p[0]) & (C[:, 0] < p[1]) & (C[:, 1] > p[2]) & (C[:, 1] < p[3]) & (C[:, 2] > p[4]) & (C[:, 2] < p[5]))
    else:
        m = np.linalg.norm(C - np.array(p[:3]), axis=1) < p[3]
    m &= ~prot
    idx = np.nonzero(m)[0]
    nb = (FV[idx] @ FV.T).tocsr()                      # faces sharing a vertex with each zone face
    before = L[idx].copy()
    for _ in range(it):
        new = L[idx].copy()
        for k in range(len(idx)):
            cols = nb.indices[nb.indptr[k]:nb.indptr[k + 1]]
            h = np.bincount(L[cols], weights=A[cols], minlength=8)
            new[k] = int(np.argmax(h))
        L[idx] = new
    ch = before != L[idx]
    rep[name] = dict(faces=int(len(idx)), changed=int(ch.sum()), changed_mm2=round(float(A[idx][ch].sum()), 3),
                     moves={f"{a}->{b}": int(((before == a) & (L[idx] == b)).sum()) for a in range(5) for b in range(5)
                            if a != b and ((before == a) & (L[idx] == b)).any()})
z["l"] = L.astype(z["l"].dtype)
np.savez_compressed(sys.argv[2], **z)
print(json.dumps(rep, indent=1))

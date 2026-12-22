"""m6 step 2b: decode the check 3MF (scripts/mesh3mf.read_3mf), compare the decoded per-triangle slot with the
intended slot of each object (round-trip check) and count islands < 0.5 mm2 per colour and thin necks on the
DECODED mesh.  Neck = a colour region whose local width (2 x distance from region faces to the region border,
edge-graph) is < 0.30 mm over >= 0.5 mm of its length -- bands that thin drop out of a 0.4 mm nozzle wall.
usage: m6_decode.py check.3mf check.json OUT.json"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
import mesh3mf
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

p3, pj, outp = sys.argv[1], sys.argv[2], sys.argv[3]
meta = json.load(open(pj))
tm = mesh3mf.read_3mf(p3)
meshes = [m for m in tm.meshes] if hasattr(tm, "meshes") else tm.objects
code2slot = {c: i + 1 for i, c in enumerate(mesh3mf.PAINT_CODES)}
code2slot[""] = 0
SL = ["skin", "black", "white", "gold"]
res = {}
for k, ob in enumerate(meta["objects"]):
    m = meshes[k]
    z = np.load(Path(pj).parent / f"{ob['name']}_print.npz")
    V, F = np.asarray(m.vertices, float), np.asarray(m.triangles, int)
    pc = m.paint_codes or [""] * len(F)
    slot = np.array([code2slot.get(c.upper() if c else "", -1) for c in pc])
    # paint code index: "4" = slot 1 (filament 1) ... ""= default filament 1
    slot = np.where(slot == 0, 1, slot) - 1
    want = z["l"].astype(int)
    same_n = len(F) == len(want)
    agree = float((slot == want).mean()) if same_n else None
    # islands on the decoded mesh
    d = dict(v=V, f=F, l=slot.astype(np.uint8))
    nis = C.islands(d)
    # necks: per colour, vertex distance to the region border (edge graph), width = 2 x max over the face
    fa, fb, e = C.face_adj(F, len(V))
    bd = slot[fa] != slot[fb]
    ev = np.zeros(len(V), bool); ev[e[bd].ravel()] = True
    D = C.gdist(V, F, ev, limit=0.5)
    Wf = 2 * np.nanmax(np.where(np.isfinite(D[F]), D[F], 0.5), axis=1)
    ar = C.face_areas(V, F)
    necks = {}
    for c in (1, 2):                     # black (lash, brows, hair edge), white (eye)
        thin = (slot == c) & (Wf < 0.30)
        # connected thin pieces; neck if its extent >= 0.5 mm
        mfa = thin[fa] & thin[fb]
        g = coo_matrix((np.ones(mfa.sum()), (fa[mfa], fb[mfa])), shape=(len(F), len(F)))
        n, labf = connected_components(g, directed=False)
        cnt = 0; area = 0.0
        for comp in np.unique(labf[thin]):
            idx = np.flatnonzero((labf == comp) & thin)
            P = V[F[idx]].reshape(-1, 3)
            if np.linalg.norm(P.max(0) - P.min(0)) >= 0.5:
                cnt += 1; area += ar[idx].sum()
        necks[SL[c]] = dict(n=cnt, mm2=round(float(area), 3))
    res[ob["name"]] = dict(faces=len(F), slot_agree=None if agree is None else round(agree, 5), islands=nis, necks_lt_0p30mm=necks)
    print(ob["name"], res[ob["name"]])
json.dump(res, open(outp, "w"), indent=1)
